"""Cria e valida o ZIP distribuível. Não publica arquivos."""
from pathlib import Path
import hashlib,zipfile
from PyInstaller.archive.readers import CArchiveReader

base=Path(__file__).resolve().parent
exe=base/'dist'/'AtualizaPF-Demo.exe'
archive=CArchiveReader(str(exe))
assert archive.extract('dist\\index.html')==(base/'dist'/'index.html').read_bytes()
assert not any(k.startswith(('win32com','openpyxl','xlwings')) for k in archive.open_embedded_archive('PYZ.pyz').toc)
output=base/'release'
output.mkdir(exist_ok=True)
package=output/'AtualizaPF-Demo-v0.1.0-win-x64.zip'
items=[(exe,exe.name),(base/'LEIA-ME.txt','LEIA-ME.txt'),(base/'docs/AtualizaPF-Guia-da-demo.pdf','AtualizaPF-Guia-da-demo.pdf')]
items.extend((n,'licenses/'+n.name) for n in sorted((base/'licenses').glob('*.txt')))
with zipfile.ZipFile(package,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for n,target in items:
        z.write(n,target)
with zipfile.ZipFile(package) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(items)
    assert z.read(exe.name)==exe.read_bytes()
digest=hashlib.sha256(package.read_bytes()).hexdigest()
(output/'SHA256SUMS.txt').write_text(digest+'  '+package.name+'\n',encoding='ascii')
print(package.name,len(items),digest)
