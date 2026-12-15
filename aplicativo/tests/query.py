"""Teste de uma consulta Power Query e uma tabela dinâmica com dados sintetizados localmente."""
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import sys
import win32com.client as c
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import excel

def verify():
    with TemporaryDirectory(prefix='PF-query-') as directory:
        path=Path(directory)/'power.xlsx'
        src=Path(directory)/'fonte.csv'
        src.write_text('antigo',encoding='ascii')
        x=c.DispatchEx('Excel.Application')
        x.DisplayAlerts=False
        x.EnableEvents=False
        try:
            wb=x.Workbooks.Add()
            s=wb.Worksheets.Item(1)
            s.Name='Controle'
            wb.Queries.Add('Origem','let dados = Text.FromBinary(File.Contents("'+str(src)+'")), resultado=#table({"Valor"},{{dados}}) in resultado')
            conn='OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=Origem;Extended Properties=""'
            table=s.ListObjects.Add(0,conn,None,1,s.Range('A1'))
            q=table.QueryTable
            q.CommandType=2
            q.CommandText='SELECT * FROM [Origem]'
            q.Refresh(False)
            assert s.Range('A2').Value=='antigo'
            s.Range('C1:D4').Value=(('Setor','Total'),('A',10),('A',4),('B',5))
            pc=wb.PivotCaches().Create(1,'Controle!R1C3:R4C4')
            pt=pc.CreatePivotTable(s.Range('G1'),'Totais')
            pt.PivotFields('Setor').Orientation=1
            pt.AddDataField(pt.PivotFields('Total'),'Soma',-4157)
            wb.SaveAs(str(path),51)
            wb.Close(False)
            checksum=sha256(path.read_bytes()).hexdigest()
            src.rename(Path(directory)/'indisponivel.csv')
            j=dict(path=str(path),timeout=40)
            print('Origem ausente',flush=True)
            status=excel.execute(j,print)
            print(status,flush=True)
            assert status[0]=='review' and checksum==sha256(path.read_bytes()).hexdigest()
            src.write_text('novo',encoding='ascii')
            print('Origem disponível',flush=True)
            status=excel.execute(j,print)
            print(status,flush=True)
            assert status[0]=='ok'
            wb=x.Workbooks.Open(str(path))
            assert wb.Worksheets(1).Range('A2').Value=='novo'
            assert wb.Worksheets(1).PivotTables().Count==1
            wb.Close(False)
        finally:
            if x.Workbooks.Count:
                x.Workbooks(1).Close(False)
            x.Quit()

if __name__=='__main__':
    verify()
