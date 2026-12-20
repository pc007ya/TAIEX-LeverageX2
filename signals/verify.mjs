import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const load=f=>JSON.parse(readFileSync(new URL('./'+f,import.meta.url),'utf8'));
const {rows,order,waves,full,performance,train,features}=load('snapshot.json');
test('All 76 columns, dates and wave windows agree',()=>{
 const files={},weekly=load('weekly.json');
 assert.equal(new Set(order).size,76);
 let count=0,complete=0,falls=0,hit=0;
 for(const k of order){
  const r=rows[k],x=(files[r.file]??=load(r.file))[k];
  assert.equal(x.at(-1)[0],20261218);
  assert.ok(Number.isFinite(weekly[k]));
  assert.ok(x.every((v,i)=>v.length===10&&v[1]>0&&(!i||v[0]>x[i-1][0])));
  for(const [d,i,,drop,lead] of r.hist){
   assert.equal(String(x[i][0]),d);
   assert.ok(i>=20&&i+10<x.length);
   count++; if(i>=60&&i+60<x.length)complete++;
   if(drop&&d>='20260101'){falls++;if(lead)hit++}
  }
 }
 assert.deepEqual([count,complete,falls,hit],[1224,1139,339,283]);
 assert.equal(count,waves);assert.equal(complete,full)
});
test('Weights, thresholds and research results',()=>{
 for(const model of Object.values(train))for(const k of ['w','mean','std'])assert.equal(model[k].length,features.length);
 const x=performance.find(p=>p[0]===2026&&p[1]==='short'&&p[2]===90);
 assert.equal(x[3],800);assert.ok(+x[5]<0);
 assert.ok(rows['2395'].warn>=90&&rows['2395'].short<90)
});
