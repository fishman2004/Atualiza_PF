import {test} from 'node:test';
import assert from 'node:assert/strict';
import {summarize,rate,mean,empty} from '../src/performance.ts';

const event=(n,status)=>({seq:n,end:n*100,name:'Base.xlsx',status});
const data={dates:['30/11','01/12'],rows:[
 {...empty(),day:1,id:'a',ok:2,duration:10,last:event(5,'ok'),issue:null},
 {...empty(),day:1,id:'b',blocked:1,last:event(4,'blocked'),issue:event(4,'blocked')},
 {...empty(),day:0,id:'a',busy:1,duration:2,last:event(1,'busy'),issue:event(1,'busy')}
]};
test('Taxas excluem bloqueios e preservam recuperação e cadastros homônimos',()=>{
 const {total,list,options}=summarize(data,'',null);
 assert.equal(total.blocked,1);
 assert.ok(Math.abs(rate(total)-200/3)<0.0001);
 assert.equal(mean(total),4);
 assert.equal(options.length,2);
 assert.equal(list[0].id,'b');
 assert.equal(list[1].last.status,'ok');
 assert.equal(list[1].issue.status,'busy');
});
test('O dia filtra os indicadores, mantendo a série da planilha',()=>{
 const {daily,total}=summarize(data,'a',1);
 assert.equal(daily[0].busy,1);
 assert.equal(total.busy,0);
 assert.equal(total.blocked,0);
 assert.equal(rate(total),100);
 assert.equal(rate(summarize(data,'b',1).total),null);
 assert.equal(rate(summarize(data,'b',0).total),null);
});
