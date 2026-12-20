import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import vm from 'node:vm'
const read=f=>readFileSync(new URL(f,import.meta.url),'utf8')
const ledger=JSON.parse(read('ledger.json'))
assert.deepEqual(ledger.history[0],['2026-12-20',10000000,10000000,10000000])
for(const [i,[date,...nav]] of ledger.history.entries()){
 assert.equal(nav.length,3)
 assert(!i || date>ledger.history[i-1][0])
 assert(nav.every(n=>n===null||Number.isFinite(n)))
}
const els={}
const document={getElementById:k=>els[k]??={setAttribute(){},clientWidth:345,clientHeight:180,innerHTML:'',value:''}}
const api=vm.runInNewContext(read('book.js').split('init().catch')[0]+'\n;({quote,chart,set:(l,p)=>{ledger=l;plan=p;display()}})',{document})
for(const [i,day] of ledger.plans.entries()){
 assert(!i||ledger.plans[i-1]<day)
 const p=JSON.parse(read('plans/'+day+'.json'))
 assert.equal(p.date,day)
 assert(p.reference<day && p.weekEnd>=day)
 for(const [idx,k] of ['A','B','C'].entries()){
  const picks=p[k].map(api.quote)
  assert.equal(new Set(picks.map(r=>r.code)).size,picks.length)
  const base=ledger.history.filter(r=>r[0]<day&&Number.isFinite(r[idx+1])).at(-1)[idx+1]
  for(const r of picks){
   assert(/^\d{4}$/.test(r.code)&&r.reason&&r.name)
   assert(Number.isInteger(r.n)&&r.n>=0&&r.amt<=base*.15)
   assert(/^[DW][+-]$/.test(r.side))
   if(!r.n)continue
   assert(r.profit>0&&r.loss<0)
   assert(r.long?r.t1>r.entry&&r.entry>r.stop:r.t1<r.entry&&r.entry<r.stop)
   if(r.n>1)assert(r.long?r.t2>r.t1:r.t2<r.t1)
  }
  const total=f=>picks.reduce((v,t)=>v+t[f],0)
  const used=total('amt')+(p.carry?.[k]||[]).reduce((a,b)=>a+b,0)
  assert(used<=base)
  if(!i){
   assert(used>=base*.5)
   assert.equal(picks.length,10)
   assert.equal(picks.filter(t=>t.long).length,5)
   assert.equal(total('amt'),[7541500,6103000,7260800][idx])
   assert.equal(total('profit'),[264467,229207,250086][idx])
   assert.equal(total('loss'),[-196015,-167089,-193422][idx])
  }
 }
 api.set(ledger,p);api.chart()
 assert(!/NaN|undefined/.test(els.books.innerHTML+els.curve.innerHTML))
}
console.log('OK',ledger.plans.length,'plan dates',ledger.history.length,'NAV dates')
// Exercise the multi-day line paths in memory only.
const sample={...ledger,history:[ledger.history[0],['2026-12-21',10000100,9999900,10000000],['2026-12-22',10000200,9999800,10000300]]}
api.set(sample,JSON.parse(read('plans/2026-12-21.json')));api.chart()
assert.equal((els.curve.innerHTML.match(/<path d="M[^"]+L[^"]+L/g)||[]).length,3)
assert(!els.curve.innerHTML.includes('NaN'))
