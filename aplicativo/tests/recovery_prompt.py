"""Confirma somente a janela de recuperação da instância de ensaio."""
import sys
import time
from pathlib import Path

import win32con
import win32gui
import win32process
from win32com.client import GetObject

parent=int(sys.argv[1])
exe=Path(sys.argv[2]).resolve()
profile=Path(sys.argv[3]).resolve()
assert profile.name.startswith('PFcheck-') and profile.is_dir()
assert (profile/'AtualizaPF'/'rotinas.sqlite3').read_bytes()==b'cadastro de teste danificado'
assert exe.name=='AtualizaPF.exe'
wmi=GetObject('winmgmts:')
for attempt in range(90):
    candidates=[]
    def inspect(hwnd,unused):
        if (win32gui.GetClassName(hwnd)=='#32770' and
                win32gui.GetWindowText(hwnd)=='AtualizaPF · Recuperar cadastro'):
            candidates.append(hwnd)
    win32gui.EnumWindows(inspect,None)
    for hwnd in candidates:
        pid=win32process.GetWindowThreadProcessId(hwnd)[1]
        matches=wmi.ExecQuery(f'SELECT ExecutablePath FROM Win32_Process WHERE ProcessId={pid} AND ParentProcessId={parent}')
        if any(p.ExecutablePath and Path(p.ExecutablePath).samefile(exe) for p in matches):
            button=win32gui.GetDlgItem(hwnd,win32con.IDYES)
            assert win32gui.IsWindowEnabled(button)
            win32gui.PostMessage(button,win32con.BM_CLICK,0,0)
            print('Confirmação de recuperação na instância temporária.',flush=True)
            sys.exit(0)
    time.sleep(.25)
raise TimeoutError('A janela de recuperação não apareceu no ensaio.')
