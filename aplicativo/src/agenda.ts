export interface Agenda {
  mode: 'interval' | 'manual' | 'fixed';
  days: number[];
  start: string;
  end: string;
  minutes: number;
  times: string;
}
export const days = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb', 'Dom'];
export function schedule(a: Agenda, now: number): { error: string; times: string[] } {
  const fail = (error = '') => ({ error, times: [] });
  if (a.mode === 'manual') return fail();
  const valid = (t: string) => /^([01][0-9]|2[0-3]):[0-5][0-9]$/.test(t);
  if (!a.days.length) return fail('Marque pelo menos um dia.');
  const m = (t: string) => Number(t.slice(0, 2)) * 60 + Number(t.slice(-2));
  let slots: number[] = [];
  if (a.mode === 'interval') {
    if (
      !valid(a.start) ||
      !valid(a.end) ||
      a.start >= a.end ||
      !Number.isInteger(a.minutes) ||
      a.minutes < 1 ||
      a.minutes > 1440
    )
      return fail('Confira o intervalo e escolha um fim depois do início.');
    for (let t = m(a.start); t <= m(a.end); t += a.minutes) slots.push(t);
  } else {
    const times = a.times.split(',').map((t) => t.trim());
    if (!times.every(valid)) return fail('Use horários como 08:30, 15:00.');
    if (new Set(times).size !== times.length) return fail('Remova o horário repetido.');
    slots = times.sort().map(m);
  }
  const times: string[] = [];
  const base = new Date(now * 1000);
  for (let i = 0; i < 23 && times.length < 3; i++) {
    let d = new Date(base);
    d.setDate(base.getDate() + i);
    if (!a.days.includes(d.getDay() || 7)) continue;
    for (const t of slots) {
      d.setHours(Math.floor(t / 60), t % 60, 0, 0);
      if (d > base) times.push(format(d.getTime() / 1000));
      if (times.length === 3) break;
    }
  }
  return { error: '', times };
}
export function format(t: number) {
  return t
    ? new Date(t * 1000).toLocaleString('pt-BR', {
        day: '2-digit',
        month: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      })
    : '—';
}
export function desc(a: Agenda): string {
  if (a.mode === 'manual') return 'Manual';
  const list = a.days
    .slice()
    .sort()
    .map((i) => days[i - 1])
    .join(', ');
  return (
    list +
    ' · ' +
    (a.mode === 'interval' ? a.start + ' – ' + a.end + ' / ' + a.minutes + ' min' : a.times)
  );
}
