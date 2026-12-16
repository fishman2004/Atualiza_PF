"""Falhas de cópia e retenção em diretórios de teste."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import backups


class Integrity(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.book=self.home/'Relatório de vendas.xlsx'
        self.book.write_bytes(b'original completo')
        self.folder=backups.folder(self.book)

    @staticmethod
    def interrupted(source,dest):
        dest.write(source.read(4))
        raise OSError('Conexão interrompida')

    def test_interrupted_archive_is_not_listed(self):
        with patch.object(backups.shutil,'copyfileobj',self.interrupted):
            with self.assertRaises(OSError):
                backups.archive(self.book)
        self.assertEqual(backups.versions(self.book),[])
        self.assertEqual(list(self.folder.iterdir()),[])
        self.assertEqual(self.book.read_bytes(),b'original completo')

    def test_interrupted_recovery_can_be_retried(self):
        saved=backups.archive(self.book)
        name=saved['name']
        with patch.object(backups.shutil,'copyfileobj',self.interrupted):
            with self.assertRaises(OSError):
                backups.recover(self.book,name,self.home,saved['sha'])
        self.assertFalse((self.home/('Recuperado-'+name)).exists())
        path=backups.recover(self.book,name,self.home,saved['sha'])
        self.assertEqual(Path(path).read_bytes(),self.book.read_bytes())

    def test_invalid_newer_copy_does_not_evict_valid_one(self):
        records=[]
        for i in range(5):
            self.book.write_text(str(i))
            item=backups.archive(self.book)
            records.insert(0,(item['name'],item['sha']))
        (self.folder/records[1][0]).write_text('modificada')
        forgotten,count=backups.prune(self.book,records,3)
        self.assertEqual(count,1)
        self.assertEqual(forgotten,[records[-1][0]])
        for name,sha in records[:-1]:
            self.assertTrue((self.folder/name).is_file())
        self.assertEqual((self.folder/records[1][0]).read_text(),'modificada')

    def test_invalid_copy_detected_before_publish(self):
        with patch.object(backups.shutil,'copyfileobj',lambda src,dst:dst.write(b'x')):
            with self.assertRaises(ValueError):
                backups.archive(self.book)
        self.assertEqual(backups.versions(self.book),[])

    def test_existing_target_created_during_recovery_is_preserved(self):
        saved=backups.archive(self.book)
        target=self.home/('Recuperado-'+saved['name'])
        def race(src,dst):
            dst.write(src.read())
            target.write_bytes(b'arquivo criado por outra pessoa')
        with patch.object(backups.shutil,'copyfileobj',race):
            with self.assertRaises(ValueError):
                backups.recover(self.book,saved['name'],self.home,saved['sha'])
        self.assertEqual(target.read_bytes(),b'arquivo criado por outra pessoa')
        self.assertEqual(list(self.home.glob('*.partial')),[])

if __name__=='__main__':unittest.main()
