import { useState } from 'react';
import { Check, Clock3, AlertCircle } from 'lucide-react';
import { days, schedule, type Agenda } from './agenda';
import type { Cmd, FileItem, Rule } from './types';

export function Editor({
  files,
  run,
  close,
  now,
}: {
  files: FileItem[];
  run: Cmd;
  close: () => void;
  now: number;
}) {
  const first = files[0];
  const [a, set] = useState(first.agenda);
  const [group, rename] = useState(first.group);
  const [backup, copy] = useState(first.backup);
  const [timeout, limit] = useState(first.timeout / 60);
  const [rule, change] = useState<Rule | null>(first.rule);
  const [enabled, activate] = useState(first.enabled);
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
          })
        )
          close();
      }}
    >
      <p>
        {files.length === 1 ? first.name : files.length + ' planilhas selecionadas'} ·{' '}
        {collision
          ? 'As configurações abaixo vão substituir as regras individuais.'
          : 'O arquivo só é atualizado quando você pede ou ativa a agenda.'}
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
        <input type="checkbox" checked={backup} onChange={(e) => copy(e.target.checked)} />
        Criar backup na subpasta “AtualizaPF - Backups” antes de salvar
      </label>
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
        <button className="primary" disabled={!!error || !group.trim()}>
          <Check />
          {automatic && enabled ? 'Salvar e ativar' : 'Salvar configuração'}
        </button>
      </div>
    </form>
  );
}
