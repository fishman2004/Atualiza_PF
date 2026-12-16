"""Exercita o instalador com diretórios de teste e sem registrar o produto no Windows."""
import hashlib
import subprocess
import time
import uuid
import winreg
from pathlib import Path

from win32com.client import Dispatch

from .build import build, version_of


def invoke(exe,log,*args,blocked=False):
    cmd=[str(exe),'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-','/LOG='+str(log),*args]
    result=subprocess.run(cmd,timeout=100,creationflags=subprocess.CREATE_NO_WINDOW)
    if blocked!=(result.returncode!=0):
        details=log.read_text('utf8',errors='replace')[-1400:] if log.exists() else ''
        raise RuntimeError(f'Resultado inesperado em {log.name} ({result.returncode}).\n'+details)


def check_files(payload,target):
    for src in payload.rglob('*'):
        if src.is_file():
            item=target/src.relative_to(payload)
            if not item.is_file() or item.read_bytes()!=src.read_bytes():
                raise ValueError('Arquivo instalado divergente: '+src.name)


def check_shortcut(link,exe):
    if not link.is_file():
        raise ValueError('Atalho ausente: '+link.name)
    shortcut=Dispatch('WScript.Shell').CreateShortcut(str(link))
    if not Path(shortcut.TargetPath).samefile(exe):
        raise ValueError('Destino incorreto no atalho.')


def exercise(payload,version,stage,previous=None):
    test_id='AtualizaPF.Teste.'+uuid.uuid4().hex
    dummy='Software\\'+test_id
    registration='Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\'+test_id+'_is1'
    def lookup(key,name):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key) as reg:
                return winreg.QueryValueEx(reg,name)[0]
        except FileNotFoundError:
            return None
    def simulate(value):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,dummy) as reg:
            winreg.SetValueEx(reg,'AtualizaPF',0,winreg.REG_SZ,value)
    try:
        run_checks(payload,version,stage,previous,test_id,registration,dummy,lookup,simulate)
    finally:
        # Apenas chaves geradas para esta execução. A entrada real de início não é usada.
        for key in (dummy,registration):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER,key)
            except FileNotFoundError:
                pass


def run_checks(payload,version,stage,previous,test_id,registration,dummy,lookup,simulate):
    profile=(stage/'perfil de teste').resolve()
    root=profile/'Local'
    target=root/'Programs'/'AtualizaPF'
    menu=profile/'Menu'/'AtualizaPF.lnk'
    desktop=profile/'Desktop'/'AtualizaPF.lnk'
    for folder in (profile/'Desktop',profile/'Menu',root/'AtualizaPF',target):
        folder.mkdir(parents=True,exist_ok=False)
    database=root/'AtualizaPF'/'rotinas.sqlite3'
    database.write_bytes(b'perfil de teste preservado')
    lock=database.with_name('session.lock')
    lock.touch()
    binary=target/'AtualizaPF.exe'
    marker=target/'AtualizaPF.version'
    setup=build(payload,version,stage/'ensaio',profile,test_id)
    if previous:
        oldpayload,oldversion=previous
        old=build(oldpayload,oldversion,stage/'anterior',profile,test_id)
    else:
        old=setup
    unknown=target/'arquivo particular.txt'
    unknown.write_bytes(b'manter')
    invoke(setup,stage/'pasta.log',blocked=True)
    assert not binary.exists() and unknown.read_bytes()==b'manter'
    unknown.unlink()
    invoke(old,stage/'instalar.log','/TASKS=""')
    check_files(previous[0] if previous else payload,target)
    assert not desktop.exists()
    check_shortcut(menu,binary)
    assert marker.exists()
    assert lookup(registration,'DisplayVersion')==(previous[1] if previous else version)
    assert lookup(registration,'DisplayName')=='AtualizaPF (teste temporário)'
    simulate('Outra cópia')
    invoke(setup,stage/'conflito.log',blocked=True)
    assert lookup(dummy,'AtualizaPF')=='Outra cópia'
    expected='"'+str(binary)+'" --bandeja'
    simulate(expected)
    with lock.open('a+b'):
        invoke(setup,stage/'ocupado.log',blocked=True)
    unknown.write_bytes(b'manter')
    invoke(setup,stage/'atualizar.log','/TASKS=desktopicon')
    check_files(payload,target)
    check_shortcut(menu,binary)
    check_shortcut(desktop,binary)
    assert version_of(binary)==version+'.0'
    assert lookup(registration,'DisplayVersion')==version
    assert lookup(dummy,'AtualizaPF')==expected
    stamp=marker.read_bytes()
    assert stamp.decode('ascii')==version+'.0'
    if not previous:
        marker.write_text('30.0.0.0','ascii')
    invoke(old,stage/'retrocesso.log',blocked=True)
    if not previous:
        marker.write_bytes(stamp)
    assert marker.read_bytes()==stamp
    check_files(payload,target)
    assert unknown.read_bytes()==b'manter'
    assert database.read_bytes()==b'perfil de teste preservado'
    uninstaller,=list((target/'uninstall').glob('unins*.exe'))
    assert Path(lookup(registration,'UninstallString').strip('"')).samefile(uninstaller)
    with lock.open('a+b'):
        invoke(uninstaller,stage/'remocao-bloqueada.log',blocked=True)
    assert binary.exists()
    invoke(uninstaller,stage/'remover.log')
    for _ in range(80):
        if not uninstaller.exists():
            break
        time.sleep(.1)
    assert not any(p.exists() for p in (binary,marker,menu,desktop,uninstaller))
    assert lookup(dummy,'AtualizaPF') is None
    assert lookup(registration,'DisplayName') is None
    assert unknown.read_bytes()==b'manter'
    assert database.read_bytes()==b'perfil de teste preservado'
    print('Instalador validado. Registro, atalhos, bloqueios e remoção conferidos.',flush=True)


def distribute(payload,package,version,stage):
    exercise(payload,version,stage)
    installer=build(payload,version,stage)
    sha=hashlib.sha256(installer.read_bytes()).hexdigest()
    with (stage/'SHA256SUMS.txt').open('a',encoding='ascii') as manifest:
        manifest.write(sha+'  '+installer.name+'\n')
    print('Instalador compilado',installer.name,sha,flush=True)
    return installer,sha
