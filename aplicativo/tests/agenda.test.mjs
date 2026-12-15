import {test} from 'node:test'
import assert from 'node:assert/strict'
import {schedule} from '../src/agenda.ts'
const a={mode:'interval',minutes:30,days:[1,2,3,4,5],start:'08:00',end:'18:00',times:'08:00, 13:30'}
const now=+new Date(2026,11,14,7,30)/1000
test('Os próximos três horários refletem todos os modos',()=>{
 assert.deepEqual(schedule(a,now).times.map(t=>t.slice(-5)),['08:00','08:30','09:00'])
 assert.equal(schedule({...a,mode:'manual'},now).times.length,0)
 assert.deepEqual(schedule({...a,mode:'fixed'},now).times.map(t=>t.slice(-5)),['08:00','13:30','08:00'])
 assert.ok(schedule({...a,days:[]},now).error)
 assert.ok(schedule({...a,minutes:0},now).error)
 assert.ok(schedule({...a,mode:'fixed',times:'08:00, 08:00'},now).error)
})
