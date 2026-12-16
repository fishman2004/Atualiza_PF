import { useState } from 'react';
import type { Cmd, TransferItem } from './types';

export function Transfer({ run, close }: { run: Cmd; close: () => void }) {
  const [items, setItems] = useState<TransferItem[]>([]);
  const [token, setToken] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const count = items.filter((item) => !item.skip).length;
  async function select() {
    setBusy(true);
    setError('');
    setItems([]);
    setToken('');
    try {
      const preview = await window.pywebview!.api.preview_routines();
      if (preview?.error) setError(preview.error);
      if (preview?.token && preview.items) {
        setItems(preview.items);
        setToken(preview.token);
      }
    } catch {
      setError('Não foi possível conferir o arquivo. Tente novamente.');
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <p>
        Use um JSON de origem confiável. As novas agendas ficam desligadas até você testar as planilhas
        manualmente e ativá-las. Todos os backups serão mantidos.
      </p>
      <button onClick={select} disabled={busy}>
        {busy ? 'Conferindo…' : token ? 'Trocar arquivo' : 'Escolher arquivo JSON'}
      </button>
      {error && (
        <p className="warning" role="alert">
          {error}
        </p>
      )}
      {token && (
        <>
          <p className="preview" role="status">
            {count} para adicionar · {items.length - count} já{' '}
            {items.length - count === 1 ? 'cadastrada' : 'cadastradas'}
          </p>
          <ul className="origins imports" aria-label="Prévia das rotinas" tabIndex={0}>
            {items.map((item) => (
              <li key={item.path}>
                <strong>
                  {item.skip ? 'Manter atual' : 'Adicionar'} · {item.group}
                </strong>
                <span>{item.path}</span>
                {!item.skip && (
                  <small>
                    {item.linked ? 'Dependências: ' + item.linked + ' · ' : ''}
                    {item.backup ? 'Com backup' : 'Sem backup'}
                  </small>
                )}
                {!item.skip && item.watch && <small>Fonte · {item.watch}</small>}
              </li>
            ))}
          </ul>
        </>
      )}
      <div className="buttons transfer-end">
        <button disabled={busy} onClick={close}>
          Cancelar
        </button>
        {token && count > 0 && (
          <button
            disabled={busy}
            className="primary"
            onClick={async () => {
              setBusy(true);
              try {
                if (await run('importRoutines', { token })) close();
              } finally {
                setBusy(false);
              }
            }}
          >
            Importar {count} {count === 1 ? 'rotina' : 'rotinas'}
          </button>
        )}
      </div>
    </>
  );
}
