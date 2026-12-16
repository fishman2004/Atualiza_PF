"""Transferência de configurações em JSON, sem histórico nem comandos ativos."""
import json
import os
import re
import uuid
from pathlib import Path
from chains import plan
from monitor import EXTENSIONS, validate_source
from service import DEFAULT, slots

FORMAT='AtualizaPF/1'
LIMIT=4*1024*1024
FIELDS=('id','path','group','agenda','timeout','backup','keep','rule','requires','watch')


def export(store,target):
    target=Path(target)
    if target.suffix.lower()!='.json':
        raise ValueError('Escolha um arquivo JSON.')
    with store.lock:
        rows=[{k:f.get(k) for k in FIELDS} for f in store.s['files']]
        if not rows:
            raise ValueError('Cadastre ao menos uma planilha antes de exportar.')
        if len(rows)>500:
            raise ValueError('O arquivo de transferência aceita até 500 rotinas.')
    raw=json.dumps(dict(format=FORMAT,files=rows),ensure_ascii=False,indent=2).encode()
    if len(raw)>LIMIT:
        raise ValueError('As configurações excedem o limite de 4 MB.')
    try:
        with target.open('xb') as stream:
            stream.write(raw)
    except FileExistsError:
        raise ValueError('Escolha um nome novo para preservar o arquivo existente.')


def valid_path(value,allowed):
    if not isinstance(value,str) or not value or len(value)>2048 or any(ord(c)<32 for c in value):
        return False
    p=Path(value)
    return (p.is_absolute() and p.suffix.lower() in allowed and '..' not in p.parts and
            not value.startswith(('\\\\?\\','\\\\.\\')) and not p.name.startswith(('~$','~PF-')) and
            all(not os.path.isreserved(part) for part in p.parts[1:]))


def check(row):
    def require(condition):
        if not condition:
            raise ValueError('Configuração inválida. Confira o arquivo de rotinas.')
    def text(s,limit):
        return isinstance(s,str) and bool(s.strip()) and len(s)<=limit and '\x00' not in s
    require(isinstance(row,dict) and set(row)==set(FIELDS))
    require(valid_path(row['path'],{'.xlsx','.xlsm','.xlsb','.xls'}))
    require(text(row['id'],64) and text(row['group'],60))
    require(isinstance(row['requires'],list) and all(text(k,64) for k in row['requires']))
    require(len(set(row['requires']))==len(row['requires']))
    require(type(row['timeout']) is int and 60<=row['timeout']<=14400 and row['timeout']%60==0)
    require(type(row['backup']) is bool and type(row['keep']) is int and row['keep'] in (0,3,5,10,20,50))
    require(row['watch'] is None or valid_path(row['watch'],EXTENSIONS))
    validate_source(row['watch'],row['path'])
    a=row['agenda']
    require(isinstance(a,dict) and set(a)==set(DEFAULT))
    require(a['mode'] in ('manual','fixed','interval') and isinstance(a['days'],list))
    require(all(type(day) is int and 1<=day<=7 for day in a['days']) and len(a['days'])<=7)
    require(type(a['minutes']) is int and all(isinstance(a[k],str) and len(a[k])<=160 for k in ('start','end','times')))
    slots(a)
    r=row['rule']
    if r is not None:
        require(isinstance(r,dict) and set(r)=={'kind','sheet','cell','expected'})
        require(r['kind'] in ('today','text') and text(r['sheet'],31) and text(r['cell'],10))
        require(re.fullmatch('[a-zA-Z]{1,3}[1-9][0-9]{0,6}',r['cell']) and isinstance(r['expected'],str))
        require(len(r['expected'])<=200 and (r['kind']=='today' or r['expected'].strip()))


def parse(path):
    if Path(path).suffix.lower()!='.json':
        raise ValueError('Escolha um arquivo JSON do AtualizaPF.')
    with Path(path).open('rb') as stream:
        raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError('O arquivo de rotinas excede 4 MB.')
    try:
        root=json.loads(raw.decode('utf-8-sig'))
        if not isinstance(root,dict) or root.get('format')!=FORMAT or set(root)!={'format','files'}:
            raise ValueError('Formato de transferência desconhecido.')
        rows=root['files']
        if not isinstance(rows,list) or not 1<=len(rows)<=500:
            raise ValueError('O arquivo deve ter entre 1 e 500 rotinas.')
        for row in rows:
            check(row)
        json.dumps(root,ensure_ascii=False).encode('utf8')
    except (UnicodeError,json.JSONDecodeError,RecursionError,TypeError,OverflowError):
        raise ValueError('Não foi possível ler o arquivo de rotinas.')
    if len(set(r['id'] for r in rows))!=len(rows) or len(set(identity(r['path']) for r in rows))!=len(rows):
        raise ValueError('Há registros duplicados no arquivo.')
    plan([dict(r,name=Path(r['path']).name) for r in rows],[r['id'] for r in rows])
    return rows


def identity(path):
    return os.path.normcase(os.path.normpath(path))


def prepare(store,rows):
    with store.lock:
        paths={identity(f['path']):f['id'] for f in store.s['files']}
        mapping={row['id']:paths.get(identity(row['path']),uuid.uuid4().hex) for row in rows}
        new=[]
        preview=[]
        for row in rows:
            path=os.path.normpath(row['path'])
            skip=identity(path) in paths
            preview.append(dict(path=path,group=row['group'],skip=skip,watch=row['watch'],
                                linked=len(row['requires']),backup=row['backup'] or Path(path).suffix.lower()=='.xls',keep=row['keep']))
            if skip:
                continue
            item=dict(row,id=mapping[row['id']],path=path,name=Path(path).name,
                      requires=[mapping[k] for k in row['requires']],enabled=False,due=0,needs_test=True,
                      retry=0,attempt=0,first=0,success=0,status='review',
                      message='Rotina importada. Confira os caminhos e execute um teste manual antes de ativar.')
            if Path(path).suffix.lower()=='.xls':
                item['backup']=True
            # O limite de exclusão escolhido em outra máquina não autoriza apagar cópias locais.
            item['keep']=0
            new.append(item)
        plan(store.s['files']+new,[f['id'] for f in new])
        return dict(paths=paths,items=preview,new=new,token=uuid.uuid4().hex)


def apply(store,candidate):
    with store.lock:
        if store.stopping or candidate['paths']!={identity(f['path']):f['id'] for f in store.s['files']}:
            raise ValueError('O cadastro mudou. Confira o arquivo novamente.')
        items=candidate['new']
        if not items:
            raise ValueError('Todas as rotinas já estão cadastradas.')
        previous=store.s['files']
        store.s['files']=previous+items
        try:
            store.save()
        except Exception:
            store.s['files']=previous
            store.db.rollback()
            raise
        return len(items)
