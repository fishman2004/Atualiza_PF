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
async function open(scale,recover=false) {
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
    if(recover){
      const prompt=spawn(process.argv[3]||'python',['tests/recovery_prompt.py',String(child.pid),exe,temp],{windowsHide:true,stdio:'inherit'})
      assert.equal(await new Promise(r=>prompt.once('exit',r)),0)
    }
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
    assert.equal(s.files.length,4)
    for(const f of s.files)assert.equal((await fs.realpath(path.dirname(f.path))).toLowerCase(),(await fs.realpath(temp)).toLowerCase())
    console.log('Bandeja',s.tray,'Escala',await p.evaluate(()=>window.devicePixelRatio))
    assert.equal(s.tray,true)
    if(recover){
      assert.equal(s.paused,true)
      assert.ok(s.files.every(f=>!f.enabled && f.needs_test))
      assert.equal(s.queue.length,0)
      assert.equal(s.active,null)
      assert.equal(s.history.length,3)
      assert.equal(s.theme,'Escuro')
      assert.equal(s.files[0].requires[0],s.files[1].id)
      const folder=path.join(temp,'AtualizaPF')
      const damaged=(await fs.readdir(folder)).find(n=>n.startsWith('rotinas-anterior-'))
      assert.equal(await fs.readFile(path.join(folder,damaged),'utf8'),'cadastro de teste danificado')
      console.log('Perfil recuperado. Histórico e vínculos preservados, agendas desligadas.')
    }else if(scale===1){
      await button('Configurar Vendas.xlsx')
      await button('Intervalo')
      await p.getByLabel('Grupo',{exact:true}).last().fill('Comercial')
      await p.getByLabel('Criar backup',{exact:false}).check()
      await p.getByText(/Atualizar antes desta planilha/).click()
      await p.getByRole('dialog').getByRole('checkbox',{name:/Estoque.xlsb/}).check()
      await p.getByLabel('Quantas cópias guardar?').selectOption('3')
      await button('Salvar configuração')
      await p.getByText('Configuração salva.').waitFor()
      assert.equal((await state()).files[0].enabled,false)
      await button('Atualizar Vendas.xlsx')
      await button('Atualizar e salvar')
      for(let i=0;i<100;i++){
        const result=await state()
        if(i%10===0)console.log('Status',result.active?.stage,result.history.length,result.error)
        if(result.history.length===2)break
        await delay(550)
      }
      const updated=await state()
      assert.equal(updated.history.length,2)
      assert.equal(updated.history[1].name,'Estoque.xlsb')
      assert.equal(updated.history[1].status,'ok')
      assert.equal(updated.history[0].name,'Vendas.xlsx')
      const versions=await p.evaluate((id)=>window.pywebview.api.versions(id),updated.files[0].id)
      assert.equal(versions.items.length,1)
      console.log('Excel',updated.history[0].status,updated.history[0].message)
      assert.equal(updated.history[0].status,'ok')
      const check=await p.evaluate(ids=>window.pywebview.api.inspect_files(ids),updated.files.map(f=>f.id))
      console.log('Conferência',check.map(r=>r.status))
      assert.deepEqual(check.map(r=>r.status),['same','same','new','new'])
      await button('Planilhas')
      await button('Conferir arquivos')
      await p.getByText(/4 na lista/).waitFor()
      await button('Concluir')
      const original=await fs.readFile(path.join(temp,'Legado.xls'))
      await button('Atualizar Legado.xls')
      await button('Atualizar e salvar')
      for(let i=0;i<100 && (await state()).history.length<3;i++)await delay(500)
      const legacy=(await state()).history[0]
      assert.equal(legacy.name,'Legado.xls')
      assert.equal(legacy.status,'ok',legacy.message)
      assert.ok((await fs.stat(path.join(temp,'Legado.xls'))).size>0)
      const backups=path.join(temp,'AtualizaPF - Backups')
      const archived=(await fs.readdir(backups)).find(n=>n.endsWith('_Legado.xls'))
      assert.ok(archived && original.equals(await fs.readFile(path.join(backups,archived))))
      console.log('XLS salvo e cópia verificada')
      assert.equal((await fs.readdir(backups)).length,2)
      await button('Desempenho')
      await p.getByText('3 de 3 tentativas',{exact:true}).waitFor()
      assert.equal(await p.locator('.perf-sheet').count(),3)
      await p.getByLabel('Período do relatório').selectOption('14')
      await p.locator('.perf-bars button').nth(13).waitFor()
      console.log('Indicadores verificados no pacote')
      await button('Configurações')
      await button('Criar cópia agora')
      await p.getByText(/Última cópia ·/).waitFor()
      assert.ok((await state()).profileCopy>0)
      assert.ok((await fs.stat(path.join(temp,'AtualizaPF','rotinas.recuperacao.sqlite3'))).size>0)
      await button('Importar rotinas')
      await p.getByText('Escolher arquivo JSON').waitFor()
      await button('Cancelar')
      await button('Avisar ao concluir')
      for(let i=0;i<20 && !(await state()).notifySuccess;i++)await delay(200)
      assert.equal((await state()).notifySuccess,true)
      await p.getByLabel('Tema',{exact:true}).selectOption('Escuro')
      for(let i=0;i<20&&(await state()).theme!=='Escuro';i++)await delay(200)
    }else{
      assert.equal(s.theme,'Escuro')
      assert.ok(s.profileCopy>0)
      assert.equal(s.notifySuccess,true)
      assert.equal(s.files[0].group,'Comercial')
      await button('Histórico')
      await p.locator('main span.badge.ok').first().waitFor()
      assert.equal(s.files[0].requires[0],s.files[1].id)
      await button('Desempenho')
      await p.getByText('3 de 3 tentativas',{exact:true}).waitFor()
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
assert.ok(path.basename(temp).startsWith('PFcheck-'))
await fs.writeFile(path.join(temp,'AtualizaPF','rotinas.sqlite3'),'cadastro de teste danificado')
await open(1,true)
