"""Gerar o binário da demo a partir da interface compilada."""
from pathlib import Path
import subprocess
import sys

base = Path(__file__).resolve().parent
if not (base / 'dist/index.html').exists():
    raise SystemExit('Compile a interface com npm run build.')
subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--noupx',
    '--name', 'AtualizaPF-Demo', '--onefile', '--windowed', '--icon=app.ico',
    '--version-file=version.txt','--add-data=dist/index.html:dist',
    '--exclude-module=win32com', '--exclude-module=tkinter','--exclude-module=PIL',
    '--exclude-module=pytest', '--exclude-module=IPython', 'app.py'],cwd=base,check=True)
