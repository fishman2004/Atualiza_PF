"""Compila somente o produto funcional, sem incluir arquivos de teste."""
import sys
from pathlib import Path
import subprocess
base=Path(__file__).resolve().parent
subprocess.run([sys.executable,'-m','PyInstaller','--onefile','--noconfirm','--noupx','--windowed',
                '--name=AtualizaPF','--version-file=version.txt','--icon=app.ico',
                '--add-data=app.ico:.','--add-data=dist/index.html:dist','--hidden-import=win32timezone',
                '--hidden-import=win32wnet','--exclude-module=tkinter','--exclude-module=PIL',
                '--exclude-module=pytest','--exclude-module=IPython','app.py'],cwd=base,check=True)
