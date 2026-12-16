"""Exercita a agenda com relógio de teste e o Excel instalado."""
import sys
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime
import win32com.client as client
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from service import Catalog,DEFAULT
from probe import create

def main():
    with TemporaryDirectory(prefix='PF-Schedule-') as folder:
        d=Path(folder)
        t=datetime(2026,12,14,7,59,55).timestamp()
        now=[t]
        s=Catalog(d/'teste.sqlite', clock=lambda:now[0])
        source=d/'input.txt'
        source.write_text('antes')
        book=d/'Teste.xlsx'
        x=client.DispatchEx('Excel.Application')
        x.DisplayAlerts=False
        x.EnableEvents=False
        try:
            create(x,book,51,source)
            added=s.add([str(book)])
            s.command('config',dict(ids=added,enabled=True,group='Teste',agenda=DEFAULT|dict(mode='interval'),timeout=1,backup=True))
            assert not s.tick()
            for n,expected in enumerate(['primeira','segunda']):
                source.write_text(expected)
                now[0]=t+5+1800*n
                assert s.tick()
                assert s.history()[0]['source']=='Agenda'
                print(s.history()[0]['message'],flush=True)
                assert s.history()[0]['status']=='ok'
                assert not s.tick()
                wb=x.Workbooks.Open(str(book))
                assert wb.Worksheets(1).Range('B1').Value==expected
                wb.Close(False)
            assert len(list((d/'AtualizaPF - Backups').glob('*.xlsx')))==2
            import backups
            versions=backups.versions(book)
            before=backups.digest(book)
            recovered=s.restore(added[0],versions[0]['name'],str(d))
            wb=x.Workbooks.Open(recovered,ReadOnly=True,UpdateLinks=0)
            assert wb.Worksheets(1).Range('B1').Value=='primeira'
            wb.Close(False)
            assert backups.digest(book)==before
            print('Excel reabriu a versão anterior sem modificar o original.',flush=True)
            isolated=d/'indisponivel'
            isolated.mkdir()
            blocked=isolated/'Bloqueada.xlsx'
            create(x,blocked,51,source)
            checksum=backups.digest(blocked)
            (isolated/backups.SUBDIR).write_text('Destino indisponível')
            key=s.add([str(blocked)])
            s.command('config',dict(ids=key,enabled=False,group='Teste',agenda=DEFAULT,timeout=1,backup=True))
            s.command('run',dict(ids=key))
            assert s.tick()
            result=s.history()[0]
            assert result['status']=='review' and result['stage']=='Criando cópia de segurança',result
            assert backups.digest(blocked)==checksum
            print('Destino de backup bloqueado. Planilha original preservada.',flush=True)
            s.command('config',dict(ids=added,enabled=True,group='Monitorada',agenda=DEFAULT|dict(mode='interval'),
                                   timeout=1,backup=True,watch=str(source)))
            for n in range(4):
                if n!=1:
                    source.write_text('rodada'+str(n))
                    os.utime(source,(time.time()-10,)*2)
                now[0]+=1800
                before=backups.digest(book)
                assert not s.tick()
                limit=time.monotonic()+5
                while s.monitor.pending and time.monotonic()<limit:
                    time.sleep(.01)
                assert not s.monitor.pending
                if n==1:
                    assert not s.tick() and s.get(added[0])['watchState']=='same'
                    assert backups.digest(book)==before
                    continue
                if n==3:
                    source.write_text('alterada depois da leitura')
                    assert s.tick() and s.history()[0]['status']=='review'
                    assert backups.digest(book)==before
                    break
                assert s.tick() and s.history()[0]['status']=='ok',s.history()[0]
                wb=x.Workbooks.Open(str(book),ReadOnly=True,UpdateLinks=0)
                assert wb.Worksheets(1).Range('B1').Value=='rodada'+str(n)
                wb.Close(False)
            print('Monitoramento no Excel confirmado. Duas gravações, uma dispensa e um conflito preservado.',flush=True)
            import excel
            from monitor import source_stamp
            job=dict(path=str(book),watch=str(source),expectedSource=source_stamp(source),backup=True)
            original=backups.digest(book)
            def alter_after_backup(kind,value):
                if kind=='backup':
                    source.write_text('mudou antes de salvar')
            outcome=excel.run_one(job,alter_after_backup)
            assert outcome[0]=='review' and 'fonte mudou' in outcome[1],outcome
            assert source.read_text()=='mudou antes de salvar' and backups.digest(book)==original
            print('Alteração após o backup detectada antes de salvar. Original preservado.',flush=True)
            print('OK: duas rodadas agendadas, dois valores distintos e duas cópias.')
        finally:
            if x.Workbooks.Count:x.Workbooks(1).Close(False)
            x.Quit()
            s.db.close()
if __name__=='__main__':
    main()
