import hashlib
import json
import sys
import zipfile
from pathlib import Path
from PyInstaller.archive.readers import CArchiveReader

here=Path(__file__).resolve().parent
exe=here/'dist/AtualizaPF.exe'
app=CArchiveReader(str(exe))
assert app.extract('dist\\index.html')==(here/'dist/index.html').read_bytes()
mods=app.open_embedded_archive('PYZ.pyz').toc
assert {'win32com.client','service','excel','sqlite3','backups','chains','performance','monitor','routines','recovery'}<=set(mods)
out=Path(sys.argv[1]) if len(sys.argv)>1 else here/'release'
out.mkdir(exist_ok=True)
version=json.loads((here/'package.json').read_text('utf8'))['version']
zip_path=out/f'AtualizaPF-v{version}-win-x64.zip'
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(exe,exe.name)
    z.write(here/'LEIA-ME.txt','LEIA-ME.txt')
    z.write(here.parent/'LICENSE','LICENSE')
    for license in sorted((here/'licenses').glob('*.txt')):
        z.write(license,'licenses/'+license.name)
with zipfile.ZipFile(zip_path) as z:
    assert not z.testzip()
    assert z.read(exe.name)==exe.read_bytes()
    print(len(z.namelist()),'arquivos')
sha=hashlib.sha256(zip_path.read_bytes()).hexdigest()
(out/'SHA256SUMS.txt').write_text(sha+'  '+zip_path.name+'\n',encoding='ascii')
print(sha,zip_path.name)
