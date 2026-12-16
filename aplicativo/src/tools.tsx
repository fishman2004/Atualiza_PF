import { useEffect, useState } from 'react';
import { FolderOpen } from 'lucide-react';
import type { FileItem, Cmd, Log } from './types';

export function ordered(all: FileItem[], targets: FileItem[]) {
  const catalog = new Map(all.map((f) => [f.id, f]));
  const seen = new Set<string>(),
    rows: FileItem[] = [];
  function visit(f: FileItem | undefined) {
    if (!f || seen.has(f.id)) return;
    seen.add(f.id);
    for (const id of f.requires || []) visit(catalog.get(id));
    rows.push(f);
  }
  targets.forEach(visit);
  return rows;
}

export function Copies({ file, run, close }: { file: FileItem; run: Cmd; close: () => void }) {
  const [items, set] = useState<{ name: string; date: string; bytes: number }[]>([]);
  const [notice, msg] = useState('Buscando versões…');
  const [selected, select] = useState('');
  const [pending, busy] = useState(false);
  useEffect(() => {
    let live = true;
    window.pywebview?.api
      .versions(file.id)
      .then((r) => {
        if (!live) return;
        set(r.items || []);
        msg(r.error || (r.items?.length ? '' : 'Nenhum backup encontrado na pasta desta planilha.'));
      })
      .catch(() => msg('Não foi possível ler as cópias.'));
    return () => {
      live = false;
    };
  }, [file.id]);
  return (
    <>
      <p>
        <strong>{file.name}</strong>
      </p>
      <p>
        Escolha uma versão e uma pasta. O nome da cópia começa com “Recuperado-”. O arquivo original será
        preservado.
      </p>
      {notice && <p role="status">{notice}</p>}
      <div className="origins">
        {items.map((item) => (
          <label key={item.name}>
            <input
              type="radio"
              name="backup"
              checked={selected === item.name}
              onChange={() => select(item.name)}
            />
            <span>
              {item.date}
              <small>
                {item.name} · {Math.ceil(item.bytes / 1024)} KB
              </small>
            </span>
          </label>
        ))}
      </div>
      <div className="buttons end">
        <button onClick={close}>Voltar</button>
        <button
          className="primary"
          disabled={pending || !selected}
          onClick={async () => {
            busy(true);
            const done = await run('recover', { id: file.id, name: selected });
            busy(false);
            if (done) close();
          }}
        >
          <FolderOpen />
          Escolher pasta
        </button>
      </div>
    </>
  );
}

export function Summary({ records }: { records: Log[] }) {
  if (!records.length) return null;
  const ran = records.filter((r) => r.attempt > 0);
  const ok = records.filter((r) => r.status === 'ok');
  const errors = new Map<string, number>();
  ran.filter((r) => r.status !== 'ok').forEach((r) => errors.set(r.path, (errors.get(r.path) || 0) + 1));
  const repeated = [...errors].filter(([, count]) => count >= 2).sort((a, b) => b[1] - a[1]);
  const mean = ran.length ? ran.reduce((s, r) => s + Math.max(0, r.end - r.start), 0) / ran.length : 0;
  const max = ran.reduce<Log | undefined>(
    (top, r) => (!top || r.end - r.start > top.end - top.start ? r : top),
    undefined,
  );
  return (
    <>
      <section className="summary card" aria-label="Indicadores dos registros filtrados">
        <div>
          <small>Concluídas</small>
          <b>
            {ok.length} de {ran.length} tentativas
          </b>
        </div>
        <div>
          <small>Bloqueadas</small>
          <b>{records.length - ran.length}</b>
        </div>
        <div>
          <small>Tempo médio</small>
          <b>{ran.length ? mean.toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + ' s' : '—'}</b>
        </div>
        <div>
          <small>Maior duração</small>
          <b title={max?.path}>
            {max ? max.name + ' · ' + Math.round(max.end - max.start) + ' s' : '—'}
          </b>
        </div>
      </section>
      {!!repeated.length && (
        <details className="recurring">
          <summary>
            Falhas recorrentes em {repeated.length} {repeated.length === 1 ? 'arquivo' : 'arquivos'}
          </summary>
          <p>
            Duas ou mais tentativas sem sucesso nos registros filtrados, mesmo que a planilha tenha se
            recuperado depois.
          </p>
          {repeated.map(([path, count]) => (
            <p key={path}>
              <strong>{count} falhas</strong> · {path}
            </p>
          ))}
        </details>
      )}
    </>
  );
}
