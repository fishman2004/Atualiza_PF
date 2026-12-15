import scenario from '../demo/cenario.json' with { type: 'json' };
export const kit = scenario;
export type EventRow = (typeof kit.eventos)[number];
export const duration = kit.eventos.at(-1)!.segundo * 1000;
export type Player = { ms: number; phase: 'idle' | 'running' | 'paused' | 'done'; start: number };
export const initial: Player = { ms: 0, phase: 'idle', start: 0 };
export type Action = 'play' | 'pause' | 'next' | 'tick' | 'reset';
export function update(p: Player, action: Action, now: number): Player {
  if (action === 'reset') return initial;
  if (p.phase === 'done') return p;
  if (action === 'play' && p.phase !== 'running') return { ...p, phase: 'running', start: now - p.ms };
  if (p.phase === 'idle') return p;
  let ms = p.phase === 'running' ? Math.max(p.ms, now - p.start) : p.ms;
  if (action === 'next')
    ms = (kit.eventos.find((e) => e.segundo * 1000 > p.ms)?.segundo ?? duration / 1000) * 1000;
  if (ms >= duration) return { phase: 'done', ms: duration, start: 0 };
  return { ...p, ms, phase: action === 'pause' || action === 'next' ? 'paused' : p.phase };
}
export function snapshot(p: Player) {
  const events = p.phase === 'idle' ? [] : kit.eventos.filter((e) => e.segundo * 1000 <= p.ms);
  const latest = new Map(events.map((e) => [e.id, e]));
  const history = new Map<string, EventRow>();
  for (const e of events) history.set(e.id + '-' + e.tentativa, e);
  const complete = [...latest.values()].filter((e) => e.estado === 'concluido').length;
  return {
    latest,
    history: [...history.values()].reverse(),
    complete,
    clock: events.at(-1)?.hora ?? kit.agenda.inicio,
    pending: kit.exemplos.length - complete,
    current: events.at(-1),
  };
}
export type Agenda = typeof kit.agenda & { modo: 'intervalo' | 'fixo' | 'manual'; fixos: string };
export const defaultAgenda: Agenda = { ...kit.agenda, modo: 'intervalo', fixos: '08:00, 13:00' };
export const days = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];
export function preview(a: Agenda) {
  const times: string[] = [];
  const fail = (error: string) => ({ times, error });
  if (a.modo === 'manual') return fail('');
  if (!a.dias_iso.length) return fail('Escolha pelo menos um dia.');
  const valid = (s: string) => /^([01]\d|2[0-3]):[0-5]\d$/.test(s);
  let slots: string[] = [];
  if (a.modo === 'fixo') {
    slots = a.fixos
      .split(',')
      .map((x) => x.trim())
      .sort();
    if (!slots.every(valid))
      return fail('Use horários de 24 horas separados por vírgula, como 08:00, 13:00.');
    if (new Set(slots).size !== slots.length) return fail('Retire o horário repetido.');
  } else {
    if (!valid(a.inicio) || !valid(a.fim) || a.inicio >= a.fim)
      return fail('O início deve ser anterior ao fim no mesmo dia.');
    if (!Number.isInteger(a.intervalo_minutos) || a.intervalo_minutos < 1)
      return fail('Escolha um intervalo válido.');
    const minutes = (s: string) => Number(s.slice(0, 2)) * 60 + Number(s.slice(3));
    for (let i = minutes(a.inicio); i <= minutes(a.fim); i += a.intervalo_minutos)
      slots.push([Math.floor(i / 60), i % 60].map((n) => String(n).padStart(2, '0')).join(':'));
  }
  for (let d = 0; d < 21 && times.length < 3; d++) {
    if (a.dias_iso.includes((d % 7) + 1))
      for (const s of slots) {
        times.push(days[d % 7] + ' · ' + s + (d >= 7 ? ' (+' + Math.floor(d / 7) + ' sem.)' : ''));
        if (times.length === 3) break;
      }
  }
  return fail('');
}
export function compatible(a: Agenda, selected: string[]) {
  return (
    a.modo === 'intervalo' &&
    a.inicio === kit.agenda.inicio &&
    a.fim === kit.agenda.fim &&
    a.intervalo_minutos === kit.agenda.intervalo_minutos &&
    a.dias_iso.slice().sort().join() === kit.agenda.dias_iso.join() &&
    kit.exemplos.every((e) => selected.includes(e.id))
  );
}
