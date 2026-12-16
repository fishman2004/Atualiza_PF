"""Catálogo persistente, agenda no horário local e fila única."""
from __future__ import annotations
import csv
import json
import os
import re
import sqlite3
import threading
import time
import uuid
from datetime import datetime as D, timedelta
from pathlib import Path
import excel
import backups
from monitor import Monitor,validate_source
from chains import plan, dependents

THEMES = ('Sistema','Claro','Escuro','Grafite','Alto contraste')
DEFAULT = dict(mode='manual',days=[1,2,3,4,5],start='08:00',end='18:00',minutes=30,times='08:00, 13:00')
TIME = re.compile(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]')


def minute(t):
    if not TIME.fullmatch(t):
        raise ValueError('Use horários no formato 08:00.')
    return int(t[:2])*60+int(t[3:])


def slots(a):
    if a['mode']=='manual':
        return []
    if not a['days'] or not set(a['days'])<=set(range(1,8)):
        raise ValueError('Selecione os dias da semana.')
    if a['mode']=='fixed':
        values=[minute(t.strip()) for t in a['times'].split(',')]
        if len(values)!=len(set(values)):
            raise ValueError('Retire os horários repetidos.')
        return sorted(values)
    start,end=minute(a['start']),minute(a['end'])
    if a['mode']!='interval' or not 1<=a['minutes']<=1440 or start>=end:
        raise ValueError('Confira o intervalo e os horários.')
    return list(range(start,end+1,int(a['minutes'])))


def next_time(a,after):
    values=slots(a)
    if values:
        now=D.fromtimestamp(after)
        for day in range(8):
            start=now.replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(days=day)
            if start.isoweekday() in a['days']:
                for value in values:
                    t=(start+timedelta(minutes=value)).timestamp()
                    if t>after:
                        return t
    return 0


def in_window(a,now):
    dt=D.fromtimestamp(now)
    if dt.isoweekday() not in a['days']:
        return False
    if a['mode']=='interval':
        return minute(a['start'])<=dt.hour*60+dt.minute<=minute(a['end'])
    return a['mode']=='fixed'


def canonical(path):
    if not os.path.isabs(path) or Path(path).name.startswith(('~$','~PF-')) or Path(path).suffix.lower() not in ('.xlsx','.xlsm','.xlsb','.xls'):
        return ''
    try:
        import win32wnet
        path=win32wnet.WNetGetUniversalName(path)
    except Exception:
        pass
    return os.path.normpath(os.path.realpath(path))


def fresh():
    return dict(files=[],queue=[],paused=False,hold=False,notify=True,theme='Sistema',active=None)


class Catalog:
    def __init__(self,db,clock=time.time,execute=excel.execute):
        self.lock=threading.RLock()
        self.clock=clock
        self.execute=execute
        self.database=db
        self.db=sqlite3.connect(db,check_same_thread=False)
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY,data TEXT);
        CREATE TABLE IF NOT EXISTS history (seq INTEGER PRIMARY KEY,data TEXT);
        CREATE TABLE IF NOT EXISTS backups (fileid TEXT,name TEXT,sha TEXT,PRIMARY KEY(fileid,name));
        ''')
        saved=self.db.execute('SELECT data FROM state WHERE id=1').fetchone()
        self.s=json.loads(saved[0]) if saved else fresh()
        self.monitor=Monitor(self)
        self.s.setdefault('notifySuccess',False)
        self.s.setdefault('interrupted',[])
        for job in self.s['queue']:
            job.setdefault('waiting',[])
            job.setdefault('requested',True)
        for f in self.s['files']:
            f.setdefault('requires',[])
            f.setdefault('keep',0)
        self.error=''
        self.alert=lambda msg:None
        self.stopping=False
        # A lista serve apenas para revisão. Nenhum comando manual volta à fila sozinho.
        pending=self.pending()|{f['id'] for f in self.s['files'] if f['retry']}
        if pending:
            self.s['interrupted']=sorted(set(self.s['interrupted'])|pending)
            for key in pending:
                item=self.get(key)
                item.update(enabled=False,due=0,needs_test=True,status='review',
                            message='Fila interrompida. Confira a última gravação e faça um teste manual.')
                if item.get('watchState')=='queued':
                    item.update(watchState='cancelled',watchInfo='Verificação interrompida.')
        if self.s['active']:
            self.finish('review','A execução foi interrompida. Verifique a última gravação antes de repetir.')
        # Nunca recuperar comandos manuais antigos sem nova confirmação.
        self.s['queue']=[]
        for f in self.s['files']:
            f['retry']=0
        self.save()

    def save(self):
        if self.error:
            raise ValueError(self.error)
        try:
            self.db.execute('INSERT OR REPLACE INTO state VALUES(1,?)',(json.dumps(self.s),))
            self.db.commit()
        except sqlite3.Error:
            self.error='Não foi possível salvar o cadastro. A fila parou. Confira o espaço e as permissões antes de reabrir.'
            self.monitor.pending.clear()
            self.db.rollback()
            row=self.db.execute('SELECT data FROM state WHERE id=1').fetchone()
            if row:
                self.s=json.loads(row[0])
            raise

    def history(self,limit=500):
        return [json.loads(row[0]) for row in self.db.execute('SELECT data FROM history ORDER BY seq DESC LIMIT ?',(limit,))]

    def state(self):
        with self.lock:
            revision=self.db.execute('SELECT coalesce(max(seq),0) FROM history').fetchone()[0]
            return dict(json.loads(json.dumps(self.s)),error=self.error,history=self.history(),now=self.clock(),
                        revision=revision)

    def get(self,key):
        for f in self.s['files']:
            if f['id']==key:
                return f
        raise ValueError('Arquivo não cadastrado.')

    def add(self,paths):
        clean=[canonical(s) for s in paths]
        with self.lock:
            if self.stopping or self.error:
                raise ValueError(self.error or 'O aplicativo está encerrando.')
            keys={os.path.normcase(f['path']) for f in self.s['files']}
            added=[]
            for path in clean:
                if not path or os.path.normcase(path) in keys:
                    continue
                keys.add(os.path.normcase(path))
                key=uuid.uuid4().hex
                self.s['files'].append(dict(id=key,path=path,name=Path(path).name,group='Geral',
                    agenda=DEFAULT.copy(),enabled=False,due=0,timeout=600,backup=Path(path).suffix.lower()=='.xls',rule=None,
                    status='idle',success=0,message='',retry=0,attempt=0,first=0,requires=[],keep=0))
                added.append(key)
            self.save()
            return added

    def pending(self):
        return {j['id'] for j in self.s['queue']} | ({self.s['active']['id']} if self.s['active'] else set())

    def inspect_files(self,ids):
        # A rede pode demorar. Nunca aguardar I/O de planilha com o catálogo travado.
        with self.lock:
            files=[self.get(k).copy() for k in dict.fromkeys(ids)]
        rows=[]
        for f in files:
            path=Path(f['path'])
            try:
                stamp=list(excel.status_file(path)[:2])
                if not path.is_file() or not stamp[1]:
                    status='invalid'
                elif not os.access(path,os.W_OK):
                    status='readonly'
                elif not f.get('stamp'):
                    status='new'
                else:
                    status='same' if f['stamp']==stamp else 'changed'
            except FileNotFoundError:
                status='missing'
            except OSError:
                status='access'
            rows.append(dict(id=f['id'],path=str(path),status=status))
        return rows

    def relocate(self,key,old,new,stamp):
        path=canonical(new)
        if (not path or not Path(path).is_file() or Path(path).suffix.lower()!=Path(old).suffix.lower()
                or not os.access(path,os.W_OK) or not stamp[1] or excel.status_file(Path(path))!=stamp):
            raise ValueError('Escolha uma planilha disponível, gravável e no mesmo formato. Confira se ela mudou.')
        with self.lock:
            f=self.get(key)
            if self.stopping or f['path']!=old:
                raise ValueError('O cadastro mudou. Reabra os detalhes.')
            validate_source(f.get('watch'),path)
            if any(os.path.normcase(item['path'])==os.path.normcase(path) for item in self.s['files']):
                raise ValueError('Este caminho já está cadastrado. Escolha outro arquivo.')
            graph=[dict(id=item['id'],waiting=item['requires']) for item in self.s['files']]
            affected=dependents(graph,key)|{key}
            if self.pending() & affected or any(self.get(k)['retry'] for k in affected):
                raise ValueError('Há uma execução ou repetição pendente. Aguarde ou cancele na Fila.')
            for k in affected:
                item=self.get(k)
                self.monitor.cancel(k)
                item.update(enabled=False,due=0)
                if k!=key and item['status']!='review':
                    item.update(status='blocked',message='Uma origem mudou de local. Teste a rotina e revise a agenda.')
            f.update(path=path,name=Path(path).name,status='review',success=0,stamp=None,
                     observed=None,watchState='',watchInfo='',checked=0,
                     message='Caminho alterado. Teste com Atualizar agora antes de reativar as agendas.',
                     needs_test=True,attempt=0,first=0)
            self.save()
            return len(affected)-1

    def require_ready(self,keys,overrides=None):
        for key in plan(self.s['files'],keys,overrides):
            if self.get(key).get('needs_test'):
                raise ValueError('Atualize manualmente '+self.get(key)['name']+' antes de ativar a agenda.')

    def enqueue(self,f,source,attempt=1):
        root=f['id']
        pending=self.pending()
        if root in pending:
            for job in self.s['queue']:
                if job['id']==root:
                    job['requested']=True
            return False
        order=plan(self.s['files'],[root])
        if source!='Manual':
            failed=next((self.get(k) for k in order if self.get(k)['status']=='review' or
                         (self.get(k).get('needs_test') and not (k==root and source=='Nova tentativa'))),None)
            if failed:
                self.record_block(f,failed['name'],source)
                self.resolve(root,False)
                return True
        for key in order:
            item=self.get(key)
            self.monitor.cancel(key)
            if key in pending or (key!=root and item['retry']):
                continue
            self.s['queue'].append(dict(id=key,source=source if key==root else 'Dependência',
                attempt=attempt if key==root else 1,waiting=item['requires'].copy(),requested=key==root))
            item['retry']=0
        return True

    def record_block(self,f,reason,source):
        now=self.clock()
        msg=f'Não executada. A planilha {reason} precisa de atenção. Confira a origem antes de repetir.'
        if f['status']!='review':
            f.update(status='blocked',message=msg)
        f.update(retry=0,due=0,enabled=False)
        row=dict(id=f['id'],path=f['path'],name=f['name'],source=source,attempt=0,start=now,end=now,
                 stage='Dependência',status='blocked',message=msg)
        self.db.execute('INSERT INTO history(data) VALUES (?)',(json.dumps(row),))

    def resolve(self,key,success,cancel=False):
        # Only release work waiting for this occurrence, never a previous success.
        queue=self.s['queue']
        if success:
            for job in queue:
                if key in job['waiting']:
                    job['waiting'].remove(key)
            return
        blocked=dependents(queue,key)
        for job in queue:
            if not cancel and job['id'] in blocked:
                self.record_block(self.get(job['id']),self.get(key)['name'],job['source'])
        queue[:]=[j for j in queue if j['id'] not in blocked]
        # Cancel any unstarted prerequisite left without a requesting job.
        while True:
            parents={p for job in queue for p in job['waiting']}
            kept=[j for j in queue if j['requested'] or j['id'] in parents]
            if len(kept)==len(queue):
                break
            queue[:]=kept
        for f in self.s['files']:
            if f['retry'] and f.get('orphanable') and f['id'] not in parents:
                f['retry']=0

    def command(self,op,data):
        with self.lock:
            if self.error:
                raise ValueError(self.error)
            if self.stopping:
                raise ValueError('O aplicativo está encerrando.')
            now=self.clock()
            files=[self.get(k) for k in dict.fromkeys(data.get('ids',[]))]
            if op in ('config','remove','toggle','run') and not files:
                raise ValueError('Escolha pelo menos uma planilha.')
            if op in ('config','remove','toggle') and any(f['id'] in self.pending() for f in files):
                raise ValueError('Aguarde a conclusão ou retire o arquivo da fila.')
            if op in ('config','remove','toggle') and any(f['id'] in j['waiting'] for f in files for j in self.s['queue']):
                raise ValueError('A fila aguarda esta origem. Cancele a repetição ou aguarde o resultado.')
            if op=='run':
                plan(self.s['files'],[f['id'] for f in files])
                n=sum(self.enqueue(f,'Manual') for f in files)
                if not n:
                    raise ValueError('Os arquivos já estão na fila.')
            elif op=='config':
                a=data['agenda']
                watch=data.get('watch',files[0].get('watch') if len(files)==1 else None)
                if watch:
                    if len(files)!=1:
                        raise ValueError('Escolha a fonte em uma rotina individual.')
                    validate_source(watch,files[0]['path'])
                enabled=bool(data['enabled']) and bool(slots(a))
                due=next_time(a,now) if enabled else 0
                group=data['group'].strip()
                timeout=int(data['timeout'])
                if not group or len(group)>60 or not 1<=timeout<=240:
                    raise ValueError('Use um nome de grupo e um limite entre 1 e 240 minutos.')
                rule=data.get('rule')
                keep=int(data.get('keep',0))
                if keep not in (0,3,5,10,20,50):
                    raise ValueError('Confira o limite de backups.')
                deps=data.get('requires')
                if deps is not None:
                    if len(files)!=1 or not isinstance(deps,list):
                        raise ValueError('Edite as dependências de um arquivo por vez.')
                    deps=list(dict.fromkeys(deps))
                    key=files[0]['id']
                    plan(self.s['files'],[key],{key:deps})
                if rule and (not rule['sheet'].strip() or rule['kind'] not in ('today','text') or
                    not re.fullmatch('[a-zA-Z]{1,3}[1-9][0-9]{0,6}',rule['cell']) or
                    (rule['kind']=='text' and not rule['expected'].strip())):
                    raise ValueError('Informe aba, célula (ex. B2) e valor para validar.')
                if enabled:
                    self.require_ready([f['id'] for f in files],{key:deps} if deps is not None else None)
                if deps is not None:
                    files[0]['requires']=deps
                for f in files:
                    self.monitor.cancel(f['id'])
                    if len(files)==1:
                        if watch!=f.get('watch'):
                            f.update(observed=None,watchState='',watchInfo='',checked=0)
                        f['watch']=watch
                    f.update(agenda=a,enabled=enabled,due=due,timeout=timeout*60,backup=bool(data['backup']) or Path(f['path']).suffix.lower()=='.xls',
                        group=group,rule=rule,retry=0,keep=keep if data['backup'] else 0)
                    if f['status']=='review' and f['enabled']:
                        f.update(status='idle',message='Configuração revisada. Aguardando nova execução.')
            elif op=='remove':
                removing={f['id'] for f in files}
                for other in self.s['files']:
                    if other['id'] not in removing and removing.intersection(other['requires']):
                        raise ValueError('Remova primeiro o vínculo na configuração de '+other['name']+'.')
                for f in files:
                    self.monitor.cancel(f['id'])
                    self.s['files'].remove(f)
                self.s['interrupted']=[k for k in self.s['interrupted'] if k not in removing]
            elif op=='toggle':
                if data['value']:
                    self.require_ready([f['id'] for f in files])
                for f in files:
                    self.monitor.cancel(f['id'])
                    on=bool(data['value']) and bool(slots(f['agenda']))
                    f.update(enabled=on,due=next_time(f['agenda'],now) if on else 0,retry=0)
            elif op=='pause':
                self.s['paused']=data['value']
                self.monitor.pending.clear()
                if not data['value']:
                    for f in self.s['files']:
                        if f['enabled']:
                            f['due']=next_time(f['agenda'],now)
            elif op=='hold':
                self.s['hold']=data['value']
            elif op=='cancel':
                ids={f['id'] for f in files}
                self.s['queue']=[j for j in self.s['queue'] if j['id'] not in ids]
                for f in files:
                    f['retry']=0
                    if f.get('watchState')=='queued':
                        f.update(watchState='cancelled',watchInfo='Operação cancelada. A fonte será conferida no próximo horário.')
                    self.resolve(f['id'],False,True)
            elif op=='theme' and data['value'] in THEMES:
                self.s['theme']=data['value']
            elif op=='notify':
                self.s['notify']=bool(data['value'])
            elif op=='notifySuccess':
                self.s['notifySuccess']=bool(data['value'])
            elif op=='dismiss':
                self.s['interrupted']=[]
            else:
                raise ValueError('Ação indisponível.')
            self.save()

    def schedule(self):
        if self.s['paused'] or self.stopping or self.error:
            return
        self.monitor.expire()
        now=self.clock()
        changed=False
        # Em caso de atraso, a ocorrência mais antiga tem preferência. Empates seguem o cadastro.
        def deadline(f):
            return min(f['retry'] or float('inf'),f['due'] if f['enabled'] else float('inf'))
        for f in sorted(self.s['files'],key=deadline):
            due=f['due']
            if f['retry'] and f['retry']<=now:
                if now-f['retry']<900:
                    self.enqueue(f,'Nova tentativa',f['attempt']+1)
                    if f.get('retrySource'):
                        for j in self.s['queue']:
                            if j['id']==f['id']:
                                j['expectedSource']=f['retrySource']
                    if f.get('orphanable'):
                        for j in self.s['queue']:
                            if j['id']==f['id']:
                                j['requested']=False
                else:
                    self.resolve(f['id'],False)
                f['retry']=0
                changed=True
            if f['enabled'] and due and due<=now:
                a=f['agenda']
                # Após suspensão, reunir atrasos em uma única ocorrência no mesmo dia.
                dt=D.fromtimestamp(now)
                start=dt.replace(hour=0,minute=0,second=0,microsecond=0).timestamp()
                if in_window(a,now) and (due>=start or min(slots(a))<=dt.hour*60+dt.minute):
                    if not f['retry']:
                        if f.get('watch'):
                            if self.monitor.start(f) is False:
                                continue
                        else:
                            self.enqueue(f,'Agenda')
                f['due']=next_time(a,now)
                changed=True
        if changed:
            self.save()

    def progress(self,stage):
        with self.lock:
            self.s['active']['stage']=stage
            self.save()

    def track(self,f):
        entry=f['snapshot']
        with self.lock:
            self.db.execute('INSERT INTO backups VALUES (?,?,?)',(f['id'],entry['name'],entry['sha']))
            self.db.commit()
            records=self.db.execute('SELECT name,sha FROM backups WHERE fileid=? ORDER BY name DESC',(f['id'],)).fetchall()
        forgotten,n=backups.prune(f['path'],records,f['keep'])
        if forgotten:
            with self.lock:
                self.db.executemany('DELETE FROM backups WHERE fileid=? AND name=?',[(f['id'],name) for name in forgotten])
                self.db.commit()
        return n

    def restore(self,key,name,directory):
        with self.lock:
            path=self.get(key)['path']
            row=self.db.execute('SELECT sha FROM backups WHERE fileid=? AND name=?',(key,name)).fetchone()
        return backups.recover(path,name,directory,row[0] if row else None)

    def finish(self,status,message,stamp=None):
        with self.lock:
            j=self.s['active']
            f=self.get(j['id'])
            now=self.clock()
            f.update(status=status,message=message,attempt=j['attempt'],retry=0)
            f['retrySource']=j.get('expectedSource') if status=='busy' else None
            if j.get('expectedSource'):
                if status=='ok':
                    f.update(observed=j['expectedSource'],watchState='ok',watchInfo='Fonte processada e planilha salva.')
                else:
                    f.update(watchState='error',watchInfo='A fonte ainda não foi confirmada. Consulte o histórico.')
            if status=='ok':
                f['success']=now
                f['stamp']=stamp
                f.pop('needs_test',None)
                self.s['interrupted']=[k for k in self.s['interrupted'] if k!=f['id']]
            elif status=='review':
                # Erros não transitórios nunca devem disparar repetição automática.
                f.update(enabled=False,due=0)
            elif status=='busy':
                f['orphanable']=not j.get('requested',True)
                if j['attempt']==1:
                    f['first']=now
                if j['attempt']<3 and (not f['orphanable'] or any(f['id'] in row['waiting'] for row in self.s['queue'])):
                    f['retry']=f['first']+(300 if j['attempt']==1 else 900)
            # Se o próprio arquivo ainda estava em uso na virada do horário, não disparar em dobro.
            if f['enabled'] and f['due']<=now:
                f['due']=next_time(f['agenda'],now)
            if not f['retry']:
                self.resolve(f['id'],status=='ok')
            row=dict(j,path=f['path'],name=f['name'],status=status,message=message,end=now)
            self.db.execute('INSERT INTO history(data) VALUES (?)',(json.dumps(row),))
            self.s['active']=None
            self.save()
            notify=(self.s['notify'] and status!='ok' and not f['retry']) or (
                self.s['notifySuccess'] and status=='ok' and j.get('requested',True))
        if notify:
            try:
                self.alert(f['name']+' • '+message)
            except Exception:
                pass

    def tick(self):
        with self.lock:
            if self.error:
                return False
            self.schedule()
            if self.s['active'] or self.s['hold'] or not self.s['queue'] or self.stopping:
                return False
            index=next((i for i,j in enumerate(self.s['queue']) if not j['waiting']),None)
            if index is None:
                return False
            j=self.s['queue'].pop(index)
            f=self.get(j['id']).copy()
            if j.get('expectedSource'):
                f['expectedSource']=j['expectedSource']
            j.update(start=self.clock(),stage='Preparando')
            self.s['active']=j
            self.save()
        try:
            result=self.execute(f,self.progress)
        except Exception:
            result=('review','Processo interrompido. Verifique o Excel e o arquivo.')
        if result[0]=='ok' and f.get('snapshot'):
            try:
                n=self.track(f)
                if n:
                    result=('ok',result[1]+f' Backups antigos removidos: {n}.')
            except Exception:
                result=('ok',result[1]+' Confira a retenção dos backups. Limpeza incompleta.')
        try:
            self.finish(*result,stamp=f.get('saved_stamp'))
        except sqlite3.Error:
            with self.lock:
                self.error='Não foi possível registrar o resultado. Confira a última gravação antes de repetir.'
                self.s['active']=None
            raise
        return True

    def loop(self):
        while not self.stopping:
            try:
                if self.tick():
                    continue
            except Exception:
                self.error=self.error or 'Falha no controle da fila. Feche o aplicativo e confira o banco local.'
                return
            time.sleep(.5)

    def shutdown(self):
        with self.lock:
            if self.s['active']:
                return False
            self.stopping=True
            self.monitor.pending.clear()
            if self.error:
                return True
            self.s['queue']=[]
            for f in self.s['files']:
                f['retry']=0
                if f.get('watchState')=='queued':
                    f.update(watchState='cancelled',watchInfo='Fila encerrada antes da atualização.')
            self.save()
            return True

    def export(self,target):
        with self.lock:
            rows=self.history(-1)
        def literal(s):
            s=str(s)
            return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
        with open(target,'x',encoding='utf-8-sig',newline='') as output:
            writer=csv.writer(output,delimiter=';')
            writer.writerow(['Data','Planilha','Caminho','Origem','Tentativa','Segundos','Etapa','Resultado','Descrição'])
            for row in rows:
                writer.writerow(map(literal,[D.fromtimestamp(row['start']).strftime('%d/%m/%Y %H:%M:%S'),
                    row['name'],row['path'],row['source'],row['attempt'],int(row['end']-row['start']),row['stage'],
                    {'ok':'Concluída','busy':'Indisponível','review':'Revisar','blocked':'Bloqueada'}[row['status']],row['message']]))
