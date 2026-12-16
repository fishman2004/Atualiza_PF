import {test,expect} from '@playwright/test'
import {AxeBuilder} from '@axe-core/playwright'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
import {mkdirSync} from 'node:fs'
mkdirSync('captures',{recursive:true})
for(const width of [1204,950,775]){
test('Cadastro e acompanhamento '+width,async({page:p})=>{
 p.setDefaultTimeout(5000)
 const btn=n=>p.getByRole('button',{name:n,exact:true}).last()
 await p.setViewportSize({width,height:Math.round(width*.67)})
 await p.addInitScript(()=>{
   const state={theme:'Sistema',files:[],active:null,queue:[],now:1797335000,paused:false,hold:false,history:[],notify:true,tray:true,startup:false}
   window.pywebview={api:{status:()=>structuredClone(state),
    pick_source:async()=> 'C:/Exemplos/Comercial/Pedidos.csv',
    preview_routines:async()=>({token:'arquivo',items:[
      {path:'C:/Exemplos/Comercial/Vendas.xlsx',group:'Comercial',skip:true},
      {path:'C:/Exemplos/Financeiro/Receitas.xlsx',group:'Financeiro',watch:'C:/Exemplos/Financeiro/Valores.csv',linked:1,backup:true,skip:false}
    ]}),
    performance:async days=>{
      const dates=Array.from({length:days},(_,i)=>new Date(2026,11,15-days+1+i).toLocaleDateString('pt-BR',{day:'2-digit',month:'2-digit'}))
      const rows=[]
      for(let day=0;day<days;day++){
        state.files.forEach((f,j)=>{
          const lastDay=day===days-1
          const busy=Number(j===0 && day%2===1)
          const review=Number(lastDay && j===1)
          const blocked=Number(lastDay && j===2)
          const ok=(day*3+j*5)%9+1
          const end=+new Date(2026,11,15-days+1+day,10+j)/1000
          const event=(status,t)=>({name:f.name,path:f.path,seq:day*5+j,status,end:t,
            stage:blocked?'Dependência':'Consultas 1/2',message:blocked?'A planilha Estoque.xlsb precisa de atenção.':'Falha de consulta. Confira as fontes e as credenciais no Excel.'})
          const last=event(review?'review':blocked?'blocked':'ok',end)
          rows.push({id:f.id,day,busy,ok,review,blocked,duration:(ok+review+busy)*(18+j*14),retries:busy,last,
            issue:review||blocked?last:busy?event('busy',end-300):null})
        })
      }
      return {dates,rows}
    },
    inspect_files:async ids=>state.files.filter(f=>ids.includes(f.id)).map((f,i)=>({id:f.id,path:f.path,status:['missing','changed','same'][i]})),
    locate:async()=>({token:'teste',path:'C:/Exemplos/Comercial/Vendas.xlsx'}),
    request:async(op,data)=>{
    if(op==='relocate' && data.token==='teste')state.files[0].path='C:/Exemplos/Comercial/Vendas.xlsx'
    if(op==='pick')state.files=['Vendas.xlsx','Estoque.xlsb','Custos.xlsm'].map((name,i)=>({
      name,path:'Y:\\Exemplos\\'+name,id:'f'+i,group:'Geral',enabled:false,agenda:{mode:'manual',days:[1,2,3,4,5],minutes:30,start:'08:00',end:'18:00',times:'08:00, 13:00'},
      status:['ok','busy','idle'][i],success:i?0:state.now,timeout:600,retry:0,requires:[],keep:0
    }))
    if(op==='theme')state.theme=data.value
    if(op==='config'){state.files[0].watch=data.watch;state.files[0].enabled=true;state.files[0].agenda=data.agenda;state.files[0].due=state.now+500}
    if(op==='notifySuccess')state.notifySuccess=data.value
    if(op==='copyProfile')state.profileCopy=state.now
    if(op==='importRoutines' && data.token==='arquivo')state.interrupted=['f2']
    if(op==='dismiss'){state.interrupted=[];state.active=null}
    if(op==='run'){state.active={id:'f0',source:'Manual',stage:'Consultas 1/2',attempt:1,start:state.now-2}}
    return {ok:true}
   }}}
 })
 await p.goto(pathToFileURL(resolve('dist/index.html')).href)
 async function check(tag){
   await p.waitForTimeout(120)
   if(width===1204||width===775)await p.screenshot({path:'captures/'+tag+width+'.png'})
   const violations=await p.evaluate(()=>[...document.querySelectorAll('main,header,.wrap,.row,.modal,.hero,.tablebox,.buttons,aside')].filter(el=>el.scrollWidth>el.clientWidth+3).map(e=>[e.className,e.scrollWidth-e.clientWidth]))
   expect.soft(violations,tag).toEqual([])
   if(width===1204){
    const report=await new AxeBuilder({page:p}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()
    expect.soft(report.violations.map(v=>[v.id,v.nodes.map(n=>n.target)]),tag).toEqual([])
   }
 }
 await btn('Adicionar planilhas').waitFor()
 await check('inicio')
 await btn('Desempenho').click()
 await p.getByText('Sem resultados neste período').waitFor()
 await btn('Planilhas').click()
 await btn('Adicionar planilhas').click()
 await check('lista')
 await btn('Desempenho').click()
 await p.getByText('Atividade diária').waitFor()
 await check('desempenho')
 await p.locator('.perf-sheet summary').filter({hasText:'Estoque.xlsb'}).focus()
 await p.keyboard.press('Enter')
 await p.getByText(/Abra a consulta no Excel/).waitFor()
 await p.getByText(/Abra a consulta no Excel/).scrollIntoViewIfNeeded()
 await check('diagnostico')
 await p.locator('.perf-sheet[open]').getByRole('button',{name:'Ver cadastro atual'}).click()
 await p.getByRole('dialog').getByText('Detalhes da planilha').waitFor()
 await p.keyboard.press('Escape')
 await p.getByLabel('Planilha do relatório').selectOption('f0')
 await expect(p.locator('.perf-sheet')).toHaveCount(1)
 await p.locator('.perf-bars button').first().click()
 await btn('Ver período completo').click()
 await p.getByLabel('Período do relatório').selectOption('30')
 await expect(p.locator('.perf-bars button')).toHaveCount(30)
 await p.getByLabel('Exibir diagnósticos').selectOption('slow')
 await p.getByLabel('Tema',{exact:true}).selectOption('Escuro')
 await check('mes')
 expect(await p.locator('.perf-bars').evaluate(el=>el.scrollWidth-el.clientWidth)).toBeLessThanOrEqual(1)
 for(const t of ['Grafite','Alto contraste','Claro']){
   await p.getByLabel('Tema',{exact:true}).selectOption(t)
   await expect(p.locator('html')).toHaveAttribute('data-theme',t)
   await check('desempenho-'+t.replace(' ','-'))
 }
 await p.getByLabel('Tema',{exact:true}).selectOption('Sistema')
 await btn('Planilhas').click()
 await btn('Conferir arquivos').focus()
 await p.keyboard.press('Enter')
 await p.getByText('Caminho não encontrado').waitFor()
 await check('conferencia')
 await p.keyboard.press('Tab')
 await p.keyboard.press('Enter')
 await btn('Localizar planilha').click()
 await expect(btn('Confirmar caminho')).toBeDisabled()
 await btn('Escolher arquivo').click()
 await check('localizar')
 await btn('Confirmar caminho').click()
 await expect(p.locator('.filebtn').first()).toContainText('Comercial/')
 await btn('Configurar Vendas.xlsx').click()
 await btn('Intervalo').click()
 await p.getByText(/Monitorar fonte/).click()
 await btn('Escolher fonte').click()
 await btn('Trocar fonte').waitFor()
 await p.locator('.source-choice').evaluate(el=>el.scrollIntoView({block:'center'}))
 await check('monitoramento')
 await p.getByText(/Monitorar fonte/).click()
 await p.getByText(/Atualizar antes desta planilha/).click()
 await p.getByRole('dialog').getByRole('checkbox',{name:/Estoque.xlsb/}).check()
 await p.getByLabel(/Criar backup/).check()
 await p.getByLabel('Quantas cópias guardar?').selectOption('5')
 await check('origens')
 await p.getByText(/Atualizar antes desta planilha/).click()
 await p.getByLabel(/Ativar agenda/).check()
 await check('editar')
 await btn('Salvar e ativar').click()
 await btn('Agendamentos').click()
 await expect(p.getByText('Monitora fonte')).toBeVisible()
 await check('agenda')
 await btn('Planilhas').click()
 await btn('Atualizar Vendas.xlsx').click()
 await btn('Atualizar e salvar').click()
 await p.getByLabel('Tema',{exact:true}).selectOption('Escuro')
 await check('fila')
 await btn('Histórico').click()
 await check('historico')
 await btn('Configurações').click()
 for(const t of ['Claro','Escuro','Grafite','Alto contraste','Sistema']){
  await p.getByLabel('Tema',{exact:true}).selectOption(t)
  await expect(p.locator('html')).toHaveAttribute('data-theme',t)
 }
 await check('preferencias')
 await expect(btn('Criar cópia agora')).toBeDisabled()
 await btn('Avisar ao concluir').click()
 await expect(btn('Avisar ao concluir')).toHaveAttribute('aria-pressed','true')
 await btn('Exportar rotinas').click()
 await btn('Escolher destino').waitFor()
 await p.keyboard.press('Escape')
 await btn('Importar rotinas').click()
 await btn('Escolher arquivo JSON').click()
 await expect(p.getByText(/1 para adicionar/)).toBeVisible()
 await check('transferencia')
 await btn('Importar 1 rotina').click()
 await btn('Planilhas').click()
 await check('interrupcao')
 await btn('Dispensar aviso sem reativar').click()
 await expect(p.getByText(/Fila interrompida/)).toHaveCount(0)
 await btn('Configurações').click()
 await btn('Criar cópia agora').focus()
 await p.keyboard.press('Enter')
 await expect(p.getByText(/Última cópia ·/)).toBeVisible()
 for(const t of ['Sistema','Escuro','Grafite','Alto contraste','Claro']){
   await p.getByLabel('Tema',{exact:true}).selectOption(t)
   await p.locator('.profile-copy').evaluate(el=>el.scrollIntoView({block:'center'}))
   await check(t==='Claro'?'cadastro':'cadastro-'+t)
 }
})
}
