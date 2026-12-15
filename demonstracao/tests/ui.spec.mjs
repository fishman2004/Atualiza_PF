import { test, expect } from '@playwright/test';
import { AxeBuilder } from '@axe-core/playwright';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
const by = (p, n) => p.getByRole('button', { name: n, exact: true });
const click = (p, n) => by(p, n).click({ timeout: 3500 });
const theme = (p, t) => p.getByLabel('Tema', { exact: true }).selectOption({ label: t });
const go = async (p) => {
  await click(p, 'Iniciar demonstração');
  await click(p, 'Adicionar exemplos');
  await click(p, 'Salvar grupo');
  await click(p, 'Configurar agenda');
  await click(p, 'Confirmar agenda');
  await click(p, 'Simular agora');
};
const screenshot = (p, n) => p.screenshot({ path: 'docs/img/' + n + '.png', animations: 'disabled' });
async function audit(p, label) {
  const issues = await p.evaluate(() =>
    Array.from(
      document.querySelectorAll(
        'button,h1,h2,.guide,.row,.card,.hero,.app,.workspace,.buttons,.days,.schedule,table,main,.headerRight',
      ),
    )
      .filter((e) => e.clientWidth > 0 && e.scrollWidth - e.clientWidth > 2)
      .map((e) => [e.nodeName, e.className, e.scrollWidth - e.clientWidth]),
  );
  expect.soft(issues, label).toEqual([]);
  const collisions = await p.evaluate(() => {
    const box = [...document.querySelectorAll('button,input,select')]
      .filter((e) => e.offsetWidth && (!document.querySelector('dialog[open]') || e.closest('dialog')))
      .map((e) => ({ r: e.getBoundingClientRect(), text: e.innerText || e.nodeName }));
    return box.flatMap(({ r: a, text }, i) =>
      box
        .slice(i + 1)
        .filter(
          ({ r: b }) =>
            a.x < b.right - 1 && b.x < a.right - 1 && a.y < b.bottom - 1 && b.y < a.bottom - 1,
        )
        .map((x) => [text, x.text]),
    );
  });
  expect.soft(collisions, label).toEqual([]);
}
async function axe(page, title) {
  const r = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze();
  const violations = r.violations.map((v) => [
    v.impact,
    v.id,
    v.nodes.map((x) => [x.target, x.failureSummary]),
  ]);
  expect.soft(violations, title).toEqual([]);
}
test.beforeEach(async ({ page: p }) => {
  p.on('pageerror', (e) => {
    throw e;
  });
  p.on('request', (r) => {
    expect(r.url()).toMatch(/^file:/);
  });
  await p.goto(pathToFileURL(resolve('dist/index.html')).href);
});
test('D2 reprodução completa pelo teclado', async ({ page: p }) => {
  async function activate(name) {
    const btn = by(p, name);
    await expect(btn).toBeVisible();
    for (let i = 0; i < 35; i++) {
      if (await btn.evaluate((e) => document.activeElement === e)) {
        await p.keyboard.press('Enter');
        await p.waitForTimeout(100);
        return;
      }
      await p.keyboard.press('Tab');
    }
    throw Error('Foco não alcançou ' + name);
  }
  for (const n of [
    'Iniciar demonstração',
    'Adicionar exemplos',
    'Salvar grupo',
    'Configurar agenda',
    'Confirmar agenda',
    'Simular agora',
  ])
    await activate(n);
  await expect(p.getByText('3 planilhas concluídas')).toBeVisible({ timeout: 35500 });
  await expect(p.locator('tbody tr')).toHaveCount(4);
  await expect(p.locator('.result')).toContainText(
    '4 tentativas · 0 pendências · Próxima rodada teórica às 08:30',
  );
  await p.getByLabel('Filtrar planilha').selectOption('estoque');
  await expect(p.locator('tbody tr')).toHaveCount(2);
  await p.getByLabel('Filtrar situação').selectOption('ocupado');
  await expect(p.locator('tbody tr')).toHaveCount(1);
  await click(p, 'Limpar filtros');
  await expect(p.locator('tbody tr')).toHaveCount(4);
});
test('D3 D4 pausa, navegação e temas', async ({ page: p }) => {
  await go(p);
  await click(p, 'Pausar');
  for (let i = 0; i < 3; i++) await click(p, 'Avançar evento');
  await expect(p.locator('.player')).toContainText('08:07');
  for (const t of ['Escuro', 'Grafite', 'Alto contraste', 'Sistema', 'Claro']) {
    await p.getByLabel('Tema', { exact: true }).focus();
    await theme(p, t);
    await expect(p.getByLabel('Tema', { exact: true })).toBeFocused();
    await expect(p.locator('html')).toHaveAttribute('data-theme', t);
    await expect(p.locator('.player')).toContainText('8 / 32 s');
  }
  await click(p, 'Continuar');
  await click(p, 'Pausar');
  await click(p, 'Reiniciar demonstração');
  await p.getByRole('dialog').getByText('Reiniciar demonstração', { exact: true }).click();
  await expect(by(p, 'Iniciar demonstração')).toBeVisible();
  await click(p, 'Histórico');
  await expect(p.locator('tbody tr')).toHaveCount(0);
  await p.reload();
  await expect(p.getByLabel('Tema', { exact: true })).toHaveValue('Claro');
});
test('exploração livre e validações', async ({ page: p }) => {
  await click(p, 'Explorar por conta própria');
  await click(p, 'Remover Vendas.xlsx do grupo');
  await click(p, 'Configurar agenda');
  await click(p, 'Horários fixos');
  await p.getByLabel('Horários separados por vírgula').fill('14:00, 14:00');
  await expect(p.locator('.error')).toBeVisible();
  await click(p, 'Manual');
  await expect(p.getByText('Sem agenda automática')).toBeVisible();
  await click(p, 'Restaurar exemplo');
  await expect(p.locator('.slot')).toHaveCount(3);
  await click(p, 'Confirmar agenda');
  await expect(by(p, 'Simular agora')).toBeVisible();
});
for (const scale of [1, 1.25, 1.5])
  test('D6 legibilidade ' + scale, async ({ page: p }) => {
    await p.setViewportSize({ width: Math.round(1164 / scale), height: Math.round(751 / scale) });
    await p.evaluate((z) => (document.body.dataset.scale = String(z)), scale);
    const snap = async (id) => {
      if (scale === 1) await screenshot(p, id);
    };
    await audit(p, 'welcome');
    if (scale === 1) {
      await snap('boas-vindas');
      await axe(p, 'welcome');
    }
    await click(p, 'Iniciar demonstração');
    await click(p, 'Adicionar exemplos');
    await audit(p, 'picker');
    if (scale === 1) await axe(p, 'picker');
    await click(p, 'Salvar grupo');
    await audit(p, 'group');
    await snap('inicio-claro');
    await click(p, 'Configurar agenda');
    await audit(p, 'agenda');
    await snap('agenda');
    if (scale === 1) await axe(p, 'agenda');
    await click(p, 'Confirmar agenda');
    await click(p, 'Simular agora');
    await click(p, 'Pausar');
    for (let i = 0; i < 4; i++) await click(p, 'Avançar evento');
    await theme(p, 'Escuro');
    await audit(p, 'fila');
    await snap('fila-escuro');
    if (scale === 1) await axe(p, 'fila');
    for (let i = 0; i < 5; i++) await click(p, 'Avançar evento');
    await theme(p, 'Grafite');
    await audit(p, 'history');
    await snap('historico-grafite');
    if (scale === 1) await axe(p, 'history');
    await theme(p, 'Alto contraste');
    await audit(p, 'contrast');
    await snap('contraste');
    if (scale === 1) await axe(p, 'contrast');
  });
