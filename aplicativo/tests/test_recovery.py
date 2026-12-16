import json
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock,patch

from app import Bridge
from service import Catalog,DEFAULT
import recovery


class Recovery(unittest.TestCase):
    def setUp(self):
        home=TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.path=Path(home.name).resolve()/'rotinas.sqlite3'
        self.copy=recovery.backup_path(self.path)
        self.run_excel=Mock(return_value=('ok','Salvo'))
        self.store=self.open()
        self.key,=self.store.add([str(self.path.with_name('Exemplo.xlsx'))])
        self.ids={'ids':[self.key]}
        self.store.command('config',dict(self.ids,group='Controle',enabled=True,timeout=5,backup=True,
                                        agenda=DEFAULT|dict(mode='interval')))
        self.api=Bridge(self.store)

    def open(self):
        store=Catalog(self.path,execute=self.run_excel)
        self.addCleanup(store.db.close)
        return store

    def test_corrupt_recover_and_keep_original(self):
        self.store.command('run',self.ids)
        self.assertTrue(self.store.tick())
        self.store.command('theme',{'value':'Escuro'})
        self.assertTrue(self.api.request('copyProfile',{})['ok'])
        self.assertGreater(self.api.status()['profileCopy'],0)
        self.store.db.close()
        self.path.write_bytes(b'arquivo danificado')
        prompt=Mock(return_value=False)
        self.assertFalse(recovery.prepare(self.path,prompt))
        self.assertEqual(self.path.read_bytes(),b'arquivo danificado')
        prompt.return_value=True
        self.assertTrue(recovery.prepare(self.path,prompt))
        damaged,=list(self.path.parent.glob('rotinas-anterior-*'))
        self.assertEqual(damaged.read_bytes(),b'arquivo danificado')
        restored=self.open()
        self.assertTrue(restored.s['paused'])
        self.assertEqual(restored.s['theme'],'Escuro')
        self.assertEqual(restored.history()[0]['status'],'ok')
        self.assertFalse(restored.get(self.key)['enabled'])
        self.assertTrue(restored.get(self.key)['needs_test'])
        self.assertFalse(restored.tick())
        self.run_excel.assert_called_once()
        with self.assertRaises(ValueError):
            restored.command('toggle',dict(self.ids,value=True))
        restored.command('run',self.ids)
        self.assertTrue(restored.tick())
        restored.command('toggle',dict(self.ids,value=True))

    def test_absent_and_no_automatic_replay(self):
        self.store.command('run',self.ids)
        self.assertFalse(self.api.request('copyProfile',{})['ok'])
        recovery.save_copy(self.store)
        self.store.db.close()
        self.path.unlink()
        self.assertTrue(recovery.prepare(self.path,lambda _:True))
        restored=self.open()
        self.assertFalse(restored.pending())
        self.assertFalse(restored.tick())
        self.run_excel.assert_not_called()

    def test_invalid_snapshot_refused(self):
        self.store.db.close()
        self.path.write_bytes(b'original')
        self.copy.write_bytes(b'incompleta')
        prompt=Mock(return_value=True)
        with self.assertRaises(recovery.Damaged):
            recovery.prepare(self.path,prompt)
        prompt.assert_not_called()
        self.assertEqual(self.path.read_bytes(),b'original')

    def test_invalid_json_and_snapshot_write_failure(self):
        recovery.save_copy(self.store)
        first=self.copy.read_bytes()
        with patch('recovery.os.replace',side_effect=PermissionError):
            self.assertFalse(self.api.request('copyProfile',{})['ok'])
        self.assertEqual(self.copy.read_bytes(),first)
        self.assertFalse(list(self.path.parent.glob('PF-cadastro-*')))
        self.store.db.execute("UPDATE state SET data='{'")
        self.store.db.commit()
        with self.assertRaises(recovery.Damaged):
            recovery.save_copy(self.store)
        self.assertEqual(self.copy.read_bytes(),first)
        self.store.db.close()
        self.assertTrue(recovery.prepare(self.path,lambda _:True))
        self.assertTrue(recovery.read(self.path)['paused'])

    def test_old_profile(self):
        row=self.store.s
        for field in ('notifySuccess','interrupted'):
            row.pop(field)
        item=row['files'][0]
        for field in ('requires','keep','watch'):
            item.pop(field,None)
        self.store.db.execute('UPDATE state SET data=?',(json.dumps(row),))
        self.store.db.execute('DROP TABLE backups')
        self.store.db.commit()
        self.store.db.close()
        prompt=Mock()
        self.assertTrue(recovery.prepare(self.path,prompt))
        prompt.assert_not_called()
        migrated=self.open()
        self.assertTrue(migrated.get(self.key)['enabled'])
        self.assertEqual(migrated.get(self.key)['group'],'Controle')

    def test_queue_not_executed_if_write_fails(self):
        self.store.db.execute('PRAGMA query_only=ON')
        self.assertFalse(self.api.request('run',self.ids)['ok'])
        self.assertFalse(self.store.pending())
        self.assertTrue(self.store.error)
        self.store.db.execute('PRAGMA query_only=OFF')
        self.assertFalse(self.store.tick())
        self.run_excel.assert_not_called()
        self.assertTrue(self.store.shutdown())

    def test_interrupted_commit_after_excel(self):
        def block_write(*args):
            self.store.db.execute('PRAGMA query_only=ON')
            return 'ok','Salva'
        self.store.execute=block_write
        self.store.command('run',self.ids)
        with self.assertRaises(sqlite3.Error):
            self.store.tick()
        self.assertTrue(self.store.error)
        self.assertTrue(self.store.shutdown())
        self.store.db.close()
        other=self.open()
        self.assertFalse(other.tick())
        self.assertEqual(other.s['interrupted'],[self.key])

    def test_foreign_file_not_overwritten(self):
        path=self.path.with_name('Dados.csv')
        path.write_bytes(b'fonte monitorada')
        with self.assertRaises(FileExistsError):
            self.store.export(path)
        self.assertEqual(path.read_bytes(),b'fonte monitorada')

    def test_restore_rollback(self):
        recovery.save_copy(self.store)
        self.store.db.close()
        self.path.write_bytes(b'antes')
        rename=Path.rename
        def interrupt(path,new):
            if path.name.startswith('PF-cadastro-'):
                raise PermissionError
            return rename(path,new)
        with patch.object(Path,'rename',interrupt),self.assertRaises(PermissionError):
            recovery.prepare(self.path,lambda _:True)
        self.assertEqual(self.path.read_bytes(),b'antes')

    def test_normal_exit(self):
        self.api._window=Mock()
        self.assertTrue(self.api.request('exit',{})['ok'])
        self.assertEqual(recovery.read(self.copy)['files'][0]['id'],self.key)
        self.api._window.destroy.assert_called_once()
