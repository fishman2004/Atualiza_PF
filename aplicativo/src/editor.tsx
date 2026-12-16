import { useState } from 'react';
import { Check, Clock3, AlertCircle } from 'lucide-react';
import { days, schedule, type Agenda } from './agenda';
import type { Cmd, FileItem, Rule } from './types';

export function Editor({
  catalog,
  files,
  run,
  close,
  now,
}: {
  files: FileItem[];
  catalog: FileItem[];
  run: Cmd;
  close: () => void;
  now: number;
}) {
  const first = files[0];
  const [a, set] = useState(first.agenda);
  const [group, rename] = useState(first.group);
  const legacy = files.every((f) => f.name.toLowerCase().endsWith('.xls'));
  const [backup, copy] = useState(legacy || first.backup);
  const [keep, setKeep] = useState(files.length === 1 ? first.keep || 0 : 0);
  const [deps, setDeps] = useState<string[]>(first.requires || []);
  const [lookup, setLookup] = useState('');
  const [timeout, limit] = useState(first.timeout / 60);
  const [rule, change] = useState<Rule | null>(first.rule);
  const [enabled, activate] = useState(first.enabled);
  const [watch, observe] = useState(first.watch || '');
  const [reading, setReading] = useState(false);
  const [watchError, setWatchError] = useState('');
  const patch = (v: Partial<Agenda>) => set({ ...a, ...v });
  const { error, times } = schedule(a, now);
  const automatic = a.mode !== 'manual';
  const collision =
    files.length > 1 &&
    files.some(
      (f) =>
        f.group !== first.group ||
        JSON.stringify(f.agenda) !== JSON.stringify(first.agenda) ||
        !!f.rule ||
        f.backup !== first.backup,
    );
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault();
        if (
          await run('config', {
            ids: files.map((f) => f.id),
            group,
            agenda: a,
            enabled: enabled && automatic,
            timeout,
            rule,
            backup,
            ...(files.length === 1 ? { watch: watch || null } : {}),
            keep,
            requires: files.length === 1 ? deps : null,
          })
        )
          close();
      }}
    >
      <p>
        {files.length === 1 ? first.name : files.length + ' planilhas selecionadas'} ·{' '}
        {collision
          ? 'As configurações abaixo vão substituir as regras individuais.'
          : 'A agenda também executa as origens vinculadas.'}
      </p>
      <label className="field">
        Grupo
        <input required value={group} maxLength={60} onChange={(e) => rename(e.target.value)} />
      </label>
      <div className="segments">
        {(['manual', 'interval', 'fixed'] as const).map((m, i) => (
          <button key={m} type="button" aria-pressed={a.mode === m} onClick={() => patch({ mode: m })}>
            {['Manual', 'Intervalo', 'Horários fixos'][i]}
          </button>
        ))}
      </div>
      {automatic && (
        <>
          <fieldset>
            <legend>Dias da semana</legend>
            <div className="days">
              {days.map((d, i) => (
                <button
                  key={d}
                  type="button"
                  aria-pressed={a.days.includes(i + 1)}
                  onClick={() =>
                    patch({
                      days: a.days.includes(i + 1)
                        ? a.days.filter((n) => n !== i + 1)
                        : [...a.days, i + 1],
                    })
                  }
                >
                  {d}
                </button>
              ))}
            </div>
          </fieldset>
          {a.mode === 'interval' ? (
            <div className="hours">
              <label className="field">
                Intervalo (min)
                <input
                  required
                  type="number"
                  min={1}
                  max={1440}
                  value={a.minutes || ''}
                  onChange={(e) => patch({ minutes: +e.target.value })}
                />
              </label>
              <label className="field">
                Início
                <input
                  required
                  type="time"
                  value={a.start}
                  onChange={(e) => patch({ start: e.target.value })}
                />
              </label>
              <label className="field">
                Fim
                <input
                  required
                  type="time"
                  value={a.end}
                  onChange={(e) => patch({ end: e.target.value })}
                />
              </label>
            </div>
          ) : (
            <label className="field">
              Horários separados por vírgula
              <input
                required
                maxLength={160}
                value={a.times}
                onChange={(e) => patch({ times: e.target.value })}
              />
            </label>
          )}
          {error ? (
            <p className="error">{error}</p>
          ) : (
            <div className="preview">
              <Clock3 size={16} />
              Próximas execuções se ativa
              <br />
              {times.join('  •  ')}
            </div>
          )}
        </>
      )}
      {automatic && files.length === 1 && (
        <details open={!!watch} className="source-choice">
          <summary>Monitorar fonte {watch ? '· Configurado' : '· Opcional'}</summary>
          <p>
            A primeira rodada agendada atualiza a planilha. Nas próximas, o Excel só abre se a data de
            modificação ou o tamanho da fonte mudar.
          </p>
          {watch && <p className="preview">{watch}</p>}
          <div className="buttons">
            <button
              type="button"
              disabled={reading}
              onClick={async () => {
                setReading(true);
                setWatchError('');
                try {
                  const path = await window.pywebview!.api.pick_source(first.id);
                  if (path) observe(path);
                } catch {
                  setWatchError('Escolha um arquivo disponível e diferente da planilha de destino.');
                } finally {
                  setReading(false);
                }
              }}
            >
              {watch ? 'Trocar fonte' : 'Escolher fonte'}
            </button>
            {watch && (
              <button
                type="button"
                onClick={() => {
                  observe('');
                  setWatchError('');
                }}
              >
                Desativar monitoramento
              </button>
            )}
          </div>
          {watchError && <p role="alert">{watchError}</p>}
          <p>
            Use um arquivo externo, como CSV, TXT ou Excel. A escolha não altera as consultas.
            Atualizações manuais e chamadas por dependência continuam funcionando.
          </p>
        </details>
      )}
      {files.length > 1 && files.some((f) => f.watch) && (
        <p>As fontes monitoradas serão preservadas. Edite cada planilha para trocá-las.</p>
      )}
      {files.length === 1 && catalog.length > 1 ? (
        <details>
          <summary>Atualizar antes desta planilha ({deps.length})</summary>
          <p>
            As origens também serão salvas, mesmo no modo manual. Se uma falhar, esta planilha não será
            atualizada.
          </p>
          {catalog.length > 6 && (
            <input
              type="search"
              placeholder="Buscar origem"
              aria-label="Buscar origem"
              value={lookup}
              onChange={(e) => setLookup(e.target.value)}
            />
          )}
          <div className="origins">
            {catalog
              .filter((f) => f.id !== first.id && f.path.toLowerCase().includes(lookup.toLowerCase()))
              .map((f) => (
                <label key={f.id}>
                  <input
                    type="checkbox"
                    checked={deps.includes(f.id)}
                    onChange={(e) =>
                      setDeps(e.target.checked ? [...deps, f.id] : deps.filter((id) => id !== f.id))
                    }
                  />
                  <span>
                    <b>{f.name}</b>
                    <small>{f.path}</small>
                  </span>
                </label>
              ))}
          </div>
        </details>
      ) : (
        files.length > 1 && (
          <p>
            Os vínculos entre planilhas serão mantidos. Edite um arquivo de cada vez para alterá-los.
          </p>
        )
      )}
      <details open={!!rule}>
        <summary>Validação e limite de tempo</summary>
        <label className="field">
          Tempo máximo por arquivo (min)
          <input
            type="number"
            min="1"
            max="240"
            value={timeout || ''}
            required
            onChange={(e) => limit(+e.target.value)}
          />
        </label>
        <label className="field">
          Antes de salvar
          <select
            value={rule?.kind || 'none'}
            onChange={(e) =>
              change(
                e.target.value === 'none'
                  ? null
                  : {
                      sheet: rule?.sheet || '',
                      cell: rule?.cell || 'A1',
                      expected: rule?.expected || '',
                      kind: e.target.value as Rule['kind'],
                    },
              )
            }
          >
            <option value="none">Conferir apenas o processamento no Excel</option>
            <option value="today">Exigir a data de hoje</option>
            <option value="text">Exigir um texto exibido na célula</option>
          </select>
        </label>
        {rule && (
          <>
            <div className="hours">
              <label className="field">
                Nome da aba
                <input
                  required
                  value={rule.sheet}
                  maxLength={31}
                  onChange={(e) => change({ ...rule, sheet: e.target.value })}
                />
              </label>
              <label className="field">
                Célula
                <input
                  required
                  value={rule.cell}
                  onChange={(e) => change({ ...rule, cell: e.target.value })}
                />
              </label>
            </div>
            {rule.kind === 'text' && (
              <label className="field">
                Texto esperado
                <input
                  required
                  maxLength={200}
                  value={rule.expected}
                  onChange={(e) => change({ ...rule, expected: e.target.value })}
                />
              </label>
            )}
          </>
        )}
      </details>
      <label className="check">
        <input
          type="checkbox"
          checked={backup}
          disabled={legacy}
          onChange={(e) => copy(e.target.checked)}
        />
        Criar backup na subpasta “AtualizaPF - Backups” ao salvar
      </label>
      {files.some((f) => f.name.toLowerCase().endsWith('.xls')) && (
        <p>O backup é obrigatório para arquivos XLS.</p>
      )}
      {backup && (
        <div className="retention">
          <label className="field">
            Quantas cópias guardar?
            <select value={keep} onChange={(e) => setKeep(+e.target.value)}>
              {[0, 3, 5, 10, 20, 50].map((n) => (
                <option key={n} value={n}>
                  {n ? 'Últimas ' + n + ' cópias' : 'Todas as cópias'}
                </option>
              ))}
            </select>
          </label>
          {keep > 0 && (
            <p>
              Após salvar, o aplicativo apagará os backups mais antigos que criou e verificou neste
              cadastro. Arquivos alterados serão preservados.
            </p>
          )}
        </div>
      )}
      {automatic && (
        <label className="check">
          <input type="checkbox" checked={enabled} onChange={(e) => activate(e.target.checked)} />
          Ativar agenda e salvar automaticamente nos arquivos originais
        </label>
      )}
      {automatic && enabled && (
        <p className="warning">
          <AlertCircle />
          Use apenas planilhas e fontes confiáveis. Mantenha este aplicativo aberto e a sessão do Windows
          conectada.
        </p>
      )}
      <div className="buttons end">
        <button type="button" onClick={close}>
          Cancelar
        </button>
        <button className="primary" disabled={reading || !!error || !group.trim()}>
          <Check />
          {automatic && enabled ? 'Salvar e ativar' : 'Salvar configuração'}
        </button>
      </div>
    </form>
  );
}
