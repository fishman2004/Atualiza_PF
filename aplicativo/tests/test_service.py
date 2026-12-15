import sys
import tempfile
from datetime import datetime as D
from pathlib import Path
import unittest
from unittest.mock import Mock
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from service import Catalog, DEFAULT, next_time, slots
import excel


def hang(job, channel):
    channel.send(('stage',job['stage']))
    time.sleep(6)


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.home=Path(self.tmp.name)
        self.now=D(2026,12,14,7,59,58).timestamp()
        self.mock=Mock(return_value=('ok','ok'))
        self.open()
        self.a,self.b=self.store.add([str(self.home/n) for n in ('A.xlsx','a.xlsx','~$b.xlsx','b.xlsb','x.txt')])
        self.config=dict(agenda=DEFAULT|dict(mode='interval'),enabled=True,group='Teste',timeout=10,backup=False)
        self.store.command('config',dict(self.config,ids=[self.a]))

    def open(self):
        self.store=Catalog(self.home/'db',lambda:self.now,self.mock)

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def test_queue(self):
        self.now+=5
        self.store.command('run',dict(ids=[self.a]))
        self.store.tick()
        self.assertEqual(self.mock.call_count,1)
        self.assertFalse(self.store.tick())
        self.assertEqual(self.store.get(self.a)['success'],self.now)
        self.store.db.close()
        self.open()
        self.assertEqual(len(self.store.history()),1)
        self.assertEqual(self.store.get(self.a)['success'],self.now)

    def test_suspend(self):
        self.now+=10800
        self.store.tick()
        self.assertEqual(self.mock.call_count,1)
        self.assertFalse(self.store.tick())
        self.now+=36000
        self.assertFalse(self.store.tick())
        self.assertEqual(D.fromtimestamp(self.store.get(self.a)['due']).hour,8)

    def test_pause(self):
        self.store.command('pause',dict(value=True))
        self.now+=3600
        self.assertFalse(self.store.tick())
        self.store.command('run',dict(ids=[self.b]))
        self.assertTrue(self.store.tick())
        self.store.command('pause',dict(value=False))
        self.assertFalse(self.store.tick())
        self.store.command('hold',dict(value=True))
        self.now+=120
        self.assertFalse(self.store.tick())
        self.assertEqual(len(self.store.s['queue']),1)
        self.store.command('cancel',dict(ids=[self.a]))
        self.assertFalse(self.store.s['queue'])

    def test_retry(self):
        self.mock.return_value=('busy','em uso')
        self.now+=10
        self.store.tick()
        self.store.command('run',{'ids':[self.b]})
        self.mock.return_value=('ok','ok')
        self.store.tick()
        self.assertEqual(self.store.get(self.b)['status'],'ok')
        self.mock.return_value=('busy','em uso')
        self.now+=299
        self.assertFalse(self.store.tick())
        self.now+=1
        self.assertTrue(self.store.tick())
        self.now+=599
        self.assertFalse(self.store.tick())
        self.now+=1
        self.assertTrue(self.store.tick())
        self.assertEqual(self.store.get(self.a)['retry'],0)
        self.assertEqual(self.store.get(self.a)['attempt'],3)

    def test_review(self):
        self.mock.return_value=('review','gravação incerta')
        self.now+=10
        self.store.tick()
        self.assertFalse(self.store.get(self.a)['enabled'])
        self.now+=3600
        self.assertFalse(self.store.tick())

    def test_restart(self):
        self.store.s['active']=dict(id=self.a,start=self.now,attempt=1,stage='Salvando',source='Manual')
        self.store.save()
        self.store.db.close()
        self.open()
        self.assertEqual(self.store.history()[0]['status'],'review')
        self.assertFalse(self.store.get(self.a)['enabled'])

    def test_rules(self):
        fixed=DEFAULT|dict(mode='fixed',days=[7],times='13:30, 08:30')
        self.assertEqual(slots(fixed),[510,810])
        self.assertEqual(D.fromtimestamp(next_time(fixed,self.now)).isoweekday(),7)
        for times in ('09:00, 09:00','34:00','   '):
            with self.assertRaises(ValueError):
                slots(fixed|dict(times=times))

    def test_delete_and_export(self):
        f=self.home/'A.xlsx'
        f.write_text('teste')
        self.store.command('run',dict(ids=[self.a]))
        self.store.tick()
        self.store.command('remove',dict(ids=[self.a]))
        self.assertTrue(f.exists())
        target=self.home/'saida.csv'
        self.store.export(target)
        self.assertIn('A.xlsx',target.read_text(encoding='utf-8-sig'))

    def test_watchdog(self):
        for stage in ('Consultas 1/2','Salvando'):
            status,detail=excel.execute(dict(stage=stage,timeout=1.2),print,hang)
            self.assertEqual(status,'review')
            if stage=='Salvando':
                self.assertIn('incerta',detail)


if __name__=='__main__':
    unittest.main()
