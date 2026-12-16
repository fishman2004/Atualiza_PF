"""Casos sintéticos. Não acessam arquivos nem configurações do usuário."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from service import Catalog, DEFAULT
from excel import status_file, replace_xls, Review


class Locations(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.home=Path(self.tmp.name).resolve()
        self.engine=Mock(return_value=('ok','ok'))
        self.now=1735000000
        self.db=self.home/'catalog'
        self.c=Catalog(self.db,lambda:self.now,self.engine)
        self.files=[self.home/(k+'.xlsx') for k in 'abcd']
        for p in self.files:p.write_text(p.name)
        self.a,self.b,self.d=self.c.add(list(map(str,self.files[:3])))
        self.dest=self.files[-1]
        self.config=dict(agenda=DEFAULT|dict(mode='fixed',days=list(range(1,8))),enabled=True,
                         group='Grupo',backup=True,timeout=5,keep=3)
        self.setup(self.a,[])
        self.setup(self.b,[self.a])
        self.setup(self.d,[self.b])

    def tearDown(self):
        self.c.db.close()
        self.tmp.cleanup()

    def setup(self,key,parents):
        self.c.command('config',dict(self.config,ids=[key],requires=parents))

    def move(self,path=None):
        path=path or self.dest
        return self.c.relocate(self.a,str(self.files[0]),str(path),status_file(path))

    def run_one(self,key):
        self.c.command('run',dict(ids=[key]))
        self.assertTrue(self.c.tick())

    def test_read_only_check(self):
        a,b,d,_=self.files
        self.c.get(self.a)['stamp']=list(status_file(a)[:2])
        self.c.get(self.b)['stamp']=list(status_file(b)[:2])
        b.write_text('editado depois da última atualização')
        d.unlink()
        before=self.c.state()
        self.assertEqual([r['status'] for r in self.c.inspect_files([self.a,self.b,self.d])],
                         ['same','changed','missing'])
        self.assertEqual(before,self.c.state())
        self.engine.assert_not_called()

    def test_relink_requires_test_and_keeps_history(self):
        self.run_one(self.a)
        self.files[0].rename(self.home/'movido.xlsx')
        self.assertEqual(self.move(),2)
        for f in self.c.s['files']:
            self.assertFalse(f['enabled'])
            self.assertEqual(f['group'],'Grupo')
            self.assertEqual(f['keep'],3)
            self.assertFalse(f['due'])
        self.assertEqual(self.c.get(self.a)['success'],0)
        self.assertEqual(self.c.history()[0]['path'],str(self.files[0]))
        self.assertEqual(self.c.get(self.d)['requires'],[self.b])
        with self.assertRaises(ValueError):self.setup(self.d,[self.b])
        with self.assertRaises(ValueError):self.c.command('toggle',dict(ids=[self.a],value=True))
        self.run_one(self.a)
        self.assertEqual(self.engine.call_args.args[0]['path'],str(self.dest))
        self.assertEqual(self.dest.read_text(),self.dest.name)
        self.setup(self.d,[self.b])
        self.assertTrue(self.c.get(self.d)['enabled'])

    def test_reject_duplicate_wrong_type_changed_or_active(self):
        with self.assertRaises(ValueError):self.move(self.files[1])
        wrong=self.home/'outro.xlsm'
        wrong.write_text('outro')
        with self.assertRaises(ValueError):self.move(wrong)
        stamp=status_file(self.dest)
        self.dest.write_text('arquivo alterado')
        with self.assertRaises(ValueError):
            self.c.relocate(self.a,str(self.files[0]),str(self.dest),stamp)
        self.c.command('run',dict(ids=[self.d]))
        self.c.tick()
        with self.assertRaises(ValueError):self.move()
        self.assertEqual(self.c.get(self.a)['name'],'a.xlsx')

    def test_cancel_stops_orphan_retry(self):
        self.engine.return_value=('busy','ocupada')
        self.run_one(self.d)
        self.assertTrue(self.c.get(self.a)['retry'])
        self.c.command('cancel',dict(ids=[self.d]))
        self.assertFalse(self.c.get(self.a)['retry'])
        self.now+=300
        self.assertFalse(self.c.tick())

    def test_requested_retry_survives_cancelling_dependent(self):
        self.engine.return_value=('busy','ocupada')
        self.c.command('run',dict(ids=[self.a,self.b]))
        self.c.tick()
        self.c.command('cancel',dict(ids=[self.b]))
        self.assertTrue(self.c.get(self.a)['retry'])

    def test_restart_discards_manual_retries(self):
        self.engine.return_value=('busy','ocupada')
        self.run_one(self.a)
        self.c.db.close()
        self.now+=301
        self.c=Catalog(self.db,lambda:self.now,self.engine)
        self.assertFalse(self.c.tick())

    def test_oldest_first(self):
        self.setup(self.b,[])
        self.c.get(self.a)['due']=self.now-20
        self.c.get(self.b)['due']=self.now-40
        self.c.tick()
        self.assertEqual(self.engine.call_args.args[0]['id'],self.b)

    def test_picker_confirmation(self):
        from app import Bridge
        bridge=Bridge(self.c)
        bridge._window=Mock()
        bridge._window.create_file_dialog.return_value=[str(self.dest)]
        picked=bridge.locate(self.a)
        self.assertFalse(bridge.request('relocate',dict(token='outro'))['ok'])
        self.assertEqual(self.c.get(self.a)['name'],'a.xlsx')
        self.assertTrue(bridge.request('relocate',picked)['ok'])
        self.assertFalse(bridge.request('relocate',picked)['ok'])
        self.assertEqual(self.c.get(self.a)['name'],'d.xlsx')

    def test_xls_distinct_content_and_original_backup(self):
        import backups
        old,new=self.home/'Planilha.xls',self.home/'~PF-teste.xls'
        old.write_bytes(b'antes')
        new.write_bytes(b'depois')
        snap=replace_xls(old,new,status_file(old))
        self.assertEqual(old.read_bytes(),b'depois')
        self.assertEqual((backups.folder(old)/snap['name']).read_bytes(),b'antes')
        self.assertFalse(new.exists())

    def test_xls_external_edit_preserved(self):
        old,new=self.home/'Planilha.xls',self.home/'~PF-teste.xls'
        old.write_bytes(b'antes')
        stamp=status_file(old)
        old.write_bytes(b'alterado por outra pessoa')
        new.write_bytes(b'depois')
        with self.assertRaises(Review):replace_xls(old,new,stamp)
        self.assertEqual(old.read_bytes(),b'alterado por outra pessoa')
        self.assertEqual(new.read_bytes(),b'depois')

if __name__=='__main__':unittest.main()
