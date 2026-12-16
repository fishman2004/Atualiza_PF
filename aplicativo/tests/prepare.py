"""Somente dados sintéticos. Cria um catálogo novo em área de teste vazia."""
import sys
from pathlib import Path
import win32com.client as client
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from service import Catalog
from probe import create

target=Path(sys.argv[1]).resolve()
assert target.is_dir() and not any(target.iterdir()) and target.name.startswith('PFcheck-')
folder=target/'AtualizaPF'
folder.mkdir()
db=Catalog(folder/'rotinas.sqlite3')
app=client.DispatchEx('Excel.Application')
app.DisplayAlerts=False
app.EnableEvents=False
try:
    source=target/'origem.txt'
    source.write_text('antigo')
    create(app,target/'Vendas.xlsx',51,source)
    create(app,target/'Estoque.xlsb',50)
    create(app,target/'Custos.xlsm',52)
    create(app,target/'Legado.xls',56)
    source.write_text('novo')
    db.add([str(target/n) for n in ('Vendas.xlsx','Estoque.xlsb','Custos.xlsm','Legado.xls')])
finally:
    db.db.close()
    app.Quit()
