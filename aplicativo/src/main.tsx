import { useEffect, useRef, useState, type ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import {
  Settings,
  Table2,
  CalendarClock,
  ListOrdered,
  History,
  RotateCcw,
  Monitor,
  Sun,
  Moon,
  Layers,
  Contrast,
  ChevronDown,
  ChevronsLeft,
  ChevronsRight,
  CheckCircle2,
  Clock3,
  LoaderCircle,
  AlertCircle,
  Play,
  Pause,
  Plus,
  Search,
  Trash2,
  Settings2,
  X,
  ArrowRight,
  FolderPlus,
  Download,
  Power,
  PanelBottomClose,
  FileClock,
  FileCheck2,
} from 'lucide-react';
import { Logo, Artwork, Sheet } from './art';
import { Editor } from './editor';
import { format, desc } from './agenda';
import type { FileItem, Snapshot, Cmd } from './types';
const themes = ['Sistema', 'Claro', 'Escuro', 'Grafite', 'Alto contraste'];
const themeIcons = [Monitor, Sun, Moon, Layers, Contrast];
const pages = ['Planilhas', 'Agendamentos', 'Fila', 'Histórico', 'Configurações'];
const icons = [Table2, CalendarClock, ListOrdered, History, Settings];
const statuses: Record<string, string> = {
  idle: 'Manual',
  scheduled: 'Agendada',
  queued: 'Na fila',
  running: 'Atualizando',
  busy: 'Indisponível',
  review: 'Revisar',
  ok: 'Concluída',
  retry: 'Nova tentativa',
};
function Status({ value }: { value: string }) {
  const Icon =
    value === 'ok'
      ? CheckCircle2
      : value === 'running'
        ? LoaderCircle
        : ['review', 'busy'].includes(value)
          ? AlertCircle
          : Clock3;
  return (
    <span className={'badge ' + value}>
      <Icon size={14} />
      {statuses[value]}
    </span>
  );
}
function Modal({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = dialog.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog aria-labelledby="modalTitle" ref={dialog} onCancel={close}>
      <div className="modal">
        <div className="row">
          <h2 id="modalTitle">{title}</h2>
          <button className="icon" aria-label="Fechar" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function fileLabel(f: { path: string; name: string }, extra?: string) {
  return (
    <span className="identity">
      <Sheet />
      <span className="filedata">
        <b>{f.name}</b>
        <small title={f.path}>
          {extra ? extra + ' · ' : ''}
          {f.path.slice(0, -f.name.length)}
        </small>
      </span>
    </span>
  );
}
function seconds(s: number) {
  return Math.floor(Math.max(0, s) / 60) + 'min ' + Math.floor(Math.max(0, s) % 60) + 's';
}
function App() {
  const [data, replace] = useState<Snapshot>();
  const [page, setPage] = useState(0);
  const [small, toggle] = useState(false);
  const [modal, setModal] = useState('');
  const [selected, pick] = useState<string[]>([]);
  const [targets, setTargets] = useState<FileItem[]>([]);
  const [msg, tell] = useState('');
  const [err, warn] = useState('');
  const [loading, wait] = useState(false);
  const [search, query] = useState('');
  const [group, setGroup] = useState('');
  const [filter, setFilter] = useState('all');
  const [period, setPeriod] = useState(0);
  const [only, choose] = useState('');
  const [connection, connect] = useState('');
  const main = useRef<HTMLElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const epoch = useRef(0);
  async function sync() {
    const current = ++epoch.current;
    try {
      if (!window.pywebview?.api) return;
      const snapshot = await window.pywebview.api.status();
      if (current !== epoch.current) return;
      document.documentElement.dataset.theme = snapshot.theme;
      replace(snapshot);
      connect('');
    } catch {
      connect('A conexão com a fila foi interrompida. Reabra o aplicativo.');
    }
  }
  useEffect(() => {
    window.solicitarSaida = () => {
      warn('');
      setModal('exit');
    };
    window.addEventListener('pywebviewready', sync);
    sync();
    const timer = setInterval(sync, 1200);
    return () => {
      clearInterval(timer);
      window.removeEventListener('pywebviewready', sync);
    };
  }, []);
  useEffect(() => {
    if (msg) {
      const t = setTimeout(() => tell(''), 5000);
      return () => clearTimeout(t);
    }
  }, [msg]);
  function clear() {
    query('');
    setGroup('');
    setFilter('all');
    choose('');
    setPeriod(0);
    pick([]);
  }
  function go(i: number) {
    clear();
    warn('');
    setPage(i);
    requestAnimationFrame(() => {
      main.current?.scrollTo(0, 0);
      heading.current?.focus({ preventScroll: true });
    });
  }
  const run: Cmd = async (op, params = {}) => {
    if (loading || !window.pywebview?.api) return false;
    wait(true);
    warn('');
    tell('');
    try {
      const result = await window.pywebview.api.request(op, params);
      if (!result.ok) {
        warn(result.message);
        return false;
      }
      if (result.message) tell(result.message);
      if (['config', 'remove', 'pick', 'run'].includes(op)) clear();
      if (op !== 'exit') await sync();
      return true;
    } catch {
      warn('A operação não foi confirmada. Confira o histórico.');
      return false;
    } finally {
      wait(false);
    }
  };
  if (!data)
    return (
      <main className="loading">
        <Logo />
        <h1>AtualizaPF</h1>
        <p>{connection || 'Carregando suas rotinas…'}</p>
      </main>
    );
  const d = data;
  const active = d.active;
  const files = d.files;
  const find = (id: string) => files.find((f) => f.id === id)!;
  const waiting = files.filter((f) => f.retry).sort((a, b) => a.retry - b.retry);
  const allJobs = [...(active ? [active] : []), ...d.queue];
  const locked = (f: FileItem) => allJobs.some((j) => j.id === f.id);
  const status = (f: FileItem) =>
    active?.id === f.id
      ? 'running'
      : locked(f)
        ? 'queued'
        : f.retry
          ? 'retry'
          : f.status === 'idle' && f.enabled
            ? 'scheduled'
            : f.status;
  const chosen = files.filter((f) => selected.includes(f.id));
  const groups = [...new Set(files.map((f) => f.group))].sort();
  const visible = files.filter(
    (f) =>
      (!group || group === f.group) &&
      f.path.toLocaleLowerCase().includes(search.trim().toLocaleLowerCase()) &&
      (filter === 'all' ||
        (filter === 'review' ? ['review', 'busy', 'retry'].includes(status(f)) : f.enabled)),
  );
  const records = d.history.filter(
    (h) =>
      (!only || h.path === only) &&
      (!period || h.end >= d.now - period * 86400) &&
      (filter === 'all' || h.status === filter),
  );
  const Icon = themeIcons[themes.indexOf(d.theme)] || Monitor;
  const open = (kind: string, list: FileItem[] = []) => {
    setTargets(list);
    warn('');
    setModal(kind);
  };
  const close = () => {
    setModal('');
    warn('');
  };
  const done =
    (op: string, params: Record<string, unknown> = {}, next = -1) =>
    async () => {
      if (await run(op, { ids: targets.map((f) => f.id), ...params })) {
        close();
        if (next >= 0) go(next);
      }
    };
  const hand = (
    <button className="primary" disabled={loading} onClick={() => run('pick')}>
      <Plus />
      Adicionar planilhas
    </button>
  );
  const appearance = (
    <label className="theme">
      <Icon />
      <select
        aria-label="Tema"
        value={d.theme}
        onChange={(e) => run('theme', { value: e.target.value })}
      >
        {themes.map((t) => (
          <option key={t}>{t}</option>
        ))}
      </select>
      <ChevronDown />
    </label>
  );
  const actionButtons = (list: FileItem[]) => {
    const busy = list.some(locked);
    return (
      <div className="buttons">
        <button disabled={busy || loading} onClick={() => open('config', list)}>
          <Settings2 />
          Configurar
        </button>
        <button className="primary" disabled={busy || loading} onClick={() => open('run', list)}>
          <Play />
          Atualizar agora
        </button>
        <button
          className="icon"
          title="Remover da lista"
          aria-label="Remover da lista"
          disabled={busy || loading}
          onClick={() => open('remove', list)}
        >
          <Trash2 />
        </button>
      </div>
    );
  };
  const hold = (
    <button disabled={loading} onClick={() => run('hold', { value: !d.hold })}>
      {d.hold ? <Play /> : <Pause />}
      {d.hold ? 'Retomar fila' : active ? 'Parar após a atual' : 'Pausar fila'}
    </button>
  );
  const pause = (
    <button disabled={loading} onClick={() => run('pause', { value: !d.paused })}>
      {d.paused ? <Play /> : <Pause />}
      {d.paused ? 'Retomar agendas' : 'Pausar agendas'}
    </button>
  );
  const checked = visible.length > 0 && visible.every((f) => selected.includes(f.id));
  const empty = (
    <section className="hero">
      <div>
        <span className="eyebrow">
          <CalendarClock /> PRIMEIROS PASSOS
        </span>
        <h2>Sua rotina no Excel</h2>
        <p>
          Adicione arquivos, escolha a frequência e acompanhe cada atualização. Você decide quando
          começar a salvar automaticamente.
        </p>
        <div className="buttons">{hand}</div>
      </div>
      <Artwork />
    </section>
  );
  const confirm = (label: string, fn: () => void) => (
    <div className="buttons end">
      <button onClick={close}>Cancelar</button>
      <button className="primary" disabled={loading} onClick={fn}>
        {label}
      </button>
    </div>
  );
  return (
    <div className={'app ' + (small ? 'collapsed' : '')}>
      <aside>
        <div className="brand">
          <Logo />
          <span>
            Atualiza<b>PF</b>
          </span>
        </div>
        <nav aria-label="Principal">
          <small>MENU PRINCIPAL</small>
          {pages.map((n, i) => {
            const I = icons[i];
            return (
              <button
                key={i}
                title={n}
                aria-label={n}
                aria-current={i === page ? 'page' : undefined}
                onClick={() => go(i)}
              >
                <I />
                <span>{n}</span>
                {i === 2 && allJobs.length > 0 && <i />}
              </button>
            );
          })}
        </nav>
        <div className="sidebottom">
          <button title="Minimizar" aria-label="Minimizar" onClick={() => run('hide')}>
            <PanelBottomClose />
            <span>Minimizar</span>
          </button>
          <button title="Sair" aria-label="Sair" onClick={() => open('exit')}>
            <Power />
            <span>Sair</span>
          </button>
          <div className="divider" />
          <button
            title={small ? 'Expandir menu' : 'Recolher menu'}
            aria-label={small ? 'Expandir menu' : 'Recolher menu'}
            onClick={() => toggle(!small)}
          >
            {small ? <ChevronsRight /> : <ChevronsLeft />}
            <span>Recolher menu</span>
          </button>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <h1 ref={heading} tabIndex={-1}>
            {pages[page]}
          </h1>
          <div className="headerRight">
            <span className={'badge ' + (d.paused ? 'busy' : 'ok')}>
              <i />
              {d.paused
                ? 'Agendas pausadas'
                : files.some((f) => f.enabled)
                  ? files.filter((f) => f.enabled).length + ' com agenda'
                  : 'Modo manual'}
            </span>
            {appearance}
          </div>
        </header>
        <main ref={main}>
          <div className="wrap">
            {(connection || d.error || (!modal && err)) && (
              <p role="alert" className="warning">
                {connection || d.error || err}
              </p>
            )}
            {!modal && msg && (
              <div role="status" className="guide">
                <CheckCircle2 />
                {msg}
              </div>
            )}
            {page !== 2 && (active || d.hold || d.queue.length > 0) && (
              <div className="guide">
                <Clock3 />
                <span>
                  {active
                    ? find(active.id).name + ' · ' + active.stage
                    : d.hold
                      ? 'Fila pausada'
                      : d.queue.length + ' aguardando'}
                </span>
                <button onClick={() => go(2)}>
                  Ver fila
                  <ArrowRight />
                </button>
              </div>
            )}
            {page < 2 && !files.length && (
              <>
                {empty}
                <div className="howto">
                  {['Adicione os arquivos', 'Configure a rotina', 'Confira o histórico'].map((t, i) => (
                    <section key={t}>
                      <span className="step">{i + 1}</span>
                      <h2>{t}</h2>
                      <p>
                        {
                          [
                            'Escolha arquivos confiáveis em formato XLSX, XLSM, XLSB ou XLS.',
                            'Use horários fixos ou um intervalo. Cada cadastro começa no modo manual.',
                            'Veja o último sucesso, as novas tentativas e o que precisa de revisão.',
                          ][i]
                        }
                      </p>
                    </section>
                  ))}
                </div>
              </>
            )}
            {page < 2 && !!files.length && (
              <>
                <div className="row sectionTitle">
                  <div>
                    <h2>
                      {page === 0 ? 'Minhas planilhas' : 'Rotinas por arquivo'}{' '}
                      <span className="num">{files.length}</span>
                    </h2>
                    <p>
                      {page === 0
                        ? 'Selecione uma ou mais planilhas para executar ou configurar em grupo.'
                        : 'Pausar agendas suspende novos disparos. A fila já iniciada continua.'}
                    </p>
                  </div>
                  {page === 0 ? hand : pause}
                </div>
                <div className="filters buttons">
                  <label className="search">
                    <Search />
                    <input
                      type="search"
                      value={search}
                      aria-label="Buscar arquivo"
                      placeholder="Buscar nome ou pasta"
                      onChange={(e) => {
                        query(e.target.value);
                        pick([]);
                      }}
                    />
                  </label>
                  <select
                    aria-label="Grupo"
                    value={group}
                    onChange={(e) => {
                      setGroup(e.target.value);
                      pick([]);
                    }}
                  >
                    <option value="">Todos os grupos</option>
                    {groups.map((g) => (
                      <option key={g}>{g}</option>
                    ))}
                  </select>
                  <select
                    aria-label="Situação"
                    value={filter}
                    onChange={(e) => {
                      setFilter(e.target.value);
                      pick([]);
                    }}
                  >
                    <option value="all">Todas as situações</option>
                    <option value="review">Exigem atenção</option>
                    <option value="enabled">Agenda ativa</option>
                  </select>
                </div>
                {chosen.length > 0 && (
                  <div className="row selection">
                    <strong>Seleção ({chosen.length})</strong>
                    {actionButtons(chosen)}
                  </div>
                )}
                <div className="card tablebox">
                  <table>
                    <thead>
                      <tr>
                        <th className="box">
                          <input
                            type="checkbox"
                            aria-label="Selecionar todas as visíveis"
                            checked={checked}
                            onChange={() => pick(checked ? [] : visible.map((f) => f.id))}
                          />
                        </th>
                        <th>Planilha</th>
                        <th>{page ? 'Frequência' : 'Último sucesso'}</th>
                        <th>Próxima</th>
                        <th>{page ? 'Agenda' : 'Situação'}</th>
                        <th aria-label="Opções" />
                      </tr>
                    </thead>
                    <tbody>
                      {visible.map((f) => (
                        <tr key={f.id}>
                          <td className="box">
                            <input
                              type="checkbox"
                              aria-label={'Selecionar ' + f.name}
                              checked={selected.includes(f.id)}
                              onChange={(e) =>
                                pick(
                                  e.target.checked
                                    ? [...selected, f.id]
                                    : selected.filter((x) => x !== f.id),
                                )
                              }
                            />
                          </td>
                          <td>
                            <button className="filebtn" onClick={() => open('detail', [f])}>
                              {fileLabel(f, f.group)}
                            </button>
                          </td>
                          <td className={page ? 'desc' : ''}>
                            {page ? desc(f.agenda) : format(f.success)}
                          </td>
                          <td>
                            {d.paused ? '—' : f.retry ? 'Repetir ' + format(f.retry) : format(f.due)}
                          </td>
                          <td>
                            {page ? (
                              f.agenda.mode === 'manual' ? (
                                <small>Manual</small>
                              ) : (
                                <button
                                  disabled={locked(f)}
                                  onClick={() =>
                                    f.enabled
                                      ? run('toggle', { ids: [f.id], value: false })
                                      : open('config', [f])
                                  }
                                >
                                  {f.enabled ? 'Pausar' : 'Ativar…'}
                                </button>
                              )
                            ) : (
                              <Status value={status(f)} />
                            )}
                          </td>
                          <td>
                            <div className="buttons compact">
                              {page === 0 && (
                                <button
                                  className="icon"
                                  aria-label={'Atualizar ' + f.name}
                                  title="Atualizar agora"
                                  disabled={locked(f)}
                                  onClick={() => open('run', [f])}
                                >
                                  <Play />
                                </button>
                              )}
                              <button
                                className="icon"
                                aria-label={'Configurar ' + f.name}
                                title="Configurar"
                                disabled={locked(f)}
                                onClick={() => open('config', [f])}
                              >
                                <Settings2 />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!visible.length && <p className="empty">Nenhum arquivo corresponde aos filtros.</p>}
                </div>
                <p className="foot">
                  Clique no nome para ver a pasta, a regra de validação e o resultado mais recente.
                </p>
              </>
            )}
            {page === 2 && (
              <>
                <div className="row sectionTitle">
                  <div>
                    <h2>
                      {active
                        ? 'Atualização em andamento'
                        : d.hold
                          ? 'Fila pausada'
                          : 'Fila de atualização'}
                    </h2>
                    <p>Uma planilha por vez. Pausar a fila mantém os próximos arquivos em espera.</p>
                  </div>
                  {hold}
                </div>
                {active && (
                  <div className="card pad player">
                    <div className="row">
                      <strong>{find(active.id).name}</strong>
                      <b>{seconds(d.now - active.start)}</b>
                    </div>
                    <div className="activity" />
                    <span>
                      {active.stage} · Tentativa {active.attempt}
                    </span>
                  </div>
                )}
                {!active && !d.queue.length && !waiting.length && d.history.length > 0 ? (
                  <section className="card pad">
                    <div className="row">
                      <h2>Último resultado</h2>
                      <Status value={d.history[0].status} />
                    </div>
                    <p>{fileLabel(d.history[0])}</p>
                    <p>
                      {format(d.history[0].end)} · {d.history[0].message}
                    </p>
                    <button onClick={() => go(3)}>
                      Abrir histórico <ArrowRight />
                    </button>
                  </section>
                ) : allJobs.length + waiting.length === 0 ? (
                  <section className="card empty">
                    <ListOrdered />
                    <h2>Nenhum arquivo na fila</h2>
                    <p>Inicie uma atualização ou configure a agenda de uma planilha.</p>
                    <button onClick={() => go(0)}>
                      Ver planilhas <ArrowRight />
                    </button>
                  </section>
                ) : (
                  <div className="card">
                    {d.queue.map((j) => (
                      <div className="row item" key={j.id}>
                        {fileLabel(find(j.id))}
                        <span>{j.source} · Na fila</span>
                        <button onClick={() => run('cancel', { ids: [j.id] })}>Retirar da fila</button>
                      </div>
                    ))}
                    {waiting.map((f) => (
                      <div className="row item" key={f.id}>
                        {fileLabel(f)}
                        <span>{d.paused ? 'Repetição pausada' : 'Repetir ' + format(f.retry)}</span>
                        <button onClick={() => run('cancel', { ids: [f.id] })}>
                          Cancelar repetição
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}
            {page === 3 && (
              <>
                <div className="row sectionTitle">
                  <div>
                    <h2>Histórico de atualizações</h2>
                    <p>Últimas 500 tentativas. A exportação inclui todo o histórico.</p>
                  </div>
                  <button disabled={!d.history.length} onClick={() => run('export')}>
                    <Download />
                    Exportar CSV
                  </button>
                </div>
                <div className="filters buttons">
                  <select aria-label="Arquivo" value={only} onChange={(e) => choose(e.target.value)}>
                    <option value="">Todos os arquivos</option>
                    {[...new Set(d.history.map((r) => r.path))].map((p) => (
                      <option key={p}>{p}</option>
                    ))}
                  </select>
                  <select
                    aria-label="Resultado"
                    value={filter}
                    onChange={(e) => setFilter(e.target.value)}
                  >
                    <option value="all">Todos os resultados</option>
                    {['ok', 'busy', 'review'].map((k) => (
                      <option key={k} value={k}>
                        {statuses[k]}
                      </option>
                    ))}
                  </select>
                  <select
                    aria-label="Período"
                    value={period}
                    onChange={(e) => setPeriod(+e.target.value)}
                  >
                    {[0, 1, 7, 30].map((t) => (
                      <option key={t} value={t}>
                        {t === 0
                          ? 'Todo o período'
                          : t === 1
                            ? 'Últimas 24 horas'
                            : 'Últimos ' + t + ' dias'}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="card">
                  {!records.length && <p className="empty">Nenhum registro neste período e filtro.</p>}
                  {records.map((r, i) => (
                    <div key={i} className="item">
                      <div className="row">
                        {fileLabel(r)}
                        <Status value={r.status} />
                      </div>
                      <p>
                        {format(r.end)} · {r.source} · Tentativa {r.attempt} · {r.stage} ·{' '}
                        {seconds(r.end - r.start)}
                      </p>
                      <p>{r.message}</p>
                      {r.status === 'busy' &&
                        find(r.id)?.status === 'busy' &&
                        !locked(find(r.id)) &&
                        r.end === d.history.find((h) => h.id === r.id)?.end && (
                          <button onClick={() => open('run', [find(r.id)])}>
                            <RotateCcw />
                            Tentar novamente
                          </button>
                        )}
                    </div>
                  ))}
                </div>
              </>
            )}
            {page === 4 && (
              <>
                <div className="sectionTitle">
                  <h2>Preferências deste computador</h2>
                  <p>
                    O tema fica no canto superior direito. Os cadastros e o histórico ficam no seu perfil
                    do Windows.
                  </p>
                </div>
                <div className="card">
                  <div className="row item">
                    <div>
                      <b>Agendamentos</b>
                      <p>
                        O aplicativo precisa estar aberto. Ao retomar, horários pausados serão ignorados.
                      </p>
                    </div>
                    {pause}
                  </div>
                  <div className="row item">
                    <div>
                      <b>Iniciar com o Windows</b>
                      <p>
                        Abre o AtualizaPF ao entrar nesta conta. O executável precisa permanecer nesta
                        pasta.
                      </p>
                    </div>
                    <button aria-pressed={d.startup} onClick={() => open('startup')}>
                      {d.startup ? 'Ativado' : 'Desativado'}
                    </button>
                  </div>
                  <div className="row item">
                    <div>
                      <b>Avisos de falha</b>
                      <p>
                        {d.tray
                          ? 'Avisar junto ao relógio quando for necessária uma intervenção.'
                          : 'Bandeja indisponível. Consulte o histórico.'}
                      </p>
                    </div>
                    <button
                      disabled={!d.tray}
                      aria-pressed={d.notify}
                      onClick={() => run('notify', { value: !d.notify })}
                    >
                      {d.notify ? 'Ativados' : 'Desativados'}
                    </button>
                  </div>
                  <div className="item">
                    <b>AtualizaPF · 0.2.0</b>
                    <p>
                      Esta edição abre e salva arquivos reais no Excel. Ao minimizar, mantém a agenda em
                      execução. Ao sair, a agenda para. Use um computador responsável por cada planilha
                      da rede.
                    </p>
                  </div>
                </div>
              </>
            )}
          </div>
        </main>
      </div>
      {modal && (
        <Modal
          title={
            {
              config: 'Configurar rotina',
              run: 'Atualizar e salvar?',
              remove: 'Remover da lista?',
              detail: 'Detalhes da planilha',
              exit: 'Sair do AtualizaPF?',
              startup: 'Início com o Windows',
            }[modal] || ''
          }
          close={close}
        >
          {modal === 'config' && <Editor files={targets} run={run} close={close} now={d.now} />}
          {modal === 'detail' &&
            targets.map((t) => {
              const f = find(t.id) || t;
              return (
                <div key={f.id} className="detail">
                  <p>{f.path}</p>
                  <Status value={status(f)} />
                  <p>{f.message || 'Sem atualizações registradas.'}</p>
                  <p>
                    Grupo · {f.group}
                    <br />
                    Agenda · {desc(f.agenda)} {f.enabled ? '(ativa)' : ''}
                    <br />
                    Último sucesso · {format(f.success)}
                    <br />
                    Backup · {f.backup ? 'Ativado' : 'Desativado'}
                    <br />
                    Validação · {f.rule ? f.rule.sheet + '!' + f.rule.cell : 'Processamento do Excel'}
                  </p>
                  {actionButtons([f])}
                </div>
              );
            })}
          {modal === 'run' && (
            <>
              <p>
                O Excel fará duas rodadas e salvará os originais. Se o arquivo estiver em uso, haverá
                tentativas após 5 e 15 minutos. Use apenas fontes confiáveis.
              </p>
              <ul>
                {targets.map((f) => (
                  <li key={f.id}>
                    {f.path} · {f.backup ? 'Com backup' : 'Sem backup'}
                  </li>
                ))}
              </ul>
              {d.hold && <p>A fila está pausada. Retome na aba Fila para começar.</p>}
              {confirm('Atualizar e salvar', done('run', {}, 2))}
            </>
          )}
          {modal === 'remove' && (
            <>
              <p>
                Você vai remover {targets.length} cadastro(s) e suas agendas. Os arquivos no disco e o
                histórico serão preservados.
              </p>
              {confirm('Remover da lista', done('remove'))}
            </>
          )}
          {modal === 'startup' && (
            <>
              <p>
                {d.startup
                  ? 'Retirar a inicialização automática desta conta?'
                  : 'Permitir que o Windows abra este executável ao entrar na sua conta? As agendas ativas poderão salvar as planilhas.'}
              </p>
              {confirm(d.startup ? 'Desativar' : 'Ativar', done('startup', { value: !d.startup }))}
            </>
          )}
          {modal === 'exit' && (
            <>
              <p>
                {active
                  ? 'Aguarde o arquivo atual terminar para sair. Você pode minimizar ou parar a fila após esta atualização.'
                  : 'Sair interrompe as agendas e descarta a fila pendente. Minimize para continuar atualizando em segundo plano.'}
              </p>
              <div className="buttons end">
                <button onClick={close}>Voltar</button>
                {active && !d.hold && (
                  <button onClick={done('hold', { value: true })}>Parar após a atual</button>
                )}
                <button onClick={done('hide')}>Minimizar</button>
                {!active && (
                  <button className="primary" onClick={done('exit')}>
                    Sair do aplicativo
                  </button>
                )}
              </div>
            </>
          )}
          {err && (
            <p role="alert" className="warning">
              {err}
            </p>
          )}
        </Modal>
      )}
    </div>
  );
}
createRoot(document.getElementById('root')!).render(<App />);
