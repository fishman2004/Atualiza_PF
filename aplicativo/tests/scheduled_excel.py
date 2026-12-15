"""Exercita a agenda com relógio de teste e o Excel instalado."""
import sys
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
            print('OK: duas rodadas agendadas, dois valores distintos e duas cópias.')
        finally:
            if x.Workbooks.Count:x.Workbooks(1).Close(False)
            x.Quit()
            s.db.close()
if __name__=='__main__':
    main()
