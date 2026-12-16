import json
import os
import time
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import Mock, patch

import routines
from app import Bridge
from monitor import source_stamp
from service import Catalog, DEFAULT


class Automation(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder=Path(self.tmp.name).resolve()
        self.source=self.folder/'Pedidos.csv'
        self.target=self.folder/'Vendas.xlsx'
        self.output=self.folder/'rotinas.json'
        self.write('venda')
        self.target.write_bytes(b'planilha')
        self.now=datetime(2026,12,14,10).timestamp()
        self.execute=Mock(return_value=('ok','Salvo'))
        self.db=self.catalog('local')
        self.key,=self.db.add([str(self.target)])
        self.f=self.db.get(self.key)
        self.config=dict(ids=[self.key],group='Comercial',timeout=1,backup=True,keep=3,
            enabled=True,agenda=DEFAULT|dict(mode='interval'),watch=str(self.source),requires=[])
        self.db.command('config',self.config)

    def catalog(self,name):
        store=Catalog(self.folder/name,clock=lambda:self.now,execute=self.execute)
        self.addCleanup(store.db.close)
        store.alert=Mock()
        return store

    def write(self,content):
        self.source.write_text(content)
        os.utime(self.source,(time.time()-10,)*2)

    def schedule(self):
        self.now+=1800
        self.assertFalse(self.db.tick())
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            with self.db.lock:
                if not self.db.monitor.pending:
                    return
            time.sleep(.01)
        self.fail('A conferência não terminou.')

    def test_check_change_and_manual(self):
        self.schedule()
        self.assertTrue(self.db.tick())
        self.assertEqual(self.f['observed'],source_stamp(self.source))
        self.assertEqual(self.db.history()[0]['source'],'Monitoramento')
        self.schedule()
        self.assertEqual(self.f['watchState'],'same')
        self.assertFalse(self.db.tick())
        self.assertEqual(self.execute.call_count,1)
        self.db.command('run',dict(ids=[self.key]))
        self.assertTrue(self.db.tick())
        self.assertNotIn('expectedSource',self.execute.call_args.args[0])
        self.write('outra venda')
        self.schedule()
        self.assertTrue(self.db.tick())
        self.assertEqual(self.execute.call_count,3)
        self.db.alert.assert_not_called()

    def test_missing_empty_and_recent(self):
        self.source.unlink()
        self.schedule()
        self.write('')
        self.schedule()
        self.assertEqual(self.f['watchState'],'missing')
        self.db.alert.assert_called_once()
        self.source.write_text('gravando')
        self.schedule()
        self.assertEqual(self.f['watchState'],'recent')
        self.assertTrue(self.f['enabled'])
        self.assertFalse(self.db.history())
        self.assertFalse(self.db.pending())

    def test_pause_discards_pending_check(self):
        waiting=Event()
        release=Event()
        def read(path):
            waiting.set()
            release.wait(3)
            return source_stamp(path)
        with patch('monitor.source_stamp',read):
            self.now+=1800
            self.db.tick()
            self.assertTrue(waiting.wait(3))
            self.db.command('pause',dict(value=True))
            self.db.command('pause',dict(value=False))
            release.set()
            for _ in range(4):
                self.assertTrue(self.db.monitor.capacity.acquire(timeout=3))
            self.assertFalse(self.db.pending())

    def test_success_opt_in_and_retry(self):
        self.db.command('notifySuccess',dict(value=True))
        self.execute.side_effect=[('busy','Em uso'),('ok','Salva')]
        self.schedule()
        self.db.tick()
        self.assertIsNone(self.f.get('observed'))
        self.db.alert.assert_not_called()
        self.now+=300
        self.db.tick()
        self.assertEqual(self.f['observed'],source_stamp(self.source))
        self.db.alert.assert_called_once()

    def test_interrupted(self):
        self.schedule()
        self.db.db.close()
        other=self.catalog('local')
        self.assertEqual(other.s['interrupted'],[self.key])
        self.assertFalse(other.get(self.key)['enabled'])
        self.assertFalse(other.tick())
        other.command('dismiss',{})
        self.assertFalse(other.s['interrupted'])
        self.assertFalse(other.get(self.key)['enabled'])
        with self.assertRaises(ValueError):
            other.command('toggle',dict(ids=[self.key],value=True))
        self.execute.assert_not_called()

    def test_legacy_queue_and_active_after_crash(self):
        another,=self.db.add([str(self.folder/'Outra.xlsx')])
        self.db.s['active']=dict(id=self.key,attempt=1,start=self.now,source='Manual',stage='Salvando')
        self.db.s['queue']=[dict(id=another,attempt=1,source='Manual')]
        for name in ('notifySuccess','interrupted'):
            del self.db.s[name]
        self.db.save()
        self.db.db.close()
        other=self.catalog('local')
        self.assertEqual(set(other.s['interrupted']),{another,self.key})
        self.assertFalse(other.pending())
        self.assertEqual(other.history()[0]['status'],'review')
        self.assertFalse(other.s['notifySuccess'])
        self.assertFalse(other.tick())
        self.execute.assert_not_called()

    def test_manual_during_slow_check(self):
        waiting=Event()
        release=Event()
        def read(path):
            waiting.set()
            release.wait(3)
            return source_stamp(path)
        with patch('monitor.source_stamp',read):
            self.now+=1800
            self.db.tick()
            self.assertTrue(waiting.wait(3))
            self.db.command('run',dict(ids=[self.key]))
            self.assertTrue(self.db.tick())
            release.set()
            for _ in range(4):
                self.assertTrue(self.db.monitor.capacity.acquire(timeout=3))
            self.assertFalse(self.db.tick())
            self.execute.assert_called_once()

    def test_picker_only(self):
        bridge=Bridge(self.db)
        bridge._window=Mock()
        alt=str(self.folder/'entrada.csv')
        config=self.config|dict(watch=alt)
        self.assertFalse(bridge.request('config',config)['ok'])
        bridge._window.create_file_dialog.return_value=(alt,)
        self.assertEqual(bridge.pick_source(self.key),alt)
        self.assertTrue(bridge.request('config',config)['ok'])
        with self.assertRaises(ValueError):
            self.db.command('config',dict(self.config,watch=str(self.target)))

    def test_roundtrip(self):
        dep,=self.db.add([str(self.folder/'A.xlsx')])
        rule=dict(kind='text',sheet='Vendas',cell='B1',expected='Pronto')
        self.db.command('config',self.config|dict(requires=[dep],rule=rule))
        self.f['message']='segredo'
        routines.export(self.db,self.output)
        with self.assertRaises(ValueError):
            routines.export(self.db,self.output)
        self.assertNotIn('segredo',self.output.read_text('utf8'))
        rows=routines.parse(self.output)
        other=self.catalog('segundo')
        old=other.add([self.db.get(dep)['path']])
        candidate=routines.prepare(other,rows)
        self.assertEqual(len(candidate['new']),1)
        self.assertEqual(routines.apply(other,candidate),1)
        entry=other.s['files'][-1]
        self.assertEqual(entry['requires'],old)
        self.assertEqual(entry['rule'],rule)
        self.assertEqual(entry['keep'],0)
        self.assertFalse(entry['enabled'])
        self.assertEqual(entry['watch'],str(self.source))
        with self.assertRaises(ValueError):
            other.command('toggle',dict(ids=[entry['id']],value=True))
        other.command('run',dict(ids=[entry['id']]))
        self.assertTrue(other.tick())
        self.assertTrue(other.tick())
        other.command('toggle',dict(ids=[entry['id']],value=True))
        self.assertTrue(entry['enabled'])
        with self.assertRaises(ValueError):
            routines.apply(other,routines.prepare(other,rows))

    def test_preview_confirmation(self):
        source=Bridge(self.db)
        source._window=Mock()
        source._window.create_file_dialog.return_value=str(self.output)
        self.assertTrue(source.request('exportRoutines',{})['ok'])
        other=self.catalog('destino')
        receiver=Bridge(other)
        receiver._window=source._window
        preview=receiver.preview_routines()
        self.assertFalse(other.s['files'])
        self.assertFalse(receiver.request('importRoutines',{'token':'outro'})['ok'])
        other.add([str(self.folder/'Novo.xlsx')])
        self.assertFalse(receiver.request('importRoutines',preview)['ok'])
        preview=receiver.preview_routines()
        self.assertTrue(receiver.request('importRoutines',preview)['ok'])
        self.assertFalse(receiver.request('importRoutines',preview)['ok'])
        self.assertEqual(len(other.s['files']),2)

    def test_invalid_import(self):
        routines.export(self.db,self.output)
        item=routines.parse(self.output)[0]
        for changes in (dict(path='A.xlsx'),dict(path=str(self.folder/'A.exe')),
                        dict(enabled=True),dict(watch=str(self.target)),dict(timeout=True),
                        dict(requires=[item['id']]),dict(requires=['ausente'])):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                self.output.write_text(json.dumps(dict(format=routines.FORMAT,files=[item|changes])))
                routines.parse(self.output)
