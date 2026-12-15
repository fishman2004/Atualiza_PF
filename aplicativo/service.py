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
        self.db=sqlite3.connect(db,check_same_thread=False)
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY,data TEXT);
        CREATE TABLE IF NOT EXISTS history (seq INTEGER PRIMARY KEY,data TEXT);
        ''')
        saved=self.db.execute('SELECT data FROM state WHERE id=1').fetchone()
        self.s=json.loads(saved[0]) if saved else fresh()
        self.error=''
        self.alert=lambda msg:None
        self.stopping=False
        if self.s['active']:
            self.finish('review','A execução foi interrompida. Verifique a última gravação antes de repetir.')
        # Nunca recuperar comandos manuais antigos sem nova confirmação.
        self.s['queue']=[]
        self.save()

    def save(self):
        self.db.execute('INSERT OR REPLACE INTO state VALUES(1,?)',(json.dumps(self.s),))
        self.db.commit()

    def history(self,limit=500):
        return [json.loads(row[0]) for row in self.db.execute('SELECT data FROM history ORDER BY seq DESC LIMIT ?',(limit,))]

    def state(self):
        with self.lock:
            return dict(json.loads(json.dumps(self.s)),error=self.error,history=self.history(),now=self.clock())

    def get(self,key):
        for f in self.s['files']:
            if f['id']==key:
                return f
        raise ValueError('Arquivo não cadastrado.')

    def add(self,paths):
        clean=[canonical(s) for s in paths]
        with self.lock:
            keys={os.path.normcase(f['path']) for f in self.s['files']}
            added=[]
            for path in clean:
                if not path or os.path.normcase(path) in keys:
                    continue
                keys.add(os.path.normcase(path))
                key=uuid.uuid4().hex
                self.s['files'].append(dict(id=key,path=path,name=Path(path).name,group='Geral',
                    agenda=DEFAULT.copy(),enabled=False,due=0,timeout=600,backup=False,rule=None,
                    status='idle',success=0,message='',retry=0,attempt=0,first=0))
                added.append(key)
            self.save()
            return added

    def pending(self):
        return {j['id'] for j in self.s['queue']} | ({self.s['active']['id']} if self.s['active'] else set())

    def enqueue(self,f,source,attempt=1):
        if f['id'] in self.pending():
            return False
        self.s['queue'].append(dict(id=f['id'],source=source,attempt=attempt))
        f['retry']=0
        return True

    def command(self,op,data):
        with self.lock:
            if self.stopping:
                raise ValueError('O aplicativo está encerrando.')
            now=self.clock()
            files=[self.get(k) for k in dict.fromkeys(data.get('ids',[]))]
            if op in ('config','remove','toggle','run') and not files:
                raise ValueError('Escolha pelo menos uma planilha.')
            if op in ('config','remove','toggle') and any(f['id'] in self.pending() for f in files):
                raise ValueError('Aguarde a conclusão ou retire o arquivo da fila.')
            if op=='run':
                n=sum(self.enqueue(f,'Manual') for f in files)
                if not n:
                    raise ValueError('Os arquivos já estão na fila.')
            elif op=='config':
                a=data['agenda']
                enabled=bool(data['enabled']) and bool(slots(a))
                due=next_time(a,now) if enabled else 0
                group=data['group'].strip()
                timeout=int(data['timeout'])
                if not group or len(group)>60 or not 1<=timeout<=240:
                    raise ValueError('Use um nome de grupo e um limite entre 1 e 240 minutos.')
                rule=data.get('rule')
                if rule and (not rule['sheet'].strip() or rule['kind'] not in ('today','text') or
                    not re.fullmatch('[a-zA-Z]{1,3}[1-9][0-9]{0,6}',rule['cell']) or
                    (rule['kind']=='text' and not rule['expected'].strip())):
                    raise ValueError('Informe aba, célula (ex. B2) e valor para validar.')
                for f in files:
                    f.update(agenda=a,enabled=enabled,due=due,timeout=timeout*60,backup=bool(data['backup']),
                        group=group,rule=rule,retry=0)
            elif op=='remove':
                for f in files:
                    self.s['files'].remove(f)
            elif op=='toggle':
                for f in files:
                    on=bool(data['value']) and bool(slots(f['agenda']))
                    f.update(enabled=on,due=next_time(f['agenda'],now) if on else 0,retry=0)
            elif op=='pause':
                self.s['paused']=data['value']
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
            elif op=='theme' and data['value'] in THEMES:
                self.s['theme']=data['value']
            elif op=='notify':
                self.s['notify']=bool(data['value'])
            else:
                raise ValueError('Ação indisponível.')
            self.save()

    def schedule(self):
        if self.s['paused'] or self.stopping:
            return
        now=self.clock()
        changed=False
        for f in self.s['files']:
            due=f['due']
            if f['retry'] and f['retry']<=now:
                if now-f['retry']<900:
                    self.enqueue(f,'Nova tentativa',f['attempt']+1)
                f['retry']=0
                changed=True
            if f['enabled'] and due and due<=now:
                a=f['agenda']
                # Após suspensão, reunir atrasos em uma única ocorrência no mesmo dia.
                dt=D.fromtimestamp(now)
                start=dt.replace(hour=0,minute=0,second=0,microsecond=0).timestamp()
                if in_window(a,now) and (due>=start or min(slots(a))<=dt.hour*60+dt.minute):
                    if not f['retry']:
                        self.enqueue(f,'Agenda')
                f['due']=next_time(a,now)
                changed=True
        if changed:
            self.save()

    def progress(self,stage):
        with self.lock:
            self.s['active']['stage']=stage
            self.save()

    def finish(self,status,message):
        with self.lock:
            j=self.s['active']
            f=self.get(j['id'])
            now=self.clock()
            f.update(status=status,message=message,attempt=j['attempt'],retry=0)
            if status=='ok':
                f['success']=now
            elif status=='review':
                # Erros não transitórios nunca devem disparar repetição automática.
                f.update(enabled=False,due=0)
            elif status=='busy':
                if j['attempt']==1:
                    f['first']=now
                if j['attempt']<3:
                    f['retry']=f['first']+(300 if j['attempt']==1 else 900)
            # Se o próprio arquivo ainda estava em uso na virada do horário, não disparar em dobro.
            if f['enabled'] and f['due']<=now:
                f['due']=next_time(f['agenda'],now)
            row=dict(j,path=f['path'],name=f['name'],status=status,message=message,end=now)
            self.db.execute('INSERT INTO history(data) VALUES (?)',(json.dumps(row),))
            self.s['active']=None
            self.save()
            notify=self.s['notify'] and status!='ok' and not f['retry']
        if notify:
            try:
                self.alert(f['name']+' • '+message)
            except Exception:
                pass

    def tick(self):
        with self.lock:
            self.schedule()
            if self.s['active'] or self.s['hold'] or not self.s['queue'] or self.stopping:
                return False
            j=self.s['queue'].pop(0)
            f=self.get(j['id']).copy()
            j.update(start=self.clock(),stage='Preparando')
            self.s['active']=j
            self.save()
        try:
            result=self.execute(f,self.progress)
        except Exception:
            result=('review','Processo interrompido. Verifique o Excel e o arquivo.')
        self.finish(*result)
        return True

    def loop(self):
        while not self.stopping:
            try:
                if self.tick():
                    continue
            except Exception:
                self.error='Falha no controle da fila. Feche o aplicativo e confira o banco local.'
                return
            time.sleep(.5)

    def shutdown(self):
        with self.lock:
            if self.s['active']:
                return False
            self.stopping=True
            self.s['queue']=[]
            self.save()
            return True

    def export(self,target):
        with self.lock:
            rows=self.history(-1)
        def literal(s):
            s=str(s)
            return "'"+s if s.lstrip().startswith(('=','+','-','@')) else s
        with open(target,'w',encoding='utf-8-sig',newline='') as output:
            writer=csv.writer(output,delimiter=';')
            writer.writerow(['Data','Planilha','Caminho','Origem','Tentativa','Segundos','Etapa','Resultado','Descrição'])
            for row in rows:
                writer.writerow(map(literal,[D.fromtimestamp(row['start']).strftime('%d/%m/%Y %H:%M:%S'),
                    row['name'],row['path'],row['source'],row['attempt'],int(row['end']-row['start']),row['stage'],
                    {'ok':'Concluída','busy':'Indisponível','review':'Revisar'}[row['status']],row['message']]))
