"""Cópia local do cadastro e recuperação com confirmação do usuário."""
import json
import os
import sqlite3
import tempfile
import time
import uuid
from contextlib import closing
from pathlib import Path

from chains import plan


class Damaged(ValueError):
    pass


def backup_path(database):
    return Path(database).with_suffix('.recuperacao.sqlite3')


def check(db):
    if db.execute('PRAGMA quick_check(1)').fetchone()!=('ok',):
        raise Damaged('A integridade do cadastro não foi confirmada.')
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {'state','history'}<=tables:
        raise Damaged('Cadastro incompleto.')
    row=db.execute('SELECT data FROM state WHERE id=1').fetchone()
    if not row:
        raise Damaged('Cadastro vazio.')
    try:
        state=json.loads(row[0])
        if not isinstance(state,dict) or not {'files','queue','active','paused','hold','theme','notify'}<=state.keys():
            raise Damaged('Configuração incompleta.')
        files=state['files']
        if not isinstance(files,list) or not isinstance(state['queue'],list):
            raise Damaged('Lista inválida.')
        keys={item['id'] for item in files}
        if len(keys)!=len(files):
            raise Damaged('Identificadores duplicados.')
        for item in files:
            if not {'name','path','agenda','enabled','retry','due','status','timeout'}<=item.keys():
                raise Damaged('Rotina incompleta.')
            if item['agenda']['mode'] not in ('fixed','manual','interval'):
                raise Damaged('Agenda inválida.')
        plan([dict(item,requires=item.get('requires',[])) for item in files],keys)
        jobs=state['queue']+([state['active']] if state['active'] is not None else [])
        if any(j['id'] not in keys or not {'source','attempt'}<=j.keys() for j in jobs):
            raise Damaged('Fila inválida.')
        for entry, in db.execute('SELECT data FROM history ORDER BY seq DESC LIMIT 500'):
            if not isinstance(json.loads(entry),dict):
                raise Damaged('Histórico inválido.')
    except (TypeError,KeyError,AttributeError,ValueError,RecursionError) as exc:
        raise Damaged('Não foi possível ler as rotinas.') from exc
    return state


def read(database):
    path=Path(database)
    if not path.stat().st_size:
        raise Damaged('Arquivo vazio.')
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
            return check(db)
    except sqlite3.DatabaseError as exc:
        # Uma base ocupada ou sem acesso não é evidência de corrupção.
        if getattr(exc,'sqlite_errorcode',0)&255 in (sqlite3.SQLITE_CORRUPT,sqlite3.SQLITE_NOTADB):
            raise Damaged('Arquivo inválido.') from exc
        raise


def temporary(folder):
    return tempfile.NamedTemporaryFile(prefix='PF-cadastro-',suffix='.sqlite3',dir=folder,delete=False)


def copy_database(src,dest):
    started=time.monotonic()
    def progress(status,remaining,total):
        if status in (sqlite3.SQLITE_BUSY,sqlite3.SQLITE_LOCKED) and time.monotonic()-started>4:
            raise OSError('Cadastro ocupado por outro processo.')
    src.backup(dest,pages=512,progress=progress,sleep=.1)


def save_copy(store):
    path=backup_path(store.database)
    with store.lock:
        if store.error or store.db.in_transaction:
            raise ValueError('Confira o cadastro antes de criar uma cópia.')
        with temporary(path.parent) as stream:
            temp=Path(stream.name)
        try:
            with closing(sqlite3.connect(temp)) as dest:
                copy_database(store.db,dest)
                check(dest)
            os.replace(temp,path)
            return path.stat().st_mtime
        finally:
            temp.unlink(missing_ok=True)


def restore(database):
    current=Path(database)
    saved=backup_path(current)
    if any(Path(str(current)+suffix).exists() for suffix in ('-wal','-shm','-journal')):
        raise OSError('Há uma transação pendente. Preserve o perfil inteiro para revisão.')
    with temporary(current.parent) as stream:
        temp=Path(stream.name)
    try:
        with closing(sqlite3.connect(saved.resolve().as_uri()+'?mode=ro',uri=True)) as src, \
             closing(sqlite3.connect(temp)) as dest:
            copy_database(src,dest)
            state=check(dest)
            state.update(paused=True,hold=False,active=None,queue=[],interrupted=[])
            for item in state['files']:
                item.update(enabled=False,due=0,retry=0,needs_test=True,status='review',
                            observed=None,watchState='',watchInfo='',checked=0,
                            message='Cadastro recuperado. Confira a planilha e faça um teste manual.')
            dest.execute('UPDATE state SET data=? WHERE id=1',(json.dumps(state),))
            dest.commit()
            check(dest)
        previous=current.with_name('rotinas-anterior-'+uuid.uuid4().hex+'.sqlite3')
        exists=current.exists()
        if exists:
            current.rename(previous)
        try:
            temp.rename(current)
        except OSError:
            if exists and not current.exists():
                previous.rename(current)
            raise
    finally:
        temp.unlink(missing_ok=True)


def prepare(database,confirm):
    """Retorna False quando o usuário prefere manter o cadastro sem alteração."""
    database=Path(database)
    saved=backup_path(database)
    try:
        read(database)
        return True
    except FileNotFoundError:
        if not saved.exists():
            return True
    except Damaged:
        pass
    if not saved.is_file():
        raise Damaged('Não há cópia local disponível.')
    state=read(saved)
    date=time.strftime('%d/%m/%Y às %H:%M',time.localtime(saved.stat().st_mtime))
    if not confirm(f'O cadastro está ausente ou danificado. Recuperar a cópia de {date} '
                   f'com {len(state["files"])} planilha(s)?\n\nMudanças posteriores podem ficar de fora. '
                   'O arquivo atual, se existir, será preservado. As agendas ficarão desligadas até você '
                   'testar as planilhas e reativá-las.'):
        return False
    restore(database)
    return True
