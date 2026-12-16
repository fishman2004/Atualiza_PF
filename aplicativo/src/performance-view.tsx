import { useEffect, useState } from 'react';
import {
  ArrowRight,
  ChartColumn,
  ChevronDown,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  Timer,
  Ban,
} from 'lucide-react';
import type { FileItem, Snapshot } from './types';
import {
  attempts,
  mean,
  missed,
  rate,
  summarize,
  type Stats,
  type Report,
  type EventInfo,
} from './performance';
import { format } from './agenda';

const numbers = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 1 });
const duration = (n: number) =>
  n >= 60
    ? Math.floor(n / 60) + ' min ' + Math.floor(n % 60) + ' s'
    : n > 0 && n < 0.1
      ? '< 0,1 s'
      : numbers.format(n) + ' s';
const labels = { ok: 'Concluída', busy: 'Indisponível', review: 'Revisar', blocked: 'Bloqueada' };
function advice(issue: EventInfo) {
  if (issue.status === 'blocked')
    return 'Confira as origens vinculadas e resolva a falha antes de executar o relatório.';
  if (issue.status === 'busy')
    return 'Confira a conexão e se o arquivo está aberto. Veja na Fila se já existe uma nova tentativa.';
  if (issue.stage === 'Salvando')
    return 'Confira o original e o último backup antes de tentar outra gravação.';
  if (issue.stage.includes('cópia'))
    return 'Confira o espaço e a permissão de gravação na pasta de backups.';
  if (issue.stage.startsWith('Consultas'))
    return 'Abra a consulta no Excel e confira o acesso à fonte e os dados recebidos.';
  if (issue.stage === 'Validando')
    return 'Confira a aba, a célula e o valor esperado nas regras de validação.';
  if (issue.stage === 'Verificando arquivo')
    return 'Use Conferir arquivos em Planilhas para verificar a pasta e o acesso.';
  return 'Confira a etapa no Excel e faça um teste manual antes de reativar a agenda.';
}

function SheetResult({
  stats: s,
  current,
  details,
}: {
  stats: Stats;
  current?: FileItem;
  details: (file: FileItem) => void;
}) {
  const issue = s.issue;
  const last = s.last;
  const name = last.name;
  const recovered = issue && last.status === 'ok';
  return (
    <details className="perf-sheet">
      <summary>
        <span className="perf-id">
          <b>{name}</b>
          <small title={last.path}>{last.path}</small>
        </span>
        <span className="perf-cnt">
          {s.ok} {s.ok === 1 ? 'sucesso' : 'sucessos'}
          <small>
            {missed(s)} {missed(s) === 1 ? 'ocorrência' : 'ocorrências'}
          </small>
        </span>
        <span className="perf-cnt">
          {attempts(s) ? duration(mean(s)) : '—'}
          <small>média</small>
        </span>
        <span className={'badge ' + last.status} title="Último resultado no período">
          {recovered ? 'Recuperada' : labels[last.status]}
        </span>
        <ChevronDown aria-hidden />
      </summary>
      <div className="perf-details">
        <strong>Último resultado no filtro · {format(last.end)}</strong>
        <p>{last.path}</p>
        <p>
          {s.busy} indisponíveis · {s.review} para revisar · {s.blocked} bloqueadas · {s.retries}{' '}
          repetições
        </p>
        {issue ? (
          <div className={recovered ? 'perf-advice resolved' : 'perf-advice'}>
            <b>
              {recovered ? 'Ocorrência anterior' : 'Última ocorrência'} · {issue.stage} ·{' '}
              {format(issue.end)}
            </b>
            {issue.path !== last.path && <p>{issue.path}</p>}
            <p>{issue.message}</p>
            <p>
              {recovered
                ? 'Uma tentativa posterior foi concluída no período selecionado.'
                : advice(issue)}
            </p>
          </div>
        ) : (
          <p>{last.message}</p>
        )}
        {current ? (
          <button onClick={() => details(current)}>
            Ver cadastro atual <ArrowRight />
          </button>
        ) : (
          <p>Este cadastro foi removido. O histórico continua disponível.</p>
        )}
      </div>
    </details>
  );
}

export function Performance({ data, details }: { data: Snapshot; details: (file: FileItem) => void }) {
  const [days, period] = useState(7);
  const [file, choose] = useState('');
  const [day, select] = useState<number | null>(null);
  const [view, show] = useState('all');
  const [report, set] = useState<Report>();
  const [error, fail] = useState(false);
  const [refresh, reload] = useState(0);
  const today = new Date(data.now * 1000).toDateString();
  useEffect(() => {
    select(null);
    choose('');
    show('all');
    set(undefined);
  }, [days, today]);
  useEffect(() => {
    let live = true;
    fail(false);
    window
      .pywebview!.api.performance(days)
      .then((r) => {
        if (live) set(r);
      })
      .catch(() => {
        if (live) fail(true);
      });
    return () => {
      live = false;
    };
  }, [days, data.revision, today, refresh]);
  if (error)
    return (
      <section className="card empty">
        <p role="alert">
          Não foi possível consultar o histórico local. A fila continua funcionando de forma
          independente.
        </p>
        <button onClick={() => reload((n) => n + 1)}>
          <RefreshCw />
          Tentar de novo
        </button>
      </section>
    );
  if (!report || days !== report.dates.length) return <p role="status">Consultando histórico…</p>;
  const { daily, total, list, options } = summarize(report, file, day);
  const peak = Math.max(1, ...daily.map((t) => attempts(t) + t.blocked));
  const percent = rate(total);
  const visible =
    view === 'slow'
      ? [...list].filter((s) => attempts(s)).sort((a, b) => mean(b) - mean(a))
      : view === 'issues'
        ? list.filter((s) => missed(s) > 0)
        : list;
  const selected = day === null ? null : report.dates[day];
  const changeDay = (i: number | null) => {
    select(day === i ? null : i);
    show('all');
  };
  const range = report.dates[0] + ' a ' + report.dates.at(-1);
  return (
    <div className="perf">
      <div className="perf-toolbar">
        <div>
          <h2>Resultado das rotinas</h2>
          <small>{range} · Horário local</small>
        </div>
        <select
          value={file}
          aria-label="Planilha do relatório"
          onChange={(e) => {
            choose(e.target.value);
            select(null);
            show('all');
          }}
        >
          <option value="">Todas as planilhas</option>
          {options.map(([id, f]) => (
            <option key={id} value={id}>
              {f.name} · {f.path}
            </option>
          ))}
        </select>
        <select value={days} aria-label="Período do relatório" onChange={(e) => period(+e.target.value)}>
          {[7, 14, 30].map((n) => (
            <option key={n} value={n}>
              Últimos {n} dias
            </option>
          ))}
        </select>
      </div>
      {!report.rows.length ? (
        <section className="card empty">
          <ChartColumn />
          <h2>Sem resultados neste período</h2>
          <p>Escolha um período maior ou volte após a primeira atualização.</p>
        </section>
      ) : (
        <>
          {selected && (
            <div className="perf-selection">
              <strong>Resultados de {selected}</strong>
              <button onClick={() => changeDay(null)}>Ver período completo</button>
            </div>
          )}
          <section className="perf-values" aria-label="Indicadores de desempenho" aria-live="polite">
            <div className="card">
              <span>
                <CheckCircle2 />
                Sucesso
              </span>
              <strong>{percent === null ? '—' : numbers.format(percent) + '%'}</strong>
              <small>
                {total.ok} de {attempts(total)} tentativas
              </small>
            </div>
            <div className="card">
              <span>
                <Timer />
                Tempo médio
              </span>
              <strong>{attempts(total) ? duration(mean(total)) : '—'}</strong>
              <small>Por tentativa</small>
            </div>
            <div className="card">
              <span>
                <AlertCircle />
                Sem sucesso
              </span>
              <strong>{total.review + total.busy}</strong>
              <small>{total.busy} por indisponibilidade</small>
            </div>
            <div className="card">
              <span>
                <Ban />
                Bloqueios
              </span>
              <strong>{total.blocked}</strong>
              <small>Sem execução</small>
            </div>
          </section>
          <section className="card perf-graph" aria-label="Resultados por dia">
            <div className="perf-line">
              <h2>Atividade diária</h2>
              <div className="perf-legend">
                <span>Concluídas</span>
                <span>Sem sucesso</span>
                <span>Bloqueadas</span>
              </div>
            </div>
            <div className="perf-bars" data-days={days}>
              {daily.map((t, i) => {
                const n = attempts(t) + t.blocked;
                const label =
                  report.dates[i] +
                  ' · ' +
                  t.ok +
                  ' concluídas, ' +
                  (t.busy + t.review) +
                  ' sem sucesso, ' +
                  t.blocked +
                  ' bloqueadas';
                return (
                  <button
                    key={i}
                    aria-label={label}
                    title={label}
                    aria-pressed={i === day}
                    onClick={() => changeDay(i)}
                  >
                    <span className="perf-stack" aria-hidden>
                      <span className="perf-volume" style={{ height: (n / peak) * 80 + '%' }}>
                        <b>{days === 30 && n >= 1000 ? '1k+' : n || '·'}</b>
                        {[t.ok, t.busy + t.review, t.blocked].map((v, k) => (
                          <i key={k} style={{ flexGrow: v }} />
                        ))}
                      </span>
                    </span>
                    <small>{days === 30 ? report.dates[i].slice(0, 2) : report.dates[i]}</small>
                  </button>
                );
              })}
            </div>
            <small>
              Selecione um dia para filtrar os indicadores e a lista. Cada repetição conta como uma
              tentativa.
            </small>
          </section>
          <section className="card perf-files">
            <div className="perf-line">
              <h2>
                Diagnóstico por planilha <span className="num">{visible.length}</span>
              </h2>
              <select
                value={view}
                aria-label="Exibir diagnósticos"
                onChange={(e) => show(e.target.value)}
              >
                <option value="all">Todas as rotinas</option>
                <option value="issues">Com ocorrências</option>
                <option value="slow">Maior tempo médio</option>
              </select>
            </div>
            {visible.length ? (
              visible.map((s) => (
                <SheetResult
                  key={s.id}
                  stats={s}
                  details={details}
                  current={data.files.find((f) => f.id === s.id)}
                />
              ))
            ) : (
              <p className="perf-zero">Nenhuma planilha neste filtro.</p>
            )}
          </section>
        </>
      )}
    </div>
  );
}
