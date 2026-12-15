/* Teste isolado do próprio pacote. O canal local existe apenas durante o teste. */
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { createServer } from 'node:net';
import { promises as fs } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import { setTimeout as delay } from 'node:timers/promises';
const exe = path.resolve(process.argv[2] || 'dist/AtualizaPF.exe');
const temp = await fs.mkdtemp(path.join(tmpdir(), 'PFcheck-'));
async function open(scale) {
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
    await p.getByText('Vendas.xlsx',{exact:true}).waitFor({timeout:12000})
    const state=()=>p.evaluate(()=>window.pywebview.api.status())
    const s=await state()
    assert.equal(s.files.length,3)
    for(const f of s.files)assert.equal((await fs.realpath(path.dirname(f.path))).toLowerCase(),(await fs.realpath(temp)).toLowerCase())
    console.log('Bandeja',s.tray,'Escala',await p.evaluate(()=>window.devicePixelRatio))
    assert.equal(s.tray,true)
    if(scale===1){
      await button('Configurar Vendas.xlsx')
      await button('Intervalo')
      await p.getByLabel('Grupo',{exact:true}).last().fill('Comercial')
      await p.getByLabel('Criar backup',{exact:false}).check()
      await button('Salvar configuração')
      await p.getByText('Configuração salva.').waitFor()
      assert.equal((await state()).files[0].enabled,false)
      await button('Atualizar Vendas.xlsx')
      await button('Atualizar e salvar')
      for(let i=0;i<100;i++){
        const result=await state()
        if(i%10===0)console.log('Status',result.active?.stage,result.history.length,result.error)
        if(result.history.length===1)break
        await delay(550)
      }
      const updated=await state()
      console.log('Excel',updated.history[0].status,updated.history[0].message)
      assert.equal(updated.history[0].status,'ok')
      assert.equal((await fs.readdir(path.join(temp,'AtualizaPF - Backups'))).length,1)
      await p.getByLabel('Tema',{exact:true}).selectOption('Escuro')
      for(let i=0;i<20&&(await state()).theme!=='Escuro';i++)await delay(200)
    }else{
      assert.equal(s.theme,'Escuro')
      assert.equal(s.files[0].group,'Comercial')
      await button('Histórico')
      await p.locator('main span.badge.ok').waitFor()
    }
    console.log('OK')
  } finally {
    if(browser){
      const p=browser.contexts()[0]?.pages()[0]
      if(p)await p.evaluate(()=>{window.pywebview?.api?.request('exit',{})}).catch(()=>{})
      await browser.close().catch(()=>{})
    }
    for(let i=0;i<40&&child.exitCode===null;i++)await delay(250)
    if(child.exitCode===null){console.error('PID do pacote de teste',child.pid);child.unref();process.exitCode=1}
  }
}
const prepare=spawn(process.argv[3]||'python',['tests/prepare.py',temp],{windowsHide:true,stdio:'inherit'})
assert.equal(await new Promise(r=>prepare.once('exit',r)),0)
await open(1)
await open(1.25)
await open(1.5)
