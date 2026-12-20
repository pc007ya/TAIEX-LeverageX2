'use strict';
const $=id=>document.getElementById(id);
const date=d=>String(d).replace(/(....)(..)(..)/,'$1/$2/$3');
const fmt=(v,p=2)=>v==null?'—':Number(v).toFixed(p);
const pct=(v,p=3)=>v==null?'—':(v>0?'+':'')+fmt(v,p)+'%';
const stamp=i=>i===269?'13:30':String(9+Math.floor(i/60)).padStart(2,'0')+':'+String(i%60).padStart(2,'0');
const read=async f=>{let r=await fetch(f,{cache:'no-cache'});if(!r.ok)throw Error(f);return f.endsWith('.csv')?(await r.text()).trim().split(/\r?\n/).slice(1).map(s=>s.split(',')):r.json()};
let db,names,events,event7;
const models={V6:'V6 固定',V6_TP:'V6 分批停利',V6_SPLIT:'V6 雙分批',OPEN:'觸頂收低 · 雙分批',DAY:'＋低於日均價',COST:'＋成本乖離 ≥15%',CHIP_FIXED:'V7 日線 · 固定',CHIP_TP:'V7 日線 · 分批停利',CHIP_SPLIT:'V7 日線 · 雙分批',V7:'V7 分鐘確認'};
function compare7(){
 const yr=$('year').value;
 const get=k=>db.results[k][yr];
 const mode=$('version7').value;
 const set={chip:['CHIP_FIXED','CHIP_TP','CHIP_SPLIT','V7'],steps:['OPEN','DAY','COST','CHIP_SPLIT'],base:['V6','V6_TP','V6_SPLIT']}[mode];
 $('bench').innerHTML=Object.entries(models).filter(([key])=>set.includes(key)).map(([k,label])=>{
  const v=get(k);
  return '<tr class="'+(v.n?'':'missing')+'"><td>'+(mode==='steps'&&k==='CHIP_SPLIT'?'＋籌碼 · 雙分批':label)+'</td>'+(v.n?'<td>'+[v.n,fmt(v.win,1)+'%','<b class="'+(v.mean>0?'teal':'up')+'">'+pct(v.mean)+'</b>',pct(v.gross),fmt(v.cost,3)+'%',pct(v.worst),pct(v.stress),v.days,pct(v.exflat)].join('</td><td>')+'</td>':'<td colspan="9" style="text-align:left">'+(k==='V7'?'候選日缺分鐘線，無法估計':'無成熟交易')+'</td>')+'</tr>'
 }).join('');
 const v=get(mode==='base'?'V6_SPLIT':'CHIP_SPLIT');
 $('delta').textContent=mode==='steps'?'逐列增加日線篩選條件，均採雙分批出場。':v.n?'雙分批按進場日等權後為 '+pct(v.day)+'，共 '+v.days+' 個進場日。':'該區間無成熟樣本。'
}
function chart(){
 const cv=$('chart'),ctx=cv.getContext('2d'),w=cv.clientWidth,h=cv.clientHeight,s=window.devicePixelRatio||1;
 cv.width=w*s;cv.height=h*s;ctx.scale(s,s);
 const q=event7.plot,lo=Math.min(-1,Math.floor(Math.min(...q.flatMap(r=>r.slice(1))))),x=t=>43+t*(w-65)/269,y=v=>14+(h-42)*v/lo;
 const line=(pts,color,width=1)=>{ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();pts.forEach(([i,j])=>ctx.lineTo(i,j));ctx.stroke()};
 ctx.fillStyle='#49677a';ctx.font='12px system-ui';ctx.textAlign='right';
 for(let i=0;i<=4;i++){const v=lo*i/4;line([[43,y(v)],[w-22,y(v)]],'#dce7ec');ctx.fillText(+v.toFixed(1)+'%',39,y(v)+4)}
 ctx.textAlign='center';
 for(const t of (w<500?[0,90,180,269]:[0,60,120,180,240,269]))ctx.fillText(stamp(t),x(t),h-6);
 const [i,c,v]=q[+$('range').value];
 line([[x(i),10],[x(i),h-25]],'#869aaf');
 for(const [j,color] of [[1,'#00776e'],[2,'#be6220']]){
  line(q.map(r=>[x(r[0]),y(r[j])]),color,2);
  ctx.fillStyle=color;ctx.beginPath();ctx.arc(x(i),y(j===1?c:v),3.6,0,2*Math.PI);ctx.fill()
 }
 const price=n=>fmt(event7.limit*(1+n/100));
 $('point').textContent=stamp(i)+'　收 '+price(c)+'　VWAP 約 '+price(v)+'　距漲停 '+pct(c,2)
}
function replay(){
 const a=event7=events[+$('case').value];
 $('path').innerHTML=['觸漲停','整根漲停','開板','跌破均價','反彈未過','再下跌','首次失效'].map((s,j)=>'<div>'+s+'<b>'+([a.hit,a.hold,a.firstOpen,a.everCross||a.firstCross,a.everTest,a.ever,a.invalid][j]||'—')+'</b></div>').join('');
 $('ticker').textContent=a.k+' '+names[a.k].name+'　漲停 '+a.limit+' 元';
 $('range').max=a.plot.length-1;
 const focus=a.plot.findIndex(r=>stamp(r[0])===(a.ever||a.firstCross||a.firstOpen||a.hit));
 $('range').value=focus<0?a.plot.length-1:focus;
 $('info').textContent=(a.ok&&a.proxy?'V7 收盤確認':a.ok?'盤中條件成立，日線篩選未通過':a.invalid?'盤中曾反彈失敗，其後訊號失效':!a.firstOpen?'未確認整根漲停後開板':'未確認反彈失敗')+'。收盤 '+a.close+' 元'+(a.close===a.limit?'（收漲停）':'')+'，整日均價 '+fmt(a.dayVW)+' 元，60 日成本 '+fmt(a.cost60)+'，乖離 '+pct(a.dev60,2)+'。';
 $('desk').textContent='籌碼 '+(a.chip??'—')+' / 4　外資＋投信 '+fmt(a.foreignTrust5,0)+' 張　融資變動 '+fmt(a.margin5,0)+' 張　借賣變動 '+fmt(a.sold5)+' 張　千張四週差 '+fmt(a.big4)+' 百分點';
 chart()
}
function forward(p){
 const rows=Object.values(p.rows),log=p.v7log||[],done=log.filter(z=>z.status==='DONE');
 $('forward7').textContent=date(p.cut)+'　分鐘線 '+rows.filter(r=>r.minute7).length+'/76 檔，日線候選 '+rows.filter(r=>r.proxy7).length+' 檔，收盤確認 '+rows.filter(r=>r.v7).length+' 檔。前瞻已平倉 '+done.length+' 筆'+(done.length?'，平均淨利 '+pct(done.reduce((s,z)=>s+z.net,0)/done.length):'')+'。僅模擬，不下單。';
 if(p.v7coverage){
  const [days,checked,hits]=p.v7coverage;
  $('forward7').textContent+=' 截止日後累計 '+days+' 個交易日，已驗證 '+checked+' 個股日，觸漲停 '+hits+' 個股日。'
 }
 $('ledger').replaceChildren();
 for(const z of log.slice(-20).reverse()){
  const el=document.createElement('p');
  el.textContent=[date(z.signal),z.k,names[z.k]?.name,({WAIT:'等開盤',OPEN:'持有中',NO_FILL:'未成交',REVIEW:'一價日待確認',DONE:'已平倉'})[z.status],pct(z.net)].join('　');
  $('ledger').append(el)
 }
 const latest=Object.entries(p.rows).filter(([k,r])=>r.minute7?.plot&&p.cut>'20261218').map(([k,r])=>({k,date:p.cut,limit:r.cap7,close:r.c,dayVW:r.dayVW,cost60:r.cost60,dev60:r.dev60,chip:r.chips7,proxy:r.proxy7,margin5:r.mg,sold5:r.sold,big4:r.big7,foreignTrust5:r.f!=null&&r.t5!=null?r.f+r.t5:null,...r.minute7}));
 const prev=event7;
 events=[...latest,...db.events];
 $('case').replaceChildren(...events.map((r,i)=>new Option(date(r.date)+'　'+r.k+' '+names[r.k].name+(r.ever?' · 反彈失敗':''),i)));
 $('case').value=Math.max(0,events.findIndex(r=>prev?r.k===prev.k&&r.date===prev.date:r.k===(new URLSearchParams(location.search).get('k')||'2049')));
 replay()
}
async function run(){
 const [study,snap,p,cov,missing]=await Promise.all(['v7-study.json','snapshot.json','current.json','v7-coverage.csv','v7-missing.csv'].map(read));
 db=study;names=snap.rows;
 $('scope7').textContent='三年日線共 '+db.touch.toLocaleString()+' 個觸漲停股日，其中 '+db.events.length+' 個可回放。'+db.fullBars.toLocaleString()+' 個分鐘格中有 '+db.tradedBars.toLocaleString()+' 格有成交。缺少 '+(db.total-db.verified).toLocaleString()+' 個股日的完整分鐘線。通過日線篩選的 '+db.proxy+' 個股日全待補，雙分批排除同股持倉重疊後可模擬 45 筆。';
 $('gaps').innerHTML=cov.map(([k,d,m,t,v])=>'<tr><td>'+k+' '+names[k].name+'</td><td>'+[d,m,d-m,v+' / '+t,missing.filter(r=>r[0]===k).map(r=>date(r[1])).join('、')||'—'].join('</td><td>')+'</td></tr>').join('');
 $('case').onchange=replay;$('year').onchange=$('version7').onchange=compare7;$('range').oninput=chart;
 $('chart').onpointermove=$('chart').onclick=e=>{
  const c=$('chart'),t=(e.clientX-c.getBoundingClientRect().left-43)*269/(c.clientWidth-65),arr=event7.plot;
  $('range').value=arr.reduce((a,b,i)=>Math.abs(b[0]-t)<Math.abs(arr[a][0]-t)?i:a,0);chart()
 };
 compare7();forward(p);window.addEventListener('resize',chart);
 if(location.hostname==='pc007ya.github.io'){
  try{const live=await read('https://raw.githubusercontent.com/pc007ya/TAIEX-LeverageX2/main/signals/current.json');
   if(live.cut>=p.cut&&live.v7log&&snap.order.every(k=>live.rows[k]))forward(live)
  }catch{$('forward7').textContent+=' 無法核對最新檔，顯示站內備份。'}
 }
}
run().catch(e=>{$('status7').textContent='讀取研究資料失敗，請重新整理。';console.error(e)});
