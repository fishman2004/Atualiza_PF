"""Aplicativo Windows AtualizaPF. Toda comunicação da janela é local."""
import multiprocessing
if __name__=='__main__':
    multiprocessing.freeze_support()

import os
import sys
import winreg
from pathlib import Path
import threading
import ctypes
import webview
import backups
import performance
import routines
import recovery
import sqlite3
import excel
import uuid
from service import Catalog

BASE=Path(__file__).resolve().parent
LOCAL=Path(os.environ['LOCALAPPDATA'])/'AtualizaPF'
RUNKEY=r'Software\Microsoft\Windows\CurrentVersion\Run'
LAUNCH='"'+sys.executable+'" --bandeja'


def autorun():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,RUNKEY) as reg:
            return winreg.QueryValueEx(reg,'AtualizaPF')[0]==LAUNCH
    except OSError:
        return False


def set_autorun(enabled):
    if not getattr(sys,'frozen',False):
        raise ValueError('Iniciar com o Windows está disponível no executável empacotado.')
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,RUNKEY,0,winreg.KEY_SET_VALUE) as reg:
        if enabled:
            winreg.SetValueEx(reg,'AtualizaPF',0,winreg.REG_SZ,LAUNCH)
        elif autorun():
            winreg.DeleteValue(reg,'AtualizaPF')


class Bridge:
    def __init__(self,store):
        self._store=store
        self._tray=None
        self._window=None
        self._candidate=None
        self._transfer=None
        self._source=None

    def status(self):
        try:
            saved=recovery.backup_path(self._store.database).stat().st_mtime
        except OSError:
            saved=0
        return dict(self._store.state(),startup=autorun(),tray=bool(self._tray),profileCopy=saved)

    def inspect_files(self,ids):
        return self._store.inspect_files(ids)

    def performance(self,days):
        return performance.report(self._store.database,self._store.clock(),days)

    def pick_source(self,key):
        files=self._window.create_file_dialog(webview.FileDialog.OPEN,allow_multiple=False,
              file_types=('Fonte de dados (*.csv;*.txt;*.json;*.xml;*.xlsx;*.xlsm;*.xlsb;*.xls)',))
        if not files:
            return None
        path=os.path.realpath(files if isinstance(files,str) else files[0])
        with self._store.lock:
            routines.validate_source(path,self._store.get(key)['path'])
        self._source=(key,path)
        return path

    def preview_routines(self):
        self._transfer=None
        try:
            files=self._window.create_file_dialog(webview.FileDialog.OPEN,allow_multiple=False,
                file_types=('Rotinas do AtualizaPF (*.json)',))
            if not files:
                return None
            path=files if isinstance(files,str) else files[0]
            candidate=routines.prepare(self._store,routines.parse(path))
            self._transfer=candidate
            return dict(token=candidate['token'],items=candidate['items'])
        except ValueError as exc:
            return dict(error=str(exc))
        except OSError:
            return dict(error='Não foi possível abrir o arquivo de rotinas.')

    def locate(self,key):
        self._candidate=None
        with self._store.lock:
            old=self._store.get(key)['path']
        extension=Path(old).suffix.lower()
        files=self._window.create_file_dialog(webview.FileDialog.OPEN,allow_multiple=False,
                file_types=(f'Planilha Excel (*{extension})',))
        if not files:
            return None
        path=files if isinstance(files,str) else files[0]
        stamp=excel.status_file(Path(path))
        token=uuid.uuid4().hex
        self._candidate=(token,key,old,path,stamp)
        return dict(token=token,path=path)

    def versions(self,key):
        try:
            with self._store.lock:
                path=self._store.get(key)['path']
            return dict(items=backups.versions(path))
        except (OSError, ValueError):
            return dict(error='Não foi possível acessar a pasta de backups.')

    def request(self,op,data):
        try:
            msg=''
            if self._store.error and op not in ('exit','hide','export','recover'):
                raise ValueError(self._store.error)
            if op=='copyProfile':
                with self._store.lock:
                    if self._store.stopping or self._store.pending() or self._store.monitor.pending:
                        raise ValueError('Aguarde o fim das verificações e da fila para criar uma cópia.')
                    recovery.save_copy(self._store)
                msg='Cópia do cadastro criada e verificada.'
            elif op=='pick':
                files=self._window.create_file_dialog(webview.FileDialog.OPEN,allow_multiple=True,
                    file_types=('Planilhas Excel (*.xlsx;*.xlsm;*.xlsb;*.xls)',))
                if files:
                    n=len(self._store.add(files))
                    msg=f'Arquivos adicionados: {n}. Novos arquivos estão no modo manual.' if n else 'Nenhum arquivo novo. Confira duplicatas, formato e arquivos temporários.'
            elif op=='relocate':
                candidate=self._candidate
                if not candidate or data.get('token')!=candidate[0]:
                    raise ValueError('Escolha o novo arquivo novamente.')
                n=self._store.relocate(*candidate[1:])
                self._candidate=None
                msg=f'Caminho atualizado. Agendas desativadas para este arquivo e {n} dependente(s). Faça um teste manual.'
            elif op=='recover':
                directory=self._window.create_file_dialog(webview.FileDialog.FOLDER)
                if not directory:
                    return dict(ok=False,message='')
                path=directory if isinstance(directory,str) else directory[0]
                msg='Cópia recuperada em '+self._store.restore(data['id'],data['name'],path)
            elif op=='importRoutines':
                if not self._transfer or data.get('token')!=self._transfer['token']:
                    raise ValueError('Escolha o arquivo novamente e confira a prévia.')
                count=routines.apply(self._store,self._transfer)
                self._transfer=None
                msg=f'Rotinas adicionadas: {count}. As agendas importadas estão desligadas.'
            elif op=='exportRoutines':
                dest=self._window.create_file_dialog(webview.FileDialog.SAVE,save_filename='AtualizaPF-rotinas.json',
                    file_types=('Rotinas do AtualizaPF (*.json)',))
                if not dest:
                    return dict(ok=False,message='')
                routines.export(self._store,dest if isinstance(dest,str) else dest[0])
                msg='Rotinas exportadas. Guarde o arquivo em um local privado.'
            elif op=='export':
                dest=self._window.create_file_dialog(webview.FileDialog.SAVE,save_filename='AtualizaPF-historico.csv',file_types=('Histórico (*.csv)',))
                if dest:
                    path=Path(dest if isinstance(dest,str) else dest[0])
                    if path.suffix.lower()!='.csv':
                        raise ValueError('Escolha um arquivo CSV.')
                    try:
                        self._store.export(path)
                    except FileExistsError:
                        raise ValueError('Escolha um nome novo. O arquivo existente foi preservado.')
                    msg='Histórico exportado.'
            elif op=='startup':
                set_autorun(data['value'])
                msg='Preferência de início atualizada.'
            elif op=='exit':
                if not self._store.shutdown():
                    raise ValueError('Aguarde o arquivo atual terminar antes de sair.')
                if not self._store.error:
                    try:
                        recovery.save_copy(self._store)
                    except (OSError,sqlite3.Error,ValueError):
                        ctypes.windll.user32.MessageBoxW(0,'O cadastro foi salvo, mas a cópia de recuperação não pôde ser atualizada. Confira o espaço em disco.','AtualizaPF',48)
                self._window.destroy()
            elif op=='hide':
                if self._tray:
                    self._window.hide()
                else:
                    self._window.minimize()
            else:
                if op=='config' and data.get('watch'):
                    ids=data.get('ids',[])
                    with self._store.lock:
                        if len(ids)!=1 or (self._source!=(ids[0],data['watch']) and
                              self._store.get(ids[0]).get('watch')!=data['watch']):
                            raise ValueError('Escolha a fonte de dados pelo seletor de arquivos.')
                self._store.command(op,data)
                msg={'run':'Enviado para a fila.','config':'Configuração salva.','remove':'Cadastro removido. Os arquivos foram preservados.'}.get(op,'')
            return dict(ok=True,message=msg)
        except ValueError as exc:
            return dict(ok=False,message=str(exc))
        except Exception:
            return dict(ok=False,message='Não foi possível concluir a operação. Verifique os dados e as permissões.')


def start():
    # Instância única no perfil local. O arquivo de bloqueio não contém dados do usuário.
    import msvcrt
    try:
        LOCAL.mkdir(parents=True,exist_ok=True)
        lock=(LOCAL/'session.lock').open('a+b')
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        ctypes.windll.user32.MessageBoxW(0,'Perfil indisponível. Confira se o AtualizaPF está aberto na bandeja, se há uma instalação em andamento ou se falta permissão para gravar.','AtualizaPF',64)
        return
    database=LOCAL/'rotinas.sqlite3'
    def confirm(message):
        return ctypes.windll.user32.MessageBoxW(0,message,'AtualizaPF · Recuperar cadastro',0x134)==6
    try:
        if not recovery.prepare(database,confirm):
            lock.close()
            return
        store=Catalog(database)
    except (sqlite3.Error,OSError,ValueError,TypeError,KeyError):
        ctypes.windll.user32.MessageBoxW(0,'Não foi possível abrir o cadastro com segurança. Nenhuma agenda foi iniciada. Confira as permissões e preserve a pasta para revisão.\n\n'+str(LOCAL),'AtualizaPF',16)
        lock.close()
        return
    api=Bridge(store)
    html=(BASE/'dist/index.html').read_text(encoding='utf8')
    webview.settings.update(ALLOW_FILE_URLS=False,ALLOW_DOWNLOADS=False,SHOW_DEFAULT_MENUS=False)
    win=webview.create_window('AtualizaPF',html=html,js_api=api,width=1220,height=810,
            min_size=(755,520),background_color='#F6F8FA',text_select=True)
    api._window=win
    launched=False

    def restore(*args):
        win.show()
        win.restore()
        win.native.Activate()

    def show_message(text):
        if api._tray:
            api._tray.BalloonTipTitle='AtualizaPF'
            api._tray.BalloonTipText=text[:240]
            api._tray.ShowBalloonTip(4500)

    def setup():
        nonlocal launched
        if launched:
            return
        launched=True
        try:
            from System import Action
            from System.Windows.Forms import NotifyIcon,ContextMenuStrip
            from System.Drawing import Icon
            def attach():
                tray=NotifyIcon()
                tray.Icon=Icon(str(BASE/'app.ico'))
                tray.Text='AtualizaPF • Abrir janela'
                tray.DoubleClick+=restore
                menu=ContextMenuStrip()
                item=menu.Items.Add('Abrir AtualizaPF')
                item.Click+=restore
                tray.ContextMenuStrip=menu
                tray.Visible=True
                api._tray=tray
            win.native.Invoke(Action(attach))
            store.alert=show_message
        except Exception:
            api._tray=None
        threading.Thread(target=store.loop,daemon=True).start()
        if '--bandeja' in sys.argv and api._tray:
            win.hide()

    def minimized():
        if api._tray and not store.stopping:
            win.hide()

    def closing():
        if store.stopping:
            return True
        threading.Thread(target=win.evaluate_js,args=('window.solicitarSaida && window.solicitarSaida()',),daemon=True).start()
        return False

    def closed():
        if api._tray:
            api._tray.Visible=False
            api._tray.Dispose()
    win.events.loaded+=setup
    win.events.minimized+=minimized
    win.events.closing+=closing
    win.events.closed+=closed
    webview.start(gui='edgechromium',private_mode=True,icon=str(BASE/'app.ico'))
    lock.close()


if __name__=='__main__':
    start()
