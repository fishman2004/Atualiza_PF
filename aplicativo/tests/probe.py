"""Testes de integração exclusivamente em um diretório temporário novo."""
import sys
import tempfile
import hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import excel
import win32com.client as client

def fingerprint(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def create(x,p,fmt,txt=None):
    wb=x.Workbooks.Add()
    try:
        s=wb.Worksheets(1)
        s.Name='Controle'
        s.Range('A1').Value=5
        s.Range('A2').Formula='=A1+3'
        if txt:
            qt=s.QueryTables.Add('TEXT;'+str(txt),s.Range('B1'))
            qt.TextFileParseType=1
            qt.RefreshOnFileOpen=False
            qt.Refresh(False)
        wb.SaveAs(str(p),fmt)
    finally:
        wb.Close(False)


def run():
    with tempfile.TemporaryDirectory(prefix='PF-Prova-') as tmp:
        home=Path(tmp)
        x=client.DispatchEx('Excel.Application')
        x.DisplayAlerts=False
        x.EnableEvents=False
        try:
            txt=home/'input.txt'
            txt.write_text('antigo')
            base=home/'teste.xlsx'
            create(x,base,51,txt)
            # A origem é deslocada e o resultado em cache continua no arquivo.
            txt.rename(home/'anterior.txt')
            case={'path':str(base),'timeout':26}
            checksum=fingerprint(base)
            result=excel.execute(case,print)
            print('Falha induzida',result,flush=True)
            assert result[0]=='review' and checksum==fingerprint(base)
            txt.write_text('novo')
            result=excel.execute(case|{'backup':True},print)
            print('Consulta válida',result,flush=True)
            assert result[0]=='ok'
            assert fingerprint(next((home/'AtualizaPF - Backups').glob('*.xlsx')))==checksum
            check=x.Workbooks.Open(str(base))
            assert check.Worksheets(1).Range('B1').Value=='novo'
            print('Bloqueio',flush=True)
            assert excel.execute(case,print)[0]=='busy'
            assert check.Worksheets(1).Range('A2').Value==8
            check.Close(False)
            checksum=fingerprint(base)
            assert excel.execute(case|{'rule':{'sheet':'Controle','cell':'B1','kind':'text','expected':'invalido'}},print)[0]=='review'
            assert checksum==fingerprint(base)
            for ext,fmt in [('xlsx',51),('xlsm',52),('xlsb',50),('xls',56)]:
                f=home/('planilha.'+ext)
                create(x,f,fmt)
                old=fingerprint(f)
                job=dict(path=str(f),timeout=30)
                status=excel.execute(job,print)
                print(ext,status,flush=True)
                assert status[0]=='ok' and f.is_file() and f.stat().st_size>0
                if ext=='xls':
                    assert fingerprint(home/'AtualizaPF - Backups'/job['snapshot']['name'])==old
                    assert not list(home.glob('~PF-*'))
                confirm=x.Workbooks.Open(str(f),ReadOnly=True)
                try:
                    assert confirm.Worksheets(1).Range('A2').Value==8
                finally:
                    confirm.Close(False)
            print('OK',flush=True)
        finally:
            x.Quit()
if __name__=='__main__':
    run()
