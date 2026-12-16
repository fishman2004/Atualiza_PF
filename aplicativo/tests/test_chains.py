import json,sys,unittest,tempfile
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from service import Catalog, DEFAULT
import backups


class Flows(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)
        self.now=100000
        self.engine=Mock(return_value=('ok','ok'))
        self.c=Catalog(self.path/'db',lambda:self.now,self.engine)
        self.a,self.b,self.d,self.e=self.c.add([str(self.path/(n+'.xlsx')) for n in 'ABDE'])
        self.configure(self.b,[self.a])
        self.configure(self.d,[self.b])

    def configure(self,key,parents):
        self.c.command('config',dict(ids=[key],agenda=DEFAULT,enabled=False,backup=True,keep=3,
                                     timeout=1,group='Teste',requires=parents))

    def call(self,*keys):
        self.c.command('run',dict(ids=keys))

    def drain(self):
        for i in range(12):
            if not self.c.tick():return
        self.fail('loop')

    def order(self):
        return [c.args[0]['id'] for c in self.engine.call_args_list]

    def tearDown(self):
        self.c.db.close()
        self.tmp.cleanup()

    def test_diamond(self):
        self.configure(self.e,[self.a])
        self.configure(self.d,[self.b,self.e])
        self.call(self.d,self.b)
        self.drain()
        self.assertEqual(self.order(),[self.a,self.b,self.e,self.d])

    def test_reject_cycle_and_orphan(self):
        with self.assertRaises(ValueError):self.configure(self.a,[self.d])
        with self.assertRaises(ValueError):self.configure(self.d,[self.d])
        with self.assertRaises(ValueError):self.c.command('remove',dict(ids=[self.a]))
        self.assertEqual(self.c.get(self.a)['requires'],[])

    def test_failed_base_does_not_save_dependents(self):
        self.call(self.d,self.e)
        self.engine.side_effect=[('review','erro'),('ok','ok')]
        self.drain()
        self.assertEqual(self.order(),[self.a,self.e])
        self.assertEqual({r['id']:r['status'] for r in self.c.history()},
                         {self.e:'ok',self.d:'blocked',self.b:'blocked',self.a:'review'})

    def test_busy_then_recover(self):
        self.call(self.d,self.e)
        self.engine.side_effect=[('busy','aguarde')]+[('ok','ok')]*4
        self.drain()
        self.assertEqual(self.order(),[self.a,self.e])
        self.now+=300
        self.drain()
        self.assertEqual(self.order(),[self.a,self.e,self.a,self.b,self.d])

    def test_cancel(self):
        self.call(self.d)
        self.c.command('cancel',{'ids':[self.d]})
        self.drain()
        self.assertFalse(self.order())

    def test_restore_retention(self):
        f=self.c.get(self.b)
        p=Path(f['path'])
        records=[]
        for i in range(5):
            p.write_text('v'+str(i))
            f['snapshot']=backups.archive(p)
            records.append(f['snapshot']['name'])
            self.c.track(f)
            if not i:
                (backups.folder(p)/records[0]).write_text('editada')
        folder=backups.folder(p)
        self.assertTrue((folder/records[0]).exists())
        self.assertFalse((folder/records[1]).exists())
        self.assertEqual(len(backups.versions(p)),4)
        restored=Path(self.c.restore(self.b,records[3],self.path))
        self.assertEqual(restored.read_text(),'v3')
        self.assertEqual(p.read_text(),'v4')
        with self.assertRaises(ValueError):self.c.restore(self.b,records[0],self.path)
        with self.assertRaises(ValueError):self.c.restore(self.b,records[3],self.path)
        with self.assertRaises(ValueError):self.c.restore(self.b,'../qualquer.xlsx',self.path)

    def test_open_old_database(self):
        for f in self.c.s['files']:
            f.pop('requires')
            f.pop('keep')
        self.c.save()
        self.c.db.close()
        self.c=Catalog(self.path/'db')
        self.assertEqual(self.c.get(self.b)['requires'],[])
        self.assertEqual(self.c.get(self.b)['keep'],0)


if __name__=='__main__':unittest.main()
