/* Teste isolado do próprio pacote. O canal local existe apenas durante o teste. */
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { createServer } from 'node:net';
import { promises as fs } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import { setTimeout as delay } from 'node:timers/promises';
const exe = path.resolve(process.argv[2] || 'dist/AtualizaPF-Demo.exe');
const temp = await fs.mkdtemp(path.join(tmpdir(), 'PFcheck-'));
async function open(scale, expected, next) {
  const server = createServer();
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  const port = server.address().port;
  await new Promise((r) => server.close(r));
  const child = spawn(exe, [], {
    cwd: path.dirname(exe),
    windowsHide: true,
    env: {
      ...process.env,
      PATH: process.env.SystemRoot + '\\System32;' + process.env.SystemRoot,
      PYTHONHOME: '',
      PYTHONPATH: '',
      LOCALAPPDATA: temp,
      WEBVIEW2_USER_DATA_FOLDER: path.join(temp, 'profile' + scale),
      WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS:
        '--remote-debugging-port=' +
        port +
        ' --remote-debugging-address=127.0.0.1 --disable-background-networking --force-device-scale-factor=' +
        scale,
    },
  });
  let browser;
  try {
    for (let i = 0; i < 85; i++) {
      if (child.exitCode !== null) throw Error('Falha ao iniciar ' + child.exitCode);
      try {
        let response = await fetch('http://127.0.0.1:' + port + '/json/version');
        if (response.ok) {
          browser = await chromium.connectOverCDP((await response.json()).webSocketDebuggerUrl);
          break;
        }
      } catch {}
      await delay(400);
    }
    assert.ok(browser, 'Janela não abriu no prazo');
    const ctx = browser.contexts()[0];
    const p = ctx.pages()[0] || (await ctx.waitForEvent('page', { timeout: 6000 }));
    await ctx.setOffline(true);
    p.setDefaultTimeout(6000);
    const button = (name) => p.getByRole('button', { name, exact: true }).last().click();
    await p.getByRole('heading', { name: 'Automatize sua rotina' }).waitFor();
    console.log(
      scale,
      await p.evaluate(() => [window.innerWidth, window.innerHeight, devicePixelRatio, document.title]),
    );
    assert.equal(await p.getByLabel('Tema', { exact: true }).inputValue(), expected);
    await button('Iniciar demonstração');
    await button('Adicionar exemplos');
    await button('Salvar grupo');
    await button('Configurar agenda');
    assert.equal(await p.locator('.slot').count(), 3);
    await button('Confirmar agenda');
    await button('Simular agora');
    await button('Pausar');
    await p.getByLabel('Tema', { exact: true }).selectOption({ label: next });
    await p.getByText('Simulação pausada').waitFor();
    const timeline = JSON.parse(await fs.readFile('demo/cenario.json','utf8'));
    for (const e of timeline.eventos.slice(1)) {
      await button('Avançar evento');
      if (e.segundo < 32) await p.getByText(e.segundo+' / 32 s',{exact:true}).waitFor();
    }
    await p.getByText('3 planilhas concluídas').waitFor();
    assert.equal(await p.locator('tbody tr').count(), 4);
    assert.equal(await fs.readFile(path.join(temp, 'AtualizaPF-Demo', 'tema.txt'), 'utf8'), next);
    await button('Reiniciar demonstração');
    await p.getByRole('heading', { name: 'Automatize sua rotina' }).waitFor();
    console.log('OK', expected, '->', next);
  } catch (e) {
    console.error(e);
    throw e;
  } finally {
    if (browser) await browser.close().catch(() => {});
    if (child.exitCode === null) {
      // O processo pai do pacote onefile gerencia uma só janela filha deste teste.
      const stop = spawn('python', ['tests/close_window.py', String(child.pid), exe], {
        windowsHide: true,
        stdio: 'inherit',
      });
      await new Promise((r) => stop.once('exit', r));
      for (let i = 0; i < 24 && child.exitCode === null; i++) await delay(250);
      if (child.exitCode === null) throw Error('A janela de teste não fechou. PID ' + child.pid);
    }
  }
}
await open(1, 'Sistema', 'Escuro');
await open(1.25, 'Escuro', 'Grafite');
await open(1.5, 'Grafite', 'Alto contraste');
