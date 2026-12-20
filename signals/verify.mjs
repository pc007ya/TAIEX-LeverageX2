import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const load=f=>JSON.parse(readFileSync(new URL('./'+f,import.meta.url),'utf8'));
const {rows,order,waves,full,performance,train,features}=load('snapshot.json');
test('All 76 stocks, dates and wave windows agree',()=>{
 const files={},weekly=load('weekly.json');
 assert.equal(new Set(order).size,76);
 let count=0,complete=0,falls=0,hit=0;
 for(const k of order){
  const r=rows[k],x=(files[r.file]??=load(r.file))[k];
  assert.equal(x.at(-1)[0],20261218);
  assert.ok(Number.isFinite(weekly[k]));
  assert.ok(x.every((v,i)=>v.length===13&&v[1]>0&&(!i||v[0]>x[i-1][0])));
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
test('V6 exit grid uses the exact costs for 300 year-parameter combinations',()=>{
 const b=load('exit-paths.json'),a=readFileSync(new URL('./exit-sensitivity.csv',import.meta.url),'utf8').trim().split('\n').slice(1);
 assert.equal(a.length,300);assert.equal(Object.keys(b).length,300);
 for(const row of a){
  const [year,tp,sl,h,,n,win,mean]=row.split(',').map(Number);
  const net=b[[tp,sl,h,year].join('-')].map(([g,d])=>g-.3-.2425*(2-g/100)-3*d/365);
  assert.equal(net.length,n);
  assert.ok(Math.abs(net.reduce((x,y)=>x+y,0)/n-mean)<.000006);
  assert.ok(Math.abs(net.filter(v=>v>0).length/n*100-win)<.000006)
 }
});
