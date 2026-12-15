import test from 'node:test';
import assert from 'node:assert/strict';
import {
  kit,
  duration,
  initial,
  update,
  snapshot,
  defaultAgenda,
  preview,
  compatible,
} from '../src/engine.ts';
test('O cenário do kit é reproduzido exatamente uma vez', () => {
  const start = update(initial, 'play', 500);
  for (const [i, e] of kit.eventos.entries()) {
    const s = snapshot(update(start, 'tick', 500 + e.segundo * 1000));
    assert.deepEqual(s.current, e);
    assert.equal(
      s.history.length,
      new Set(kit.eventos.slice(0, i + 1).map((x) => x.id + x.tentativa)).size,
    );
  }
  const s = update(start, 'tick', 32500);
  assert.equal(duration, 32000);
  assert.equal(s.phase, 'done');
  assert.equal(snapshot(s).complete, 3);
  assert.equal(snapshot(s).history.length, 4);
  assert.equal(snapshot(s).pending, 0);
  assert.equal(snapshot(s).history.filter((x) => x.id === 'estoque').length, 2);
  assert.equal(update(s, 'tick', 1e8), s);
});
test('Pausa, avanço, retomada e reinício durante a espera', () => {
  let p = update(initial, 'play', 0);
  p = update(p, 'pause', 8250);
  assert.equal(snapshot(p).current.estado, 'ocupado');
  assert.deepEqual(update(p, 'tick', 30000), p);
  p = update(p, 'next', 40000);
  assert.equal(p.ms, 10000);
  assert.equal(p.phase, 'paused');
  p = update(p, 'play', 45000);
  p = update(p, 'tick', 52000);
  assert.equal(p.ms, 17000);
  p = update(p, 'reset', 52001);
  assert.equal(snapshot(update(p, 'tick', 55000)).history.length, 0);
});
test('Prévia e bloqueio de cenários incompatíveis', () => {
  assert.deepEqual(preview(defaultAgenda).times, ['Seg · 08:00', 'Seg · 08:30', 'Seg · 09:00']);
  assert.equal(
    preview({ ...defaultAgenda, modo: 'fixo', dias_iso: [7] }).times[2],
    'Dom · 08:00 (+1 sem.)',
  );
  assert.ok(preview({ ...defaultAgenda, dias_iso: [] }).error);
  assert.ok(preview({ ...defaultAgenda, fim: '07:00' }).error);
  assert.ok(preview({ ...defaultAgenda, modo: 'fixo', fixos: '25:23' }).error);
  assert.ok(preview({ ...defaultAgenda, modo: 'fixo', fixos: '08:00,08:00' }).error);
  assert.equal(compatible(defaultAgenda, ['vendas']), false);
  assert.equal(
    compatible(
      defaultAgenda,
      kit.exemplos.map((e) => e.id),
    ),
    true,
  );
});
