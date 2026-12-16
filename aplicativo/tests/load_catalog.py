"""Carga sintética do cadastro, sem acionar o Excel ou a rede."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from service import Catalog
from recovery import prepare,save_copy


def main():
    calls=[]
    def execute(file,progress):
        calls.append(file['id'])
        return 'ok','Simulação'
    with TemporaryDirectory(prefix='PFcatalog-') as tmp:
        base=Path(tmp)
        database=base/'rotinas.sqlite3'
        store=Catalog(database,execute=execute)
        try:
            ids=store.add([str(base/f'Arquivo {n:03}.xlsx') for n in range(100)])
            assert len(ids)==100
            for key in ids[1:]:
                store.get(key)['requires']=[ids[0]]
            store.command('run',{'ids':ids[1:]})
            for _ in ids:
                assert store.tick()
            assert not store.tick() and calls==ids
            assert len(store.history(-1))==100
            save_copy(store)
        finally:
            store.db.close()
        database.write_bytes(b'interrompido')
        assert prepare(database,lambda _:True)
        reopened=Catalog(database,execute=execute)
        try:
            assert not reopened.tick() and reopened.s['paused']
            assert len(reopened.s['files'])==100 and len(reopened.history(-1))==100
            assert all(f['needs_test'] and not f['enabled'] for f in reopened.s['files'])
            assert all(reopened.get(key)['requires']==[ids[0]] for key in ids[1:])
            assert calls==ids
        finally:
            reopened.db.close()
        print('100 cadastros, 99 vínculos e 100 resultados simulados recuperados sem repetição.')


if __name__=='__main__':
    main()
