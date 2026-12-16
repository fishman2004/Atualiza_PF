"""Gera o instalador a partir da mesma árvore extraída do ZIP portátil."""
import os
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import win32api

HERE=Path(__file__).resolve().parent


def compiler():
    choices=[os.environ.get('ISCC'),shutil.which('ISCC.exe')]
    for key in ('LOCALAPPDATA','ProgramFiles(x86)','ProgramFiles'):
        if key in os.environ:
            root=Path(os.environ[key])
            if key=='LOCALAPPDATA':
                root=root/'Programs'
            choices.append(root/'Inno Setup 6'/'ISCC.exe')
    for path in choices:
        if path and Path(path).is_file():
            return Path(path).resolve()
    raise FileNotFoundError('Informe o caminho do ISCC.exe na variável ISCC. Use o Inno Setup 6.7.4.')


def version_of(path):
    info=win32api.GetFileVersionInfo(str(path),'\\')
    return '.'.join(str(value) for key in ('FileVersionMS','FileVersionLS')
                    for value in (info[key]>>16,info[key]&65535))


def build(payload,version,out,sandbox=None,test_id=None):
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',version):
        raise ValueError('Versão inválida.')
    if version_of(payload/'AtualizaPF.exe')!=version+'.0':
        raise ValueError('O executável não corresponde à versão solicitada.')
    out.mkdir(parents=True,exist_ok=True)
    target=out/f'AtualizaPF-v{version}-instalador-win-x64.exe'
    with tempfile.TemporaryDirectory(prefix='PFcompiler-') as tmp:
        base=Path(tmp)
        stamp=base/'version.txt'
        stamp.write_text(version+'.0',encoding='ascii')
        # Reutiliza o PNG de 64 px já incorporado ao ícone do aplicativo.
        data=(HERE.parent/'app.ico').read_bytes()
        logo=base/'logo.png'
        for entry in range(struct.unpack_from('<H',data,4)[0]):
            start=6+entry*16
            if data[start]==64:
                length,offset=struct.unpack_from('<II',data,start+8)
                logo.write_bytes(data[offset:offset+length])
                break
        cmd=[str(compiler()),'/Qp','/O'+str(out.resolve()),'/DPayload='+str(payload.resolve()),
             '/DRelease='+version,'/DStamp='+str(stamp),'/DLogo='+str(logo)]
        if sandbox:
            if not re.fullmatch(r'AtualizaPF\.Teste\.[0-9a-f]{32}',test_id or ''):
                raise ValueError('Identificação de teste inválida.')
            cmd+=['/DSandbox='+str(sandbox.resolve()),'/DTestId='+test_id]
        subprocess.run(cmd+[str(HERE/'AtualizaPF.iss')],check=True,cwd=HERE)
    if version_of(target)!=version+'.0':
        raise ValueError('Versão divergente no instalador.')
    return target
