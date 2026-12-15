"""Fecha somente a janela oculta iniciada pelo teste pai informado."""
import ctypes as c
from ctypes import wintypes as w
import sys
import subprocess
from pathlib import Path

ppid=int(sys.argv[1])
exe=Path(sys.argv[2]).resolve()
cmd=f"Get-CimInstance Win32_Process -Filter 'ParentProcessId = {ppid}' | Where-Object {{$_.Name -eq 'AtualizaPF-Demo.exe'}} | Select-Object -ExpandProperty ProcessId"
pids={int(s) for s in subprocess.check_output(['powershell.exe','-NoProfile','-Command',cmd],text=True).split() if s.isdecimal()}
u=c.windll.user32
k=c.windll.kernel32
k.OpenProcess.restype=w.HANDLE
@c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
def visit(hwnd,_):
    pid=w.DWORD()
    u.GetWindowThreadProcessId(w.HWND(hwnd),c.byref(pid))
    if pid.value in pids:
        title=c.create_unicode_buffer(100)
        u.GetWindowTextW(w.HWND(hwnd),title,100)
        if title.value=='AtualizaPF Demo':
            h=w.HANDLE(k.OpenProcess(0x1000,False,pid.value))
            p=c.create_unicode_buffer(32768)
            n=w.DWORD(len(p))
            try:
                if k.QueryFullProcessImageNameW(h,0,p,c.byref(n)) and Path(p.value).resolve()==exe:
                    u.PostMessageW(w.HWND(hwnd),16,0,0)
            finally:
                k.CloseHandle(h)
    return True
u.EnumWindows(visit,0)
