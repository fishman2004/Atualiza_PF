"""Cópias do AtualizaPF. Limites opcionais aplicados a arquivos verificados."""
from datetime import datetime
from pathlib import Path
import hashlib
import os
import re
import shutil
import tempfile

SUBDIR='AtualizaPF - Backups'


def folder(path):
    d=Path(path).parent/SUBDIR
    if d.is_symlink() or d.is_junction():
        raise ValueError('A pasta de backups não pode ser um atalho.')
    return d


def matches(path,name):
    return isinstance(name,str) and bool(re.fullmatch(r'\d{8}-\d{6}-\d{6}_'+re.escape(Path(path).name),name))


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def verified_copy(source,destination,expected=None):
    """Só publicar um nome final após conferir todos os bytes no mesmo volume."""
    temporary=None
    try:
        with source.open('rb') as src, tempfile.NamedTemporaryFile(
            dir=destination.parent, prefix='~PF-', suffix='.partial', delete=False
        ) as out:
            temporary=Path(out.name)
            shutil.copyfileobj(src,out)
            out.flush()
            os.fsync(out.fileno())
        checksum=digest(temporary)
        if not temporary.stat().st_size or checksum!=digest(source) or (expected and checksum!=expected):
            raise ValueError('Cópia incompleta ou origem alterada. Confira o arquivo e tente novamente.')
        if os.name=='nt':
            # No Windows, rename recusa um destino existente, mesmo se surgiu durante a cópia.
            temporary.rename(destination)
            temporary=None
        else:
            os.link(temporary,destination)
        return checksum
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def archive(path):
    d=folder(path)
    d.mkdir(exist_ok=True)
    dest=d/(datetime.now().strftime('%Y%m%d-%H%M%S-%f_')+path.name)
    checksum=verified_copy(path,dest)
    return {'name':dest.name,'sha':checksum}


def versions(path):
    d=folder(path)
    if not d.exists():
        return []
    found=[]
    for p in d.iterdir():
        if not matches(path,p.name) or p.is_symlink() or not p.is_file():
            continue
        try:
            dt=datetime.strptime(p.name[:22],'%Y%m%d-%H%M%S-%f')
            size=p.stat().st_size
            if size:
                found.append(dict(name=p.name,date=dt.strftime('%d/%m/%Y %H:%M:%S'),bytes=size))
        except (ValueError,FileNotFoundError):
            continue
    return sorted(found,key=lambda item:item['name'],reverse=True)


def recover(path,name,directory,checksum=None):
    if not matches(path,name):
        raise ValueError('Selecione uma versão da lista.')
    src=folder(path)/name
    if src.is_symlink() or not src.is_file() or not src.stat().st_size:
        raise ValueError('Versão indisponível. Reabra a lista de backups.')
    fingerprint=digest(src)
    if checksum and checksum!=fingerprint:
        raise ValueError('O backup foi alterado após a criação. Confira o arquivo manualmente.')
    target=Path(directory)/('Recuperado-'+name)
    try:
        verified_copy(src,target,fingerprint)
    except FileExistsError:
        raise ValueError('Já existe uma cópia com esse nome. Escolha outra pasta.')
    return str(target)


def prune(path,records,keep):
    """Remover somente versões rastreadas, íntegras e autorizadas após um novo salvamento."""
    if not keep:
        return [],0
    d=folder(path)
    intact,forgotten=[],[]
    for name,sha in records:
        if not matches(path,name):
            continue
        p=d/name
        if p.is_symlink():
            continue
        try:
            st=p.stat()
        except FileNotFoundError:
            forgotten.append(name)
            continue
        if st.st_nlink==1 and st.st_size>0 and p.is_file() and digest(p)==sha:
            intact.append((p,sha,st.st_ino))
    removed=0
    for p,sha,identity in intact[keep:]:
        st=p.stat()
        if not p.is_symlink() and st.st_nlink==1 and st.st_ino==identity and digest(p)==sha:
            p.unlink()
            forgotten.append(p.name)
            removed+=1
    return forgotten,removed
