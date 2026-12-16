"""Conferência de fontes externas sem bloquear a fila do Excel."""
import os
import stat
import threading
import time
from pathlib import Path

EXTENSIONS={'.csv','.txt','.json','.xml','.xlsx','.xlsm','.xlsb','.xls'}


def source_stamp(path):
    st=Path(path).stat()
    if not stat.S_ISREG(st.st_mode) or st.st_size<=0:
        raise ValueError('A fonte está vazia ou não é um arquivo.')
    # O WebView usa números de precisão dupla. Não arredondar o horário em nanossegundos.
    return [str(st.st_mtime_ns),st.st_size]


def validate_source(path,destination):
    if path and (not os.path.isabs(path) or Path(path).suffix.lower() not in EXTENSIONS or
                 Path(path).name.startswith(('~$','~PF-')) or
                 os.path.normcase(os.path.normpath(path))==os.path.normcase(destination)):
        raise ValueError('Escolha uma fonte de dados diferente da planilha de destino.')


class Monitor:
    def __init__(self,store):
        self.store=store
        self.pending={}
        self.capacity=threading.BoundedSemaphore(4)

    def cancel(self,key):
        self.pending.pop(key,None)

    def expire(self):
        now=time.monotonic()
        for key,started in list(self.pending.items()):
            if now-started>20:
                self.cancel(key)
                self.note(self.store.get(key),'timeout','Sem resposta da fonte. Nova verificação no próximo horário.')

    def note(self,f,status,message):
        before=f.get('watchState')
        f.update(watchState=status,watchInfo=message,checked=self.store.clock())
        self.store.save()
        if status in ('missing','timeout') and before not in ('missing','timeout') and self.store.s['notify']:
            try:
                self.store.alert(f['name']+' • '+message)
            except Exception:
                pass

    def start(self,f):
        key=f['id']
        if key in self.pending or key in self.store.pending():
            return
        if not self.capacity.acquire(blocking=False):
            # Manter o horário vencido até surgir uma vaga, sem acumular threads.
            return False
        token=time.monotonic()
        self.pending[key]=token
        threading.Thread(target=self._read,args=(key,token,f['watch']),daemon=True).start()
        return True

    def _read(self,key,token,path):
        try:
            try:
                stamp=source_stamp(path)
            except (OSError,ValueError):
                stamp=None
            with self.store.lock:
                if self.pending.get(key)!=token or self.store.stopping:
                    return
                self.cancel(key)
                f=self.store.get(key)
                if (not f['enabled'] or self.store.s['paused'] or key in self.store.pending()
                        or f['retry'] or f.get('watch')!=path):
                    return
                if not stamp:
                    self.note(f,'missing','Fonte indisponível ou vazia. Confira o caminho e o acesso.')
                elif stamp==f.get('observed'):
                    self.note(f,'same','Fonte sem alteração. Excel dispensado neste horário.')
                elif time.time_ns()-int(stamp[0])<5_000_000_000:
                    self.note(f,'recent','Gravação recente. Conferir novamente no próximo horário.')
                else:
                    self.store.enqueue(f,'Monitoramento')
                    for job in self.store.s['queue']:
                        if job['id']==key:
                            job['expectedSource']=stamp
                            self.note(f,'queued','Fonte nova ou alterada. Atualização na fila.')
                            break
                    else:
                        self.note(f,'blocked','Confira as dependências antes de retomar a agenda.')
        finally:
            self.capacity.release()
