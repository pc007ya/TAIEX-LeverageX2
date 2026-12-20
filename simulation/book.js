'use strict'
const $=id=>document.getElementById(id)
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const num=n=>n==null?'—':Number(n).toLocaleString('en-US',{maximumFractionDigits:2})
const sign=n=>n==null?'—':(n>0?'+':'')+num(n)
const pct=n=>n==null?'—':(n>0?'+':'')+n.toFixed(2)+'%'
const md=d=>d.slice(5).replace('-','/')
const strategies=[
 ['A','趨勢延續','#1267bb','多方等前一根 5 分 K 收在進場價與當日 VWAP 之上，空方須低於兩者。確認後下一根回測進場價。'],
 ['B','極端反轉','#9c4b13','多方先由 VWAP 下方收回上方，後一根回測守住且收在進場價以上。空方先跌破，再反彈站不回且收低於進場價。下一根才可進場。'],
 ['C','法人與大戶','#08776a','以法人流向和千張持股選股。除 A 的條件外，前一根 5 分 K 收盤做多須高於前收，做空須低於前收。']
]
let ledger,plan,mode='nav',view='all',shown=new Set([0,1,2]),request=0,chartIndex,positions=[]
const file=async f=>{const r=await fetch(f,{cache:'no-store'});if(!r.ok)throw Error(f);return r.json()}
const on=(id,attr,val)=>{for(const b of $(id).querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset[attr]===val))}
function quote(order){
 const [code,name,side,prev,n,entry,t1,t2,stop,reason]=order
 const week=side[0]==='W',long=side[1]==='+',amt=n*entry*1000,q1=Math.ceil(n/2),q2=n-q1
 const calc=out=>Math.round((out-amt)*(long?1:-1)-(out+amt)*.001925-(long?out:amt)*(week?.003:.0015))
 return {code,name,side,prev,n,entry,t1,t2,stop,reason,week,long,amt,q1,q2,profit:calc((q1*t1+q2*(t2??t1))*1000),loss:calc(stop*n*1000)}
}
function renderHistory(){
 const hs=ledger.history
 $('records').innerHTML=[...hs].reverse().map(([d,...vals])=>'<tr><td>'+esc(d)+'</td>'+vals.map(n=>'<td>'+num(n)+'</td>').join('')+'</tr>').join('')
 $('asof').textContent=(hs.length===1?'起始日 ':'最新淨值 ')+hs.at(-1)[0]
 $('chartHint').textContent=hs.length===1?'三套策略起點相同，首筆日結後顯示折線。計畫獲利不列入資產。':'按日結淨值繪製。點選策略名稱可隱藏或顯示，滑動圖表可查日期。'
 $('jump').innerHTML=strategies.map(([k,label,c])=>'<a style="--ink:'+c+'" href="#'+k+'">'+k+' '+label.slice(0,2)+'</a>').join('')
}
function metric(v,i){return v==null?null:mode==='nav'?v:100*(v/ledger.history[0][i+1]-1)}
function legend(){
 const last=ledger.history.at(-1)
 $('legend').innerHTML=strategies.map(([k,label,c],i)=>{
  const v=last[i+1],ret=v==null?null:(v/ledger.history[0][i+1]-1)*100
  return '<button class="key" style="--ink:'+c+'" aria-pressed="'+shown.has(i)+'" data-i="'+i+'"><span>'+k+' '+label+'</span><b>'+ (mode==='nav'?num(v):pct(ret))+'</b><em>'+(mode==='nav'?'累計 '+pct(ret):num(v)+' 元')+'</em></button>'
 }).join('')
}
function readout(j){
 const row=ledger.history[j]
 if(!row)return
 $('readout').innerHTML='<b>'+esc(row[0])+'</b>'+strategies.map(([k,label,c],i)=>shown.has(i)?'<span style="color:'+c+'">'+k+' '+(mode==='nav'?num(row[i+1]):pct(metric(row[i+1],i)))+'</span>':'').join('')
 const line=$('hover')
 if(line){line.setAttribute('x1',positions[j]);line.setAttribute('x2',positions[j])}
}
function chart(){
 const box=$('curve'),w=Math.max(240,box.clientWidth),h=box.clientHeight||200,hs=ledger.history,m=hs.length
 const left=w<530?59:85,right=w-15,top=19,bottom=h-30
 const values=hs.flatMap(r=>[...shown].map(i=>metric(r[i+1],i))).filter(Number.isFinite)
 let lo=Math.min(...values),hi=Math.max(...values),pad=Math.max((hi-lo)*.15,mode==='nav'?1000:.01)
 if(hi===lo)pad=mode==='nav'?100000:1
 hi+=pad;lo-=pad
 const y=v=>bottom-(bottom-top)*(v-lo)/(hi-lo)
 positions=hs.map((r,j)=>left+(right-left)*(m===1?.5:j/(m-1)))
 let svg='<svg viewBox="0 0 '+w+' '+h+'" aria-hidden="true">'
 for(let i=0;i<=4;i++){
  const v=lo+(hi-lo)*i/4,yy=y(v),label=mode==='nav'?num(v/10000)+'萬':num(v)+'%'
  svg+='<text x="'+(left-7)+'" y="'+(yy+4)+'" text-anchor="end">'+label+'</text><path d="M'+left+' '+yy+'H'+right+'" stroke="#dce6ee" stroke-dasharray="4 4"/>'
 }
 const ticks=Math.min(m,Math.max(2,Math.floor((right-left)/78)))
 for(let j=0;j<ticks;j++){
  const idx=ticks===1?0:Math.round(j*(m-1)/(ticks-1))
  svg+='<text x="'+positions[idx]+'" y="'+(h-7)+'" text-anchor="'+(ticks===1?'middle':j===ticks-1?'end':j===0?'start':'middle')+'">'+md(hs[idx][0])+'</text>'
 }
 svg+='<line id="hover" y1="'+top+'" y2="'+bottom+'" stroke="#9bb1bf" stroke-dasharray="3 3"/>'
 strategies.forEach(([k,label,c],i)=>{
  if(!shown.has(i))return
  let path='',dots='',prev=false
  hs.forEach((r,j)=>{
   const v=metric(r[i+1],i)
   if(v==null){prev=false;return}
   path+=(prev?'L':'M')+positions[j]+' '+y(v)+' ';prev=true
   if(m<22||j===m-1)dots+='<circle cx="'+positions[j]+'" cy="'+y(v)+'" r="'+(m===1?10-i*3:4-i*.7)+'" fill="white" stroke="'+c+'" stroke-width="2.3"/>'
  })
  svg+='<path d="'+path+'" stroke="'+c+'" fill="none" stroke-width="2.5" stroke-linejoin="round"/>'+dots
 })
 box.innerHTML=svg+'</svg>'
 box.setAttribute('aria-label','三策略'+(mode==='nav'?'資產淨值':'累計報酬率')+'，共 '+m+' 筆，數據見每日淨值')
 chartIndex=m-1;readout(chartIndex)
}
function orderCard(t,k,old){
 const {code,name,week,long,n,entry,t1,t2,stop,reason,amt,q1,q2,profit,loss}=t
 const settled=ledger.results.find(r=>r.plan===plan.date&&r.strategy===k&&r.code===code)
 const status=!n?'只觀察':settled?settled.status:old?'待核':'待觸發'
 const text=week?'週內':'當沖',deadline=md(week?plan.weekEnd:plan.date)
 const prices=[ [long?'買進':'賣出',entry,n], [long?'停利賣①':'回補①',t1,q1], [long?'停利賣②':'回補②',t2,q2],['停損',stop,n?'餘':0]]
 return '<article><div class="row"><div class="ticker"><strong>'+esc(code)+' '+esc(name)+'</strong><span class="badge '+(!n?'flat':long?'long':'short')+'">'+text+(long?'多':'空')+' '+n+' 張</span></div><span class="status">'+esc(status)+'</span></div>'+
 '<p class="quiet">前收 '+num(t.prev)+'　'+(n?'預計持有至 '+deadline+' 13:20 前後':'不占資金，無持有期')+'</p>'+
 '<div class="prices">'+prices.map(([l,p,q])=>'<div><small>'+l+'</small><b>'+num(p)+'</b><small>'+(q?q+'張':'—')+'</small></div>').join('')+'</div>'+
 '<p>'+esc(reason)+'</p>'+(n?'<details><summary>計畫 '+num(amt/1e4)+' 萬元 · 查看損益試算</summary><p>分批全達標 '+sign(profit)+' 元　全數停損 '+sign(loss)+' 元。已估計費用。</p></details>':'')+
 (settled?'<p class="flag">'+esc(settled.note)+'　已實現 '+sign(settled.net)+' 元</p>':'')+'</article>'
}
function holdings(k){
 const held=ledger.holdings.filter(t=>t.strategy===k)
 return '<div class="holding"><strong>目前持股／空單　'+held.length+' 檔</strong>'+
 (held.length?held.map(t=>'<p><b>'+esc(t.code)+' '+esc(t.name)+' '+esc(t.side)+'</b>　'+num(t.lots)+' 張，均價 '+num(t.entry)+'<br>停利 '+esc(t.target)+'　停損 '+num(t.stop)+'<br>'+esc(t.opened)+' 至 '+esc(t.deadline)+'<br>'+esc(t.reason)+'</p>').join(''):'<p class="quiet">尚無已確認的未平倉部位</p>')+'</div>'
}
function display(){
 const search=$('search').value.trim().toLowerCase(),old=ledger.history.at(-1)[0]>=plan.date
 $('ref').textContent='依 '+plan.reference+' 盤後資料 · '+(old?'歷史計畫':'事前計畫')
 $('outlook').textContent=plan.outlook
 $('books').innerHTML=strategies.map(([k,title,color,guide],i)=>{
  const items=plan[k].map(quote),sum=(a,f)=>a.reduce((v,t)=>v+t[f],0)
  const principal=[...ledger.history].reverse().find(r=>r[0]<plan.date&&Number.isFinite(r[i+1]))[i+1]
  const long=sum(items.filter(t=>t.long),'amt')+(plan.carry?.[k]?.[0]||0),short=sum(items.filter(t=>!t.long),'amt')+(plan.carry?.[k]?.[1]||0)
  const weight=n=>num(n/principal*100)+'%',cash=principal-long-short
  const active=items.filter(t=>t.n>0),results=items.filter(t=>(view==='all'||view==='long'&&t.long||view==='short'&&!t.long)&&(t.code+t.name).toLowerCase().includes(search))
  const pending=ledger.pending.filter(r=>r.strategy===k)
  return '<section class="book" id="'+k+'" style="--ink:'+color+'"><div class="intro"><div class="row"><h3>'+k+'　'+title+'</h3><a class="top" href="#curveTitle">↑ 淨值</a></div>'+
   '<p>'+esc(plan.rules?.[k]||guide)+'</p><div class="total">計畫配置 '+weight(long+short)+'　'+active.length+' 筆 · '+(items.length-active.length)+' 筆觀察</div>'+
   '<div class="split"><i style="width:'+weight(long)+'"></i><i style="width:'+weight(short)+'"></i></div>'+
   '<div class="stats">'+[['做多',long],['做空',short],['現金',cash]].map(([l,v])=>'<div><small>'+l+' '+weight(v)+'</small><b>'+num(v/10000)+'萬</b></div>').join('')+'</div>'+
   '<div class="statNote">本批全達標 '+sign(sum(items,'profit'))+' 元 · 全停損 '+sign(sum(items,'loss'))+' 元</div>'+
   (cash>principal*.5?'<p class="flag">計畫現金超過 50%</p>':'')+'</div>'+holdings(k)+
   pending.map(t=>'<p class="flag">待核　'+esc(t.note)+'</p>').join('')+
   (view==='held'?'':results.length?results.map(t=>orderCard(t,k,old)).join(''):'<p class="empty">沒有符合條件的個股</p>')+'</section>'
 }).join('')
}
async function pick(){
 const turn=++request,day=$('date').value
 $('books').innerHTML='';$('ref').textContent='正在讀取…';$('outlook').textContent='';$('issue').hidden=true
 try{
  const p=await file('plans/'+day+'.json')
  if(turn!==request)return
  if(p.date!==day||!strategies.every(([k])=>Array.isArray(p[k])))throw Error('plan')
  plan=p;display()
 }catch(e){if(turn===request){$('issue').textContent='此日計畫尚未載入，請稍後重新整理。';$('issue').hidden=false;$('ref').textContent='讀取失敗'}}
}
async function init(){
 ledger=await file('ledger.json')
 if(!ledger.history.length||!ledger.plans.length)throw Error('missing')
 $('loaded').hidden=false
 for(const d of [...ledger.plans].reverse())$('date').add(new Option(d,d))
 renderHistory();legend();chart()
 $('curve').onpointermove=$('curve').onclick=e=>{
  const x=e.clientX-$('curve').getBoundingClientRect().left
  chartIndex=positions.reduce((best,v,i)=>Math.abs(v-x)<Math.abs(positions[best]-x)?i:best,0)
  readout(chartIndex)
 }
 $('curve').onpointerleave=()=>readout(positions.length-1)
 $('legend').onclick=e=>{
  const b=e.target.closest('button');if(!b)return
  const i=Number(b.dataset.i)
  if(shown.has(i)){if(shown.size===1)return;shown.delete(i)}else shown.add(i)
  legend();chart()
 }
 $('measure').onclick=e=>{if(e.target.dataset.unit){mode=e.target.dataset.unit;on('measure','unit',mode);legend();chart()}}
 $('view').onclick=e=>{if(e.target.dataset.view){view=e.target.dataset.view;on('view','view',view);$('search').disabled=view==='held';if(plan)display()}}
 $('search').oninput=()=>{if(plan)display()}
 $('date').onchange=pick
 window.addEventListener('resize',chart)
 await pick()
}
init().catch(()=>{$('issue').hidden=false;$('issue').textContent='無法讀取模擬帳，請重新整理。'})
