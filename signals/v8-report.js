'use strict';
const $=id=>document.getElementById(id),val=id=>$(id).value,put=(id,t)=>$(id).textContent=t;
const fmt=(n,p=2)=>n==null?'—':Number(n).toLocaleString('en-US',{minimumFractionDigits:p,maximumFractionDigits:p});
const pct=(v,p=3)=>v==null?'—':(v>0?'+':'')+fmt(v,p)+'%';
const date=d=>d?String(d).replace(/(....)(..)(..)/,'$1/$2/$3'):'—';
const labels=Object.fromEntries(Array.from($('strategy').options,o=>[o.value,o.text]));
const cache={},models=Object.keys(labels),costLabels=['收盤','當日均價','5 日','20 日','60 日','錨定均價'],colors=['#163548','#9ba9b5','#048679','#2567bf','#934eb3','#d17723'],hidden=new Set();
let db,live,names,lines=[],filtered=[],trades=[],rev=0,chartVer=0,focus=0;
async function get(file){
 if(!cache[file])cache[file]=fetch(file,file.endsWith("current.json")?{cache:"no-store"}:{}).then(r=>{if(!r.ok)throw Error(file);return file.endsWith('.csv')?r.text():r.json()});
 return cache[file]
}
function csvRows(body){
 const [keys,...rows]=body.trim().split(/\r?\n/).map(r=>r.split(','));
 return rows.map(a=>Object.fromEntries(keys.map((k,i)=>[k,['model','date','entry','exit','exit1','exit2','why1','why2','k','flat'].includes(k)?a[i]:Number(a[i])])))
}
const avg=a=>a.reduce((s,n)=>s+n,0)/a.length;
function summary(rows){
 if(!rows.length)return null;
 const byDay=new Map(),net=rows.map(r=>r[val('fees')]);
 rows.forEach((r,i)=>{if(!byDay.has(r.entry))byDay.set(r.entry,[]);byDay.get(r.entry).push(net[i])});
 const gross=avg(rows.map(r=>r.gross));
 return {n:rows.length,win:100*net.filter(x=>x>0).length/net.length,mean:avg(net),gross,cost:gross-avg(net),worst:Math.min(...net),days:byDay.size,day:avg([...byDay.values()].map(avg))}
}
function showLive(){
 const k=val('pick'),r=live.rows[k],m=val('strategy');
 const pass={base:r.watch,probe:r.proxy7,daily8:r.daily8,weak8:r.daily8&&live.breadth<50,tf15:r.daily8&&r.ok15,both:r.v8};
 const missing=r.halt||(m.startsWith('base')?r.watch==null:m==='probe'?r.chips7==null||r.cost60==null:r.score8==null||(['tf15','both'].includes(m)&&r.daily8&&(r.ok15==null||m==='both'&&r.ok5==null)));
 put('company',k+' '+names[k].name);
 put('chipTitle',date(live.cut)+'　近五日籌碼');
 $('chipBody').innerHTML=[['sold','借券賣出'],['mg','融資'],['loan5','借券'],['f','外資'],['t5','投信']].map(([key,label])=>{
  const amount=r[key],n=r[key+'Pct'],flow=key==='f'||key==='t5';
  const lots=amount==null?'—':(amount>0?'+':'')+amount.toLocaleString('en-US',{maximumFractionDigits:2});
  const rate='<span class="'+(n>0?'up':n<0?'dn':'dim')+'">'+pct(n,n&&Math.abs(n)<.005?4:2)+'</span>';
  return '<tr><td>'+label+'</td><td>'+lots+'</td><td>'+(flow?'—':rate)+'</td><td>'+(flow?rate:'—')+'</td></tr>'
 }).join('');
 put('nowCosts','最新收盤 '+fmt(r.c)+'　當日 '+fmt(r.vw1)+'　5 日 '+fmt(r.vw5)+'　20 日 '+fmt(r.vw20)+'　60 日 '+fmt(r.vw60x)+'　錨定 '+fmt(r.anchorVW)+'　60 日乖離 '+pct(r.dev8,2));
 const log=(m==='both'?live.v8log:m==='daily8'?live.daily8log:null);
 const done=log?.filter(z=>z.status==='DONE')||[];
 put('live',date(live.cut)+'　'+labels[m]+'　'+(missing?'缺資料':pass[m]?'符合條件':'未達條件')+(m==='base'||m==='probe'?'':'　日線 '+(r.score8??'—')+'/80　籌碼 '+(r.chip8??'—')+'/30')+(log?'　全體前瞻已平倉 '+done.length+' 筆'+(done.length?'（標準雙分批 '+pct(avg(done.map(x=>x.net)))+'）':''):''));
}
function paint(){
 if(!lines.length)return;
 const cv=$('plot8'),w=cv.clientWidth,h=cv.clientHeight,ctx=cv.getContext('2d'),s=window.devicePixelRatio||1;
 cv.width=w*s;cv.height=h*s;ctx.scale(s,s);
 const span=Math.min(+val('span'),lines.length),end=Math.min(lines.length,Math.max(span,focus+Math.ceil(span*.25))),start=end-span;
 const part=lines.slice(start,end),q=lines[focus],m=models.indexOf(val('strategy'))+10;
 const values=part.flatMap(r=>r.slice(1,7).filter((v,i)=>!hidden.has(i)&&v!=null));
 const low=Math.min(...values),high=Math.max(...values),gap=Math.max(1,(high-low)*.07),floor=low-gap,ceil=high+gap;
 const x=i=>54+i*(w-76)/Math.max(1,span-1),y=v=>14+(ceil-v)*(h-44)/(ceil-floor);
 function line(a,b,c,d,color){ctx.strokeStyle=color;ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(a,b);ctx.lineTo(c,d);ctx.stroke()}
 ctx.font='11px system-ui';ctx.fillStyle='#48677b';ctx.textAlign='right';
 for(let i=0;i<=4;i++){const v=floor+i*(ceil-floor)/4;line(54,y(v),w-22,y(v),'#dce7ed');ctx.fillText(fmt(v,high<100?1:0),49,y(v)+4)}
 ctx.textAlign='center';
 const ticks=w>600?6:3;
 for(let t=0;t<=ticks;t++){const i=Math.round((span-1)*t/ticks);ctx.fillText(date(part[i][0]).slice(span>250?2:5),x(i),h-8)}
 line(x(focus-start),10,x(focus-start),h-29,'#8aa2b0');
 for(let j of [1,2,3,4,5,0]){
  if(hidden.has(j))continue;
  ctx.beginPath();ctx.strokeStyle=colors[j];ctx.lineWidth=j===0?2.2:1.45;
  let gap=true;
  part.forEach((r,i)=>{const n=r[j+1];if(n==null){gap=true;return}
   if(gap||i&&Math.abs(r[1]/part[i-1][1]-1)>.2)ctx.moveTo(x(i),y(n));else ctx.lineTo(x(i),y(n));gap=false
  });ctx.stroke()
 }
 part.forEach((r,i)=>{if(r[m]){ctx.beginPath();ctx.arc(x(i),y(r[1]),3.6,0,2*Math.PI);ctx.fillStyle='#df660e';ctx.fill()}});
 $('keys').querySelectorAll('button').forEach((b,i)=>{
  const v=q[i+1];b.innerHTML=costLabels[i]+'<b>'+fmt(v)+'</b>'+(i===0?'元':v==null?'—':pct((q[1]/v-1)*100,2))
 });
 put('inspect',date(q[0])+'　'+(q[m]?'● 符合所選策略':(m>=14&&q[0]<(m===14?'20260930':'20261125'))?'盤中資料未覆蓋':'未觸發')+(m<=11?'':'　日線 '+(q[9]??'—')+'/80')+'　錨定 '+date(q[7])+' '+({break:'放量突破',volume:'最大量收紅日'}[q[8]]||''));
 put('hist',date(part[0][0])+' – '+date(part.at(-1)[0])+'　畫面內 '+part.filter(r=>r[m]).length+' 個候選日。下方滑桿可回看全部歷史。');
 $('seek').value=focus;
}
async function loadLines(d){
 const turn=++chartVer,k=val('pick');showLive();
 const file=await get(db.files[k]);if(turn!==chartVer)return;
 lines=file[k];$('seek').max=lines.length-1;focus=d?lines.findIndex(r=>r[0]===d):lines.length-1;if(focus<0)focus=lines.length-1;paint();ledger()
}
function ledger(){
 filtered=trades.filter(r=>!$('stockOnly').checked||r.k===val('pick')).sort((a,b)=>b.date.localeCompare(a.date));
 const reasons={TIME:'到期',GAP_SL:'跳空停損',GAP_TP:'跳空停利',SL:'停損',TP:'停利'};
 const leg=(r,i)=>date(r['exit'+i]).slice(5)+' '+reasons[r['why'+i]];
 put('recordsNote',filtered.length+' 筆，按訊號日排序。點股名回到該日的成本線。'+(filtered.length>100?'表格顯示最新 100 筆，CSV 包含全部篩選結果。':''));
 $('download').disabled=!filtered.length;
 $('trades').innerHTML=filtered.slice(0,100).map((r,i)=>'<tr><td><button data-row="'+i+'">'+r.k+' '+names[r.k].name+'</button></td><td>'+[date(r.date),date(r.entry),fmt(r.price),pct(r[val('fees')]),leg(r,1),leg(r,2),pct(r.gross),fmt(r.gross-r[val('fees')],3)+'%'].join('</td><td>')+'</td></tr>').join('')||'<tr><td colspan="9">沒有可比較的交易</td></tr>'
}
async function render(from){
 const id=++rev;
 let m=val('strategy'),p=val('period');
 if(['tf15','both'].includes(m)&&p!=='recent'){
  if(from==='period')m=$('strategy').value='daily8';else p=$('period').value='recent'
 }
 const url=new URL(location.href);url.searchParams.set('s',m);url.searchParams.delete('v');history.replaceState(null,'',url);
 const mode=val('exitMode'),full=p==='full'||p==='recent';
 const data=csvRows(await get('v8-'+(full?'full':'aligned')+'-'+mode+'.csv'));if(id!==rev)return;
 const active=data.filter(r=>p==='full'||!p||(p==='recent'?r.date>='20260930':r.date.startsWith(p)));
 let picked;
 trades=active.filter(r=>r.model===m);
 picked=summary(trades);
 const wait=m==='both'?'5 分 K 期間無日線候選':'無樣本';
 $('cmp').innerHTML='<tr class="selected"><td>'+labels[m]+'</td>'+(picked?'<td>'+[picked.n,fmt(picked.win,1)+'%','<span class="'+(picked.mean<0?'up':'teal')+'">'+pct(picked.mean)+'</span>',pct(picked.gross),fmt(picked.cost,3)+'%',pct(picked.worst),picked.days,pct(picked.day)].join('</td><td>')+'</td>':'<td colspan="8" style="text-align:left">'+wait+'</td>')+'</tr>';
 const eight=m!=='base'&&m!=='probe';
 $('eightRules').hidden=$('eightFiles').hidden=!eight;
 $('otherRules').hidden=eight;
 put('ruleName',labels[m]+' · 判定條件');
 put('otherRules',m==='base'?'站上月線占比低於 50%、個股五日漲逾 15%、借賣增加，且必要籌碼齊全。':'漲停收低、收低於均價、60 日乖離至少 15% 及至少兩項籌碼。46 個候選股日皆缺原版 1 分 K 確認。');
 put('n',picked?fmt(picked.n,0):'無樣本');put('win',picked?fmt(picked.win,1)+'%':'—');put('avg',pct(picked?.mean));put('worst',pct(picked?.worst));

 const explain=({base:'弱市中五日急漲、借賣增加。',probe:'日線初篩，缺少 1 分 K 開板確認。',daily8:'五條成本線、上週位階、估值與籌碼。',weak8:'五線條件再加站上月線占比低於 50%。',tf15:'15 分 K 樣本僅涵蓋 55 個交易日。',both:'5 分 K 只有 18 個完整交易日，尚無日線候選可供確認。'})[m];
 put('headline',labels[m]+'　'+explain);
 const t=db.res[m][mode][p];
 put('info',(p==='recent'?'2026/09/30–12/18 同期比較。':p==='full'?'連續三年，允許跨年持倉。':'年度切分，排除跨年度訊號。')+(picked?'剔除持倉期間含一價日的 '+t.flat+' 筆後，平均 '+pct(summary(trades.filter(r=>r.flat!=='True'))?.mean)+'。':'')+(t.ci&&t.ci[0]!==t.ci[1]&&val('fees')==='net'?'按進場月重抽 5,000 次，95% 區間 '+t.ci.map(v=>pct(v)).join(' 至 ')+'。':''));
 put('compareNote',({single:'固定回補，跌 4% 停利、漲 7% 停損。',take:'各半跌 4% 與 8% 停利，兩批同為漲 7% 停損。',split:'第一半跌 4% 停利、漲 3.5% 停損。第二半跌 8% 停利、漲 7% 停損。'})[mode]+(val('fees')==='net'?'單邊滑價 0.10%，借券年費 3%。':'單邊滑價 0.20%，借券年費 10%。')+'最長持有三日。');
 showLive();paint();ledger()
}

async function run(){
 [db,names,live]=await Promise.all([get('v8-study.json'),get('snapshot.json').then(x=>x.rows),get('current.json')]);
 const u=new URLSearchParams(location.search);
 for(const k of Object.keys(db.files).sort())$('pick').add(new Option(k+' '+names[k].name,k));
 $('pick').value=db.files[u.get('k')]?u.get('k'):'2395';
 if(models.includes(u.get('s')))$('strategy').value=u.get('s');
 else if(u.get('v')==='6')$('strategy').value='base';
 else if(u.get('v')==='7')$('strategy').value='probe';
 put('coverage','全期 '+fmt(db.total,0)+' 個股日，五條成本線齊全 '+fmt(db.lines,0)+' 個，能完成日線評分 '+fmt(db.ready,0)+' 個，本益比分位可用 '+fmt(db.pe,0)+' 個。共 '+fmt(db.events,0)+' 個日線候選，15 分 K 驗證 4,180 個股日，涵蓋其中 45 個候選，28 個通過。5 分 K 驗證 1,368 個股日，該期間沒有日線候選。');
 for(const key of ['strategy','period','fees','exitMode'])$(key).onchange=()=>render(key);
 $('defaults').onclick=()=>{
  const m=val('strategy');
  $('period').value=m==='base'?'':'full';$('exitMode').value=m==='base'?'single':'split';$('fees').value='net';render('strategy')
 };
 $('pick').onchange=()=>loadLines();$('stockOnly').onchange=ledger;$('span').onchange=paint;
 $('trades').onclick=e=>{const b=e.target.closest('[data-row]');if(!b)return;const r=filtered[+b.dataset.row];$('pick').value=r.k;loadLines(r.date);$('costs').scrollIntoView()};
 $('seek').oninput=()=>{focus=+val('seek');paint()};
 $('lastSignal').onclick=()=>{const i=lines.findLastIndex(r=>r[10+models.indexOf(val('strategy'))]);if(i<0){put('hist','這檔股票沒有符合所選策略的歷史訊號。');return}focus=i;paint()};
 $('plot8').onclick=e=>{const cv=$('plot8'),span=Math.min(+val('span'),lines.length),end=Math.min(lines.length,Math.max(span,focus+Math.ceil(span*.25)));focus=end-span+Math.max(0,Math.min(span-1,Math.round((e.clientX-cv.getBoundingClientRect().left-54)*(span-1)/(cv.clientWidth-76))));paint()};
 colors.forEach((c,i)=>{const b=document.createElement('button');if(!i)b.disabled=true;b.style.setProperty('--c',c);b.setAttribute('aria-pressed','true');b.onclick=()=>{if(!i)return;hidden.has(i)?hidden.delete(i):hidden.add(i);b.setAttribute('aria-pressed',String(!hidden.has(i)));paint()};$('keys').append(b)});
 $('download').onclick=()=>{
  if(!filtered.length)return;
  const keys=Object.keys(filtered[0]),csv=[keys.concat(['exitMode','costScenario','selectedNet','selectedCost']),...filtered.map(r=>keys.map(k=>r[k]).concat([val('exitMode'),val('fees'),r[val('fees')],(r.gross-r[val('fees')]).toFixed(6)]))];
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\uFEFF'+csv.map(r=>r.join(',')).join('\n')],{type:'text/csv'}));a.download=['TW76',val('strategy'),val('exitMode'),val('period')||'aligned',val('fees')].join('-')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
 };
 window.addEventListener('resize',paint);await Promise.all([loadLines(),render()]);
 if(location.hostname==='pc007ya.github.io'){
  try{const latest=await get('https://raw.githubusercontent.com/pc007ya/TAIEX-LeverageX2/main/signals/current.json');if((latest.cut>live.cut||latest.cut===live.cut&&Object.values(latest.rows).some(row=>row.mgPct!=null))&&latest.v8log&&Object.keys(db.files).every(k=>latest.rows[k])){live=latest;showLive()}}catch{ $('live').append('　顯示站內備份。') }
 }
}
run().catch(e=>{put('headline','資料讀取失敗，請重新整理。');console.error(e)});
