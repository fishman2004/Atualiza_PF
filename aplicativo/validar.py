"""Validação local. Os testes usam dados sintéticos e não publicam pacotes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

BASE=Path(__file__).resolve().parent
RELEASE=BASE/'release'


def run(*command):
    print('>',*command,flush=True)
    subprocess.run(command,cwd=BASE,check=True)


def check_bundle(package,version):
    expected={'AtualizaPF.exe','LEIA-ME.txt','LICENSE'}
    expected.update('licenses/'+p.name for p in (BASE/'licenses').glob('*.txt'))
    with zipfile.ZipFile(package) as archive:
        if len(archive.namelist())!=len(expected) or set(archive.namelist())!=expected or archive.testzip():
            raise ValueError('Conteúdo inesperado ou ZIP corrompido.')
        if version not in archive.read('LEIA-ME.txt').decode('utf8').splitlines()[0]:
            raise ValueError('Versão divergente no manual.')
        if archive.read('AtualizaPF.exe')!=(BASE/'dist/AtualizaPF.exe').read_bytes():
            raise ValueError('Executável diferente do compilado.')
        if archive.read('LICENSE')!=(BASE.parent/'LICENSE').read_bytes():
            raise ValueError('Licença divergente.')
    sha=hashlib.sha256(package.read_bytes()).hexdigest()
    if (package.parent/'SHA256SUMS.txt').read_text('ascii').splitlines()[0].split()!=[sha,package.name]:
        raise ValueError('SHA-256 divergente.')
    return sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--completo',action='store_true',help='Inclui Excel, compilação e teste nativo do ZIP.')
    args=parser.parse_args()
    if not __debug__ or os.getenv('PYTHONOPTIMIZE'):
        raise RuntimeError('Execute sem otimização para manter as verificações dos testes.')
    if sys.platform!='win32':
        raise RuntimeError('Use o Windows para executar os testes do aplicativo.')
    python=sys.executable
    npm=shutil.which('npm.cmd')
    if not npm or not (BASE/'node_modules').is_dir():
        raise RuntimeError('Instale o Node.js e execute npm ci em aplicativo.')
    version=json.loads((BASE/'package.json').read_text('utf8'))['version']
    for name in ('version.txt','src/main.tsx','LEIA-ME.txt'):
        if version not in (BASE/name).read_text('utf8'):
            raise ValueError('Confira a versão em '+name)
    run(python,'-m','unittest','discover','-s','tests','-p','test_*.py')
    run(npm,'run','build')
    run(npm,'test')
    run(npm,'run','e2e')
    if not args.completo:
        print('Validação básica concluída. Excel e executável não foram testados.')
        return
    from installer.build import compiler
    from installer.checks import distribute
    compiler()
    for name in ('probe','query','scheduled_excel'):
        run(python,'tests/'+name+'.py')
    run(python,'package_app.py')
    with tempfile.TemporaryDirectory(prefix='PFvalidar-') as tmp:
        stage=Path(tmp)
        run(python,'release.py',str(stage))
        package=stage/f'AtualizaPF-v{version}-win-x64.zip'
        sha=check_bundle(package,version)
        with zipfile.ZipFile(package) as archive:
            archive.extractall(stage/'extraido')
        run('node','tests/windows.mjs',str(stage/'extraido/AtualizaPF.exe'),python)
        if check_bundle(package,version)!=sha:
            raise ValueError('O pacote mudou durante a validação.')
        installer,installer_sha=distribute(stage/'extraido',package,version,stage)
        RELEASE.mkdir(exist_ok=True)
        for src in (package,installer,stage/'SHA256SUMS.txt'):
            shutil.copyfile(src,RELEASE/src.name)
        if hashlib.sha256((RELEASE/installer.name).read_bytes()).hexdigest()!=installer_sha:
            raise ValueError('O instalador mudou durante a cópia.')
        check_bundle(RELEASE/package.name,version)
        print('Pacote testado',package.name,sha,flush=True)


if __name__=='__main__':
    main()
