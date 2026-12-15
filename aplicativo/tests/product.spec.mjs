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
   window.pywebview={api:{status:()=>structuredClone(state),request:async(op,data)=>{
    if(op==='pick')state.files=['Vendas.xlsx','Estoque.xlsb','Custos.xlsm'].map((name,i)=>({
      name,path:'Y:\\Exemplos\\'+name,id:'f'+i,group:'Geral',enabled:false,agenda:{mode:'manual',days:[1,2,3,4,5],minutes:30,start:'08:00',end:'18:00',times:'08:00, 13:00'},
      status:['ok','busy','idle'][i],success:i?0:state.now,timeout:600,retry:0
    }))
    if(op==='theme')state.theme=data.value
    if(op==='config'){state.files[0].enabled=true;state.files[0].agenda=data.agenda;state.files[0].due=state.now+500}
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
 await btn('Adicionar planilhas').click()
 await check('lista')
 await btn('Configurar Vendas.xlsx').click()
 await btn('Intervalo').click()
 await p.getByLabel(/Ativar agenda/).check()
 await check('editar')
 await btn('Salvar e ativar').click()
 await btn('Agendamentos').click()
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
})
}
