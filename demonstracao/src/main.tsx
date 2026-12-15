import { useState, useRef, useEffect, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import {
  Table2,
  CalendarClock,
  ListVideo,
  History,
  RotateCcw,
  Monitor,
  Sun,
  Moon,
  Contrast,
  Layers,
  ChevronsLeft,
  ChevronsRight,
  ChevronDown,
  ArrowRight,
  ArrowLeft,
  Clock3,
  Check,
  CheckCircle2,
  AlertCircle,
  Play,
  Pause,
  SkipForward,
  Plus,
  Search,
  Timer,
  Info,
  X,
  Trash2,
  Settings2,
  BookOpen,
  LoaderCircle,
  SlidersHorizontal,
} from 'lucide-react';
import {
  initial,
  kit,
  compatible,
  preview,
  defaultAgenda,
  days,
  update,
  snapshot,
  duration,
  type Agenda,
  type Action,
} from './engine';
import { Logo, Artwork, Sheet } from './art';

const themes = ['Sistema', 'Claro', 'Escuro', 'Grafite', 'Alto contraste'];
const icons = [Monitor, Sun, Moon, Layers, Contrast];
const nav = ['Planilhas', 'Agendamentos', 'Fila', 'Histórico'];
const navIcons = [Table2, CalendarClock, ListVideo, History];
const ids = kit.exemplos.map((f) => f.id);
const name = (id: string) => kit.exemplos.find((f) => f.id === id)!.nome;
const label: Record<string, string> = {
  atualizando: 'Atualizando',
  verificando: 'Verificando',
  concluido: 'Concluída',
  ocupado: 'Em uso',
  pronto: 'Na fila',
  disponivel: 'Disponível',
  aguardando: 'Aguardando',
};
const themesDesktop = () => (window as any).pywebview?.api;
function readTheme() {
  try {
    return localStorage.getItem('atualizapf-demo-tema') || document.documentElement.dataset.pref!;
  } catch {
    return document.documentElement.dataset.pref!;
  }
}
function Badge({ state }: { state: string }) {
  const Icon =
    state === 'concluido'
      ? CheckCircle2
      : state === 'ocupado'
        ? AlertCircle
        : state === 'atualizando' || state === 'verificando'
          ? LoaderCircle
          : Clock3;
  return (
    <span className={'badge ' + state}>
      {state === 'disponivel' ? <i /> : <Icon size={14} />} {label[state]}
    </span>
  );
}
function FileName({ id }: { id: string }) {
  return (
    <span className="file">
      <Sheet />
      {name(id)}
    </span>
  );
}
function Modal({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = dialog.current!;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      ref={dialog}
      aria-labelledby="dialog-title"
      onCancel={close}
      onClick={(e) => {
        if (e.target === dialog.current) close();
      }}
    >
      <div className="modal">
        <div className="row">
          <h2 id="dialog-title">{title}</h2>
          <button className="icon" aria-label="Fechar" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function Picker({
  selected,
  title,
  close,
  save,
}: {
  selected: string[];
  title: string;
  close: () => void;
  save: (ids: string[], title: string) => void;
}) {
  const [choices, set] = useState(selected.length ? selected : ids);
  const [text, rename] = useState(title);
  return (
    <Modal title="Adicionar exemplos" close={close}>
      <p>Escolha os arquivos fictícios da rotina. Para seguir o guia, mantenha os três.</p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          save(
            ids.filter((id) => choices.includes(id)),
            text.trim(),
          );
        }}
      >
        <label className="field">
          Nome do grupo
          <input required maxLength={50} value={text} onChange={(e) => rename(e.target.value)} />
        </label>
        {ids.map((id) => (
          <label className="pick" key={id}>
            <FileName id={id} />
            <input
              type="checkbox"
              checked={choices.includes(id)}
              onChange={(e) =>
                set(e.target.checked ? [...choices, id] : choices.filter((k) => k !== id))
              }
            />
          </label>
        ))}
        <div className="buttons end">
          <button type="button" className="plain" onClick={close}>
            Cancelar
          </button>
          <button disabled={!choices.length || !text.trim()} className="primary">
            Salvar grupo <ArrowRight />
          </button>
        </div>
      </form>
    </Modal>
  );
}
function Schedule({ a, change }: { a: Agenda; change: (a: Agenda) => void }) {
  const patch = (v: Partial<Agenda>) => change({ ...a, ...v });
  const { error, times } = preview(a);
  return (
    <div className="schedule">
      <section className="card pad">
        <h2>Frequência</h2>
        <div className="segments">
          {(['intervalo', 'fixo', 'manual'] as const).map((key, i) => (
            <button key={key} aria-pressed={key === a.modo} onClick={() => patch({ modo: key })}>
              {['Intervalo', 'Horários fixos', 'Manual'][i]}
            </button>
          ))}
        </div>
        {a.modo === 'manual' ? (
          <p>A rotina só começa por comando manual. Nenhuma execução programada.</p>
        ) : (
          <>
            <fieldset>
              <legend>Dias da semana</legend>
              <div className="days">
                {days.map((day, i) => (
                  <button
                    key={day}
                    aria-pressed={a.dias_iso.includes(i + 1)}
                    onClick={() =>
                      patch({
                        dias_iso: a.dias_iso.includes(i + 1)
                          ? a.dias_iso.filter((x) => x !== i + 1)
                          : [...a.dias_iso, i + 1],
                      })
                    }
                  >
                    {day}
                  </button>
                ))}
              </div>
            </fieldset>
            {a.modo === 'intervalo' ? (
              <div className="hours">
                <label className="field">
                  A cada
                  <select
                    value={a.intervalo_minutos}
                    onChange={(e) => patch({ intervalo_minutos: +e.target.value })}
                  >
                    {[5, 10, 15, 30, 60, 120].map((n) => (
                      <option key={n} value={n}>
                        {n} minutos
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  Início
                  <input
                    type="time"
                    value={a.inicio}
                    onChange={(e) => patch({ inicio: e.target.value })}
                  />
                </label>
                <label className="field">
                  Fim
                  <input type="time" value={a.fim} onChange={(e) => patch({ fim: e.target.value })} />
                </label>
              </div>
            ) : (
              <label className="field">
                Horários separados por vírgula
                <input value={a.fixos} onChange={(e) => patch({ fixos: e.target.value })} />
              </label>
            )}
          </>
        )}
      </section>
      <section className="card pad">
        <h2>Próximos horários</h2>
        <div aria-live="polite">
          {error ? (
            <p className="error">{error}</p>
          ) : a.modo === 'manual' ? (
            <p>Sem agenda automática</p>
          ) : (
            times.map((s) => (
              <div className="slot" key={s}>
                <Clock3 />
                {s}
              </div>
            ))
          )}
        </div>
        <small>Prévia a partir de segunda-feira.</small>
      </section>
    </div>
  );
}
function App() {
  const [theme, setTheme] = useState(readTheme);
  const [prefWarning, setWarn] = useState(false);
  const [page, setPage] = useState(0);
  const [collapsed, collapse] = useState(false);
  const [modal, setModal] = useState('');
  const [mode, setMode] = useState<'welcome' | 'guide' | 'free'>('welcome');
  const [selected, setSelected] = useState<string[]>([]);
  const [group, setGroup] = useState(kit.titulo);
  const [agenda, setAgenda] = useState(defaultAgenda);
  const [approved, approve] = useState(false);
  const [p, setPlayer] = useState(initial);
  const [q, query] = useState('');
  const [filter, filterBy] = useState('todos');
  const [file, choose] = useState('todos');
  const [issue, onlyIssue] = useState(false);
  const main = useRef<HTMLElement>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const header = useRef<HTMLSelectElement>(null);
  const welcome = mode === 'welcome',
    guide = mode === 'guide',
    has = selected.length > 0,
    started = p.phase !== 'idle',
    running = p.phase === 'running',
    done = p.phase === 'done';
  const { history, latest, complete, pending, current, clock } = snapshot(p);
  const valid = compatible(agenda, selected);
  const ThemeIcon = icons[themes.indexOf(theme)] || Monitor;
  function go(i: number) {
    setPage(i);
    query('');
    onlyIssue(false);
    filterBy('todos');
    choose('todos');
    requestAnimationFrame(() => {
      main.current?.scrollTo(0, 0);
      title.current?.focus({ preventScroll: true });
    });
  }
  function action(a: Action) {
    const now = performance.now();
    setPlayer((old) => update(old, a, now));
  }
  function restore() {
    setSelected(ids);
    setGroup(kit.titulo);
    setAgenda(defaultAgenda);
    approve(false);
    query('');
    onlyIssue(false);
  }
  function reset() {
    action('reset');
    setSelected([]);
    setGroup(kit.titulo);
    setAgenda(defaultAgenda);
    approve(false);
    setMode('welcome');
    setModal('');
    go(0);
  }
  function begin() {
    go(2);
    action('play');
  }
  function jump(i: number) {
    if (welcome && i !== 0) {
      setMode('free');
      restore();
    }
    go(i);
  }
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => action('tick'), 90);
    return () => clearInterval(timer);
  }, [running]);
  useEffect(() => {
    if (done) go(3);
  }, [done]);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);
  async function applyTheme(t: string) {
    setTheme(t);
    try {
      if (themesDesktop()) {
        setWarn(!(await themesDesktop().save_theme(t)));
        return;
      }
      localStorage.setItem('atualizapf-demo-tema', t);
      setWarn(false);
    } catch {
      setWarn(true);
    }
  }
  const close = () => setModal('');
  const message = done
    ? 'Todos os arquivos foram atualizados na simulação.'
    : !current
      ? 'A fila está pronta.'
      : current.estado === 'ocupado'
        ? 'Estoque está em uso. Nova tentativa às 08:07.'
        : current.estado === 'concluido' && pending === 1
          ? 'Custos terminou. Estoque volta à fila às 08:07.'
          : name(current.id) +
            ' · ' +
            label[current.estado] +
            (current.tentativa === 2 ? ' na segunda tentativa' : '');
  const steps = [
    'Escolha os arquivos',
    'Defina a frequência',
    'Acompanhe a fila',
    'Confira o resultado',
  ];
  const instructions = [
    'Adicione os três exemplos e salve o grupo Rotina da manhã.',
    'Mantenha o intervalo de 30 minutos, de segunda a sexta, das 08:00 às 18:00.',
    'Observe como a fila continua mesmo com um arquivo em uso.',
    'Filtre por Estoque.xlsb para ver as duas tentativas.',
  ];
  const bar = (
    <div className="buttons">
      {running ? (
        <button className="primary" onClick={() => action('pause')}>
          <Pause /> Pausar
        </button>
      ) : (
        <button className="primary" onClick={() => action('play')}>
          <Play /> Continuar
        </button>
      )}
      <button onClick={() => action('next')}>
        <SkipForward /> Avançar evento
      </button>
    </div>
  );
  const activation = (
    <div className="row controls">
      <button className="plain" onClick={() => go(0)}>
        <ArrowLeft /> Planilhas
      </button>
      {!valid ? (
        <button onClick={restore}>
          <RotateCcw /> Restaurar exemplo
        </button>
      ) : approved ? (
        <button className="primary" onClick={begin}>
          <Play /> Simular agora
        </button>
      ) : (
        <button className="primary" onClick={() => approve(true)}>
          <Check /> Confirmar agenda
        </button>
      )}
    </div>
  );
  const replay = (
    <button className="primary" onClick={reset}>
      <RotateCcw /> Reiniciar demonstração
    </button>
  );
  const files = (has ? selected : ids).filter(
    (id) =>
      name(id).toLowerCase().includes(q.trim().toLowerCase()) &&
      (!issue || latest.get(id)?.estado === 'ocupado'),
  );
  const records = history.filter(
    (e) => (file === 'todos' || e.id === file) && (filter === 'todos' || filter === e.estado),
  );
  return (
    <div className={'app ' + (collapsed ? 'collapsed' : '')}>
      <aside>
        <div className="brand">
          <Logo />
          <span>
            Atualiza<b>PF</b>
          </span>
        </div>
        <nav aria-label="Principal">
          <small>MENU PRINCIPAL</small>
          {nav.map((n, i) => {
            const I = navIcons[i];
            return (
              <button
                key={n}
                title={n}
                aria-label={n}
                aria-current={page === i ? 'page' : undefined}
                onClick={() => jump(i)}
              >
                <I />
                <span>{n}</span>
                {i === 2 && started && !done && <i />}
              </button>
            );
          })}
        </nav>
        <div className="sidebottom">
          <button title="Guia da demo" aria-label="Guia da demo" onClick={() => setModal('help')}>
            <BookOpen />
            <span>Guia da demo</span>
          </button>
          <button
            title="Reiniciar demonstração"
            aria-label="Reiniciar demonstração"
            onClick={() => setModal('reset')}
          >
            <RotateCcw />
            <span>Reiniciar demo</span>
          </button>
          <div className="divider" />
          <button
            title={collapsed ? 'Expandir menu' : 'Recolher menu'}
            aria-label={collapsed ? 'Expandir menu' : 'Recolher menu'}
            onClick={() => collapse(!collapsed)}
          >
            {collapsed ? <ChevronsRight /> : <ChevronsLeft />}
            <span>Recolher menu</span>
          </button>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <h1 tabIndex={-1} ref={title}>
            {nav[page]}
          </h1>
          <div className="headerRight">
            <span className="demo">
              <i /> DEMO <span>·</span> Dados fictícios
            </span>
            <label className="theme">
              <ThemeIcon />
              <select
                ref={header}
                aria-label="Tema"
                value={theme}
                onChange={(e) => applyTheme(e.target.value)}
              >
                {themes.map((t) => (
                  <option key={t}>{t}</option>
                ))}
              </select>
              <ChevronDown />
            </label>
          </div>
        </header>
        <main ref={main}>
          <div className="wrap">
            {prefWarning && <p role="alert">O tema foi aplicado apenas nesta sessão.</p>}
            {welcome && (
              <section className="hero">
                <div>
                  <span className="eyebrow">
                    <Timer /> GUIA INTERATIVO <i /> 32 S
                  </span>
                  <h2>Automatize sua rotina</h2>
                  <p>
                    Escolha planilhas, programe horários e acompanhe cada atualização. Tudo em uma
                    simulação, sem alterar arquivos reais.
                  </p>
                  <div className="buttons">
                    <button
                      className="primary"
                      onClick={() => {
                        setMode('guide');
                        go(0);
                      }}
                    >
                      <Play fill="currentColor" />
                      Iniciar demonstração
                    </button>
                    <button
                      className="plain"
                      onClick={() => {
                        setMode('free');
                        restore();
                        go(0);
                      }}
                    >
                      Explorar por conta própria <ArrowRight />
                    </button>
                  </div>
                </div>
                <Artwork />
              </section>
            )}
            {guide && (
              <div className="guide">
                <div className="counter">
                  {page + 1}
                  <small>/4</small>
                </div>
                <div>
                  <strong>{steps[page]}</strong>
                  <span>{instructions[page]}</span>
                </div>
                <button
                  className="icon"
                  aria-label="Dispensar guia"
                  title="Dispensar guia"
                  onClick={() => setMode('free')}
                >
                  <X />
                </button>
              </div>
            )}
            {started && !done && page !== 2 && (
              <div className="guide">
                <Clock3 />
                <span>
                  {running ? 'Simulação em andamento' : 'Simulação pausada'} · {clock}
                </span>
                <button onClick={() => go(2)}>
                  Ver fila <ArrowRight />
                </button>
              </div>
            )}
            {page === 0 && (
              <>
                <div className="row sectionTitle">
                  <div>
                    <h2>
                      {has ? group : 'Planilhas de exemplo'}{' '}
                      <span className="num">{has ? selected.length : ids.length}</span>
                    </h2>
                    {welcome && <p>Conheça os arquivos que fazem parte da simulação.</p>}
                  </div>
                  {!welcome && !started && (
                    <button onClick={() => setModal('pick')}>
                      {has ? <Settings2 /> : <Plus />}
                      {has ? 'Editar grupo' : 'Adicionar exemplos'}
                    </button>
                  )}
                </div>
                {has && (
                  <div className="buttons filters">
                    <label className="search">
                      <Search />
                      <input
                        type="search"
                        aria-label="Buscar planilha"
                        placeholder="Buscar planilha"
                        value={q}
                        onChange={(e) => query(e.target.value)}
                      />
                    </label>
                    {started && (
                      <button aria-pressed={issue} onClick={() => onlyIssue(!issue)}>
                        <SlidersHorizontal /> Em uso
                      </button>
                    )}
                  </div>
                )}
                <div className="card tablebox">
                  <table>
                    <thead>
                      <tr>
                        <th>Planilha</th>
                        <th>{started ? 'Último sucesso' : 'Formato'}</th>
                        <th>{started ? 'Próxima rodada' : 'Ordem na fila'}</th>
                        <th>Situação</th>
                        {has && !started && <th aria-label="Ações" />}
                      </tr>
                    </thead>
                    <tbody>
                      {files.map((id) => (
                        <tr key={id}>
                          <td>
                            <FileName id={id} />
                          </td>
                          <td>
                            {started ? (
                              latest.get(id)?.estado === 'concluido' ? (
                                latest.get(id)!.hora
                              ) : (
                                '—'
                              )
                            ) : (
                              <span className="format">{name(id).split('.')[1].toUpperCase()}</span>
                            )}
                          </td>
                          <td>
                            {started
                              ? kit.resultado.proxima_rodada
                              : (has ? selected : ids).indexOf(id) + 1 + 'ª'}
                          </td>
                          <td>
                            <Badge
                              state={latest.get(id)?.estado ?? (started ? 'pronto' : 'disponivel')}
                            />
                          </td>
                          {has && !started && (
                            <td>
                              <button
                                className="icon"
                                aria-label={'Remover ' + name(id) + ' do grupo'}
                                onClick={() => {
                                  setSelected(selected.filter((k) => k !== id));
                                  approve(false);
                                  query('');
                                }}
                              >
                                <Trash2 />
                              </button>
                            </td>
                          )}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!files.length && <p className="empty">Nenhuma planilha encontrada.</p>}
                </div>
                {!welcome && has && !started && (
                  <div className="buttons end">
                    <button className="primary" onClick={() => go(1)}>
                      Configurar agenda <ArrowRight />
                    </button>
                  </div>
                )}
                {done && <div className="buttons end">{replay}</div>}
              </>
            )}
            {page === 1 && (
              <>
                <div className="row sectionTitle">
                  <h2>{group}</h2>
                  <small>
                    {selected.length} {selected.length === 1 ? 'arquivo' : 'arquivos'}
                  </small>
                </div>
                {!has ? (
                  <section className="card pad">
                    <p>Escolha os exemplos para configurar a agenda.</p>
                    <button className="primary" onClick={() => setModal('pick')}>
                      <Plus /> Adicionar exemplos
                    </button>
                  </section>
                ) : started ? (
                  <section className="card pad">
                    <h2>Agenda simulada</h2>
                    <p>Segunda a sexta · Das 08:00 às 18:00 · A cada 30 minutos</p>
                    <p>Próxima rodada teórica às 08:30. A demonstração termina após uma rodada.</p>
                    {done ? replay : <button onClick={() => go(2)}>Ver fila</button>}
                  </section>
                ) : (
                  <>
                    <Schedule
                      a={agenda}
                      change={(a) => {
                        setAgenda(a);
                        approve(false);
                      }}
                    />
                    {!valid && (
                      <p className="note">
                        <Info /> Você pode explorar os horários. Para reproduzir o roteiro, restaure os
                        três arquivos e a agenda de exemplo.
                      </p>
                    )}
                    {approved && (
                      <p className="note" role="status">
                        <CheckCircle2 /> Agenda confirmada. A simulação executa apenas a primeira rodada.
                      </p>
                    )}
                    {activation}
                  </>
                )}
              </>
            )}
            {page === 2 && (
              <>
                <div className="row sectionTitle">
                  <h2>{group}</h2>
                  <span className="time">
                    <Clock3 /> {clock} · Hora simulada
                  </span>
                </div>
                {!started ? (
                  <section className="card pad">
                    <p>
                      {approved
                        ? 'Tudo pronto para executar a primeira rodada.'
                        : 'Configure e confirme a agenda antes de iniciar a simulação.'}
                    </p>
                    {approved ? (
                      <button className="primary" onClick={begin}>
                        <Play />
                        Simular agora
                      </button>
                    ) : (
                      <button className="primary" onClick={() => go(has ? 1 : 0)}>
                        {has ? 'Configurar agenda' : 'Escolher arquivos'}
                        <ArrowRight />
                      </button>
                    )}
                  </section>
                ) : (
                  <>
                    <section className="card pad player">
                      <div className="row">
                        <h2>
                          {done
                            ? 'Rodada concluída'
                            : running
                              ? 'Simulação em andamento'
                              : 'Simulação pausada'}
                        </h2>
                        <b>{Math.floor(p.ms / 1000)} / 32 s</b>
                      </div>
                      <progress max={duration} value={p.ms} aria-label="Progresso da reprodução" />
                      <p role="status">{message}</p>
                      <div className="row">
                        {done ? replay : bar}
                        <small>{complete} de 3 concluídas</small>
                      </div>
                    </section>
                    <div className="card tablebox">
                      <table>
                        <thead>
                          <tr>
                            <th>Planilha</th>
                            <th>Tentativa</th>
                            <th>Próxima ação</th>
                            <th>Situação</th>
                          </tr>
                        </thead>
                        <tbody>
                          {selected.map((id) => {
                            const e = latest.get(id);
                            return (
                              <tr key={id}>
                                <td>
                                  <FileName id={id} />
                                </td>
                                <td>{e ? e.tentativa + 'ª' : '—'}</td>
                                <td>
                                  {e?.repetir_as
                                    ? 'Repetir às ' + e.repetir_as
                                    : e?.estado === 'concluido'
                                      ? 'Finalizada'
                                      : e
                                        ? 'Em andamento'
                                        : 'Aguardar'}
                                </td>
                                <td>
                                  <Badge state={e?.estado || 'pronto'} />
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </>
                )}
              </>
            )}
            {page === 3 && (
              <>
                {done && (
                  <section className="result" role="status">
                    <CheckCircle2 size={32} />
                    <div>
                      <h2>{complete} planilhas concluídas</h2>
                      <p>
                        {history.length} tentativas · {pending} pendências · Próxima rodada teórica às {kit.resultado.proxima_rodada}
                      </p>
                    </div>
                    {replay}
                  </section>
                )}
                <div className="row sectionTitle">
                  <h2>Histórico de tentativas</h2>
                </div>
                {!started ? (
                  <section className="card pad">
                    <p>As tentativas aparecem aqui quando você inicia a simulação.</p>
                    <button onClick={() => go(approved ? 2 : has ? 1 : 0)}>
                      {approved ? 'Ver fila' : has ? 'Configurar agenda' : 'Escolher arquivos'}
                      <ArrowRight />
                    </button>
                  </section>
                ) : (
                  <>
                    <div className="buttons filters">
                      <select
                        aria-label="Filtrar planilha"
                        value={file}
                        onChange={(e) => choose(e.target.value)}
                      >
                        <option value="todos">Todas as planilhas</option>
                        {ids.map((id) => (
                          <option value={id} key={id}>
                            {name(id)}
                          </option>
                        ))}
                      </select>
                      <select
                        aria-label="Filtrar situação"
                        value={filter}
                        onChange={(e) => filterBy(e.target.value)}
                      >
                        <option value="todos">Todas as situações</option>
                        {['concluido', 'ocupado', 'verificando', 'atualizando'].map((s) => (
                          <option key={s} value={s}>
                            {label[s]}
                          </option>
                        ))}
                      </select>
                      <button
                        className="plain"
                        onClick={() => {
                          filterBy('todos');
                          choose('todos');
                        }}
                      >
                        Limpar filtros
                      </button>
                    </div>
                    <div className="card tablebox">
                      <table>
                        <thead>
                          <tr>
                            <th>Planilha</th>
                            <th>Hora</th>
                            <th>Tentativa</th>
                            <th>Situação</th>
                          </tr>
                        </thead>
                        <tbody>
                          {records.map((e) => (
                            <tr key={e.id + e.tentativa}>
                              <td>
                                <FileName id={e.id} />
                              </td>
                              <td>{e.hora}</td>
                              <td>{e.tentativa}ª</td>
                              <td>
                                <Badge state={e.estado} />
                                {e.repetir_as && (
                                  <small className="reason">Nova tentativa às {e.repetir_as}</small>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      {!records.length && <p className="empty">Nenhuma tentativa para estes filtros.</p>}
                    </div>
                  </>
                )}
              </>
            )}
          </div>
        </main>
      </div>
      {modal === 'pick' && (
        <Picker
          selected={selected}
          title={group}
          close={close}
          save={(s, t) => {
            setSelected(s);
            setGroup(t);
            approve(false);
            close();
            query('');
          }}
        />
      )}
      {modal === 'reset' && (
        <Modal title="Reiniciar demonstração?" close={close}>
          <p>A fila e o histórico fictício serão apagados. Seu tema será mantido.</p>
          <div className="buttons end">
            <button onClick={close}>Cancelar</button>
            {replay}
          </div>
        </Modal>
      )}
      {modal === 'help' && (
        <Modal title="Guia da demo" close={close}>
          <ol>
            <li>Adicione Vendas, Estoque e Custos ao grupo.</li>
            <li>Confirme o intervalo de 30 minutos, das 08:00 às 18:00, de segunda a sexta.</li>
            <li>Escolha Simular agora. Pause ou avance um evento por vez.</li>
            <li>Confira as duas tentativas de Estoque no histórico.</li>
          </ol>
          <p>
            São 32 segundos de reprodução. Nenhum arquivo real é aberto e nenhuma agenda é criada no
            Windows.
          </p>
          <div className="buttons end">
            <button className="primary" onClick={close}>
              Entendi
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}
createRoot(document.getElementById('root')!).render(<App />);
