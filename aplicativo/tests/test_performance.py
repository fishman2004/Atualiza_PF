"""Histórico de teste em banco temporário."""
from datetime import datetime, timedelta
from pathlib import Path
import json
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from service import Catalog
from app import Bridge


class Metrics(unittest.TestCase):
    def setUp(self):
        root=tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.now=datetime(2026,1,3,10,40)
        self.store=Catalog(Path(root.name)/'Histórico #1.sqlite',lambda:self.now.timestamp())
        self.addCleanup(self.store.db.close)
        self.bridge=Bridge(self.store)

    def event(self,end,status='ok',key='a',attempt=1,seconds=10):
        t=end.timestamp()
        row=dict(id=key,path=key+'/Vendas.xlsx',name='Vendas.xlsx',start=t-seconds,end=t,stage='Consultas',
                 status=status,message='teste',attempt=attempt)
        self.store.db.execute('INSERT INTO history(data) VALUES (?)',(json.dumps(row),))

    def test_full_range_and_boundary(self):
        first=self.now.replace(hour=0,minute=0)-timedelta(days=6)
        self.event(first-timedelta(seconds=1))
        self.event(first,'busy')
        for _ in range(811):self.event(self.now)
        self.event(self.now+timedelta(seconds=1))
        self.store.db.commit()
        before=self.store.state()
        self.assertEqual(len(before['history']),500)
        report=self.bridge.performance(7)
        self.assertEqual(report['dates'],['28/12','29/12','30/12','31/12','01/01','02/01','03/01'])
        self.assertEqual(report['rows'][0]['busy'],1)
        self.assertEqual(sum(g['ok'] for g in report['rows']),811)
        self.assertEqual(self.store.state(),before)
        self.assertEqual(report['revision'],before['revision'])

    def test_separate_ids_and_last_result(self):
        self.event(self.now,'busy')
        self.event(self.now,'ok',attempt=2,seconds=3)
        self.event(self.now,'blocked','b',0)
        self.event(self.now,'review','c',seconds=-5)
        self.store.db.commit()
        rows={r['id']:r for r in self.bridge.performance(30)['rows']}
        self.assertEqual(rows['a']['last']['status'],'ok')
        self.assertEqual(rows['a']['issue']['status'],'busy')
        self.assertEqual(rows['a']['duration'],13)
        self.assertEqual(rows['a']['retries'],1)
        self.assertEqual(rows['b']['duration'],0)
        self.assertEqual(rows['b']['blocked'],1)
        self.assertEqual(rows['c']['duration'],0)

    def test_windows(self):
        self.event(self.now-timedelta(days=11))
        self.store.db.commit()
        self.assertFalse(self.bridge.performance(7)['rows'])
        self.assertEqual(len(self.bridge.performance(14)['rows']),1)
        for n in (0,1,31,'7',7.0,None):
            with self.assertRaises(ValueError):self.bridge.performance(n)

if __name__=='__main__':unittest.main()
