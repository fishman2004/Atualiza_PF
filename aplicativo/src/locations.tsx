import { useEffect, useState } from 'react';
import { FolderOpen, ArrowRight, AlertCircle, CheckCircle2, Clock3 } from 'lucide-react';
import type { FileItem, Cmd, CheckResult } from './types';

const labels = {
  missing: 'Caminho não encontrado',
  access: 'Sem acesso à pasta ou ao arquivo',
  invalid: 'Arquivo vazio ou inválido',
  readonly: 'Somente leitura',
  changed: 'Data ou tamanho mudou desde a gravação',
  new: 'Disponível · Sem referência anterior',
  same: 'Mesma data e tamanho da última gravação',
};
const priority = (row: CheckResult) => Object.keys(labels).indexOf(row.status);

export function CheckFiles({
  files,
  details,
  close,
}: {
  files: FileItem[];
  details: (file: FileItem) => void;
  close: () => void;
}) {
  const [rows, setRows] = useState<CheckResult[]>([]);
  const [error, warn] = useState(false);
  useEffect(() => {
    let live = true;
    window
      .pywebview!.api.inspect_files(files.map((f) => f.id))
      .then((result) => {
        if (live) setRows([...result].sort((a, b) => priority(a) - priority(b)));
      })
      .catch(() => {
        if (live) warn(true);
      });
    return () => {
      live = false;
    };
  }, [files]);
  const items = new Map(files.map((f) => [f.id, f]));
  return (
    <>
      <p>
        A conferência usa os caminhos da lista filtrada. Ela compara data e tamanho sem abrir o Excel.
        Não verifica as consultas nem altera a agenda.
      </p>
      {error ? (
        <p role="alert">Não foi possível conferir a lista. Feche e tente de novo.</p>
      ) : !rows.length ? (
        <p role="status">Consultando os arquivos… Pastas de rede podem demorar.</p>
      ) : (
        <>
          <p role="status">
            <strong>{rows.length} na lista</strong> · {rows.filter((r) => priority(r) < 4).length} com
            problema de acesso · {rows.filter((r) => r.status === 'changed').length} com alteração
          </p>
          <div className="checks">
            {rows.map((row) => {
              const Icon =
                priority(row) < 4 ? AlertCircle : row.status === 'changed' ? Clock3 : CheckCircle2;
              return (
                <button key={row.id} onClick={() => details(items.get(row.id)!)}>
                  <Icon />
                  <span>
                    <strong>{items.get(row.id)?.name}</strong>
                    <small>{row.path}</small>
                    <span className={priority(row) < 4 ? 'attention' : ''}>{labels[row.status]}</span>
                  </span>
                  <ArrowRight />
                </button>
              );
            })}
          </div>
          <p>Escolha uma planilha para ver os detalhes ou localizar o arquivo em outra pasta.</p>
        </>
      )}
      <div className="buttons end">
        <button onClick={close}>Concluir</button>
      </div>
    </>
  );
}

export function Relocate({ file, run, close }: { file: FileItem; run: Cmd; close: () => void }) {
  const [candidate, select] = useState<{ token: string; path: string } | null>(null);
  const [busy, wait] = useState(false);
  const [error, warn] = useState(false);
  async function pick() {
    wait(true);
    warn(false);
    select(null);
    try {
      select(await window.pywebview!.api.locate(file.id));
    } catch {
      warn(true);
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <p>
        Se a planilha mudou de nome ou pasta, escolha o mesmo arquivo no novo local. O grupo, os
        horários, as regras e os vínculos serão mantidos.
      </p>
      <p>
        <strong>Caminho atual</strong>
        <br />
        {file.path}
      </p>
      {candidate && (
        <p className="preview">
          <strong>Novo caminho</strong>
          <br />
          {candidate.path}
        </p>
      )}
      <button onClick={pick} disabled={busy}>
        <FolderOpen />
        {candidate ? 'Escolher outro arquivo' : 'Escolher arquivo'}
      </button>
      {error && (
        <p role="alert">Não foi possível acessar o arquivo. Confira o caminho e as permissões.</p>
      )}
      <p className="warning">
        <AlertCircle />A troca desativa a agenda desta planilha e das que dependem dela. Faça uma
        atualização manual antes de reativá-las.
      </p>
      <p>
        Os backups anteriores ficam na pasta antiga. O histórico mantém os caminhos da época. Nenhum
        arquivo será movido ou alterado.
      </p>
      <div className="buttons end">
        <button disabled={busy} onClick={close}>
          Cancelar
        </button>
        <button
          className="primary"
          disabled={busy || !candidate}
          onClick={async () => {
            if (!candidate) return;
            wait(true);
            if (await run('relocate', { token: candidate.token })) close();
            wait(false);
          }}
        >
          Confirmar caminho
        </button>
      </div>
    </>
  );
}
