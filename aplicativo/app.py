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

    def status(self):
        return dict(self._store.state(),startup=autorun(),tray=bool(self._tray))

    def request(self,op,data):
        try:
            msg=''
            if op=='pick':
                files=self._window.create_file_dialog(webview.FileDialog.OPEN,allow_multiple=True,
                    file_types=('Planilhas Excel (*.xlsx;*.xlsm;*.xlsb;*.xls)',))
                if files:
                    n=len(self._store.add(files))
                    msg=f'Arquivos adicionados: {n}. Novos arquivos estão no modo manual.' if n else 'Nenhum arquivo novo. Confira duplicatas, formato e arquivos temporários.'
            elif op=='export':
                dest=self._window.create_file_dialog(webview.FileDialog.SAVE,save_filename='AtualizaPF-historico.csv',file_types=('Histórico (*.csv)',))
                if dest:
                    path=Path(dest if isinstance(dest,str) else dest[0])
                    if path.suffix.lower()!='.csv':
                        raise ValueError('Escolha um arquivo CSV.')
                    self._store.export(path)
                    msg='Histórico exportado.'
            elif op=='startup':
                set_autorun(data['value'])
                msg='Preferência de início atualizada.'
            elif op=='exit':
                if not self._store.shutdown():
                    raise ValueError('Aguarde o arquivo atual terminar antes de sair.')
                self._window.destroy()
            elif op=='hide':
                if self._tray:
                    self._window.hide()
                else:
                    self._window.minimize()
            else:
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
    LOCAL.mkdir(parents=True,exist_ok=True)
    lock=(LOCAL/'session.lock').open('a+b')
    lock.seek(0)
    try:
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        ctypes.windll.user32.MessageBoxW(0,'O AtualizaPF já está em execução. Confira os ícones junto ao relógio.','AtualizaPF',64)
        return
    store=Catalog(LOCAL/'rotinas.sqlite3')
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
