export type Outcome = 'ok' | 'busy' | 'review' | 'blocked';
export type EventInfo = {
  seq: number;
  name: string;
  path: string;
  end: number;
  status: Outcome;
  stage: string;
  message: string;
};
export type Totals = Record<Outcome, number> & { duration: number; retries: number };
export type Stats = Totals & { id: string; last: EventInfo; issue: EventInfo | null };
export type Report = { dates: string[]; rows: (Stats & { day: number })[]; revision: number };
export const empty = (): Totals => ({ ok: 0, busy: 0, review: 0, blocked: 0, duration: 0, retries: 0 });
export const attempts = (t: Totals) => t.ok + t.busy + t.review;
export const missed = (t: Totals) => t.busy + t.review + t.blocked;
export const mean = (t: Totals) => (attempts(t) ? t.duration / attempts(t) : 0);
export const rate = (t: Totals) => (attempts(t) ? (100 * t.ok) / attempts(t) : null);

function add(total: Totals, row: Totals) {
  for (const field of ['ok', 'busy', 'review', 'blocked', 'duration', 'retries'] as const)
    total[field] += row[field];
}

function later(a: EventInfo | null, b: EventInfo | null) {
  if (!a) return b;
  if (!b) return a;
  return a.end > b.end || (a.end === b.end && a.seq > b.seq) ? a : b;
}

export function summarize(report: Report, file: string, day: number | null) {
  const daily = report.dates.map(empty);
  const total = empty();
  const byId = new Map<string, Stats>();
  const options = new Map<string, EventInfo>();
  for (const row of report.rows) {
    options.set(row.id, later(options.get(row.id) || null, row.last)!);
    if (file && file !== row.id) continue;
    add(daily[row.day], row);
    if (day !== null && day !== row.day) continue;
    add(total, row);
    const group = byId.get(row.id) || { ...empty(), id: row.id, last: row.last, issue: null };
    add(group, row);
    group.last = later(group.last, row.last)!;
    group.issue = later(group.issue, row.issue);
    byId.set(row.id, group);
  }
  const list = [...byId.values()].sort(
    (a, b) =>
      Number(a.last.status === 'ok') - Number(b.last.status === 'ok') ||
      missed(b) - missed(a) ||
      b.last.end - a.last.end ||
      a.last.name.localeCompare(b.last.name, 'pt-BR'),
  );
  return {
    daily,
    total,
    list,
    options: [...options].sort((a, b) => a[1].name.localeCompare(b[1].name, 'pt-BR')),
  };
}
