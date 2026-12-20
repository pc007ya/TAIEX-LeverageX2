'use strict';
const $=id=>document.getElementById(id),fmt=(n,d=2)=>n==null?'—':typeof n==='number'?n.toLocaleString('en-US',{maximumFractionDigits:d}):n;
const date=d=>d?String(d).replace(/(....)(..)(..)/,'$1/$2/$3'):'—';
const get=async file=>{const r=await fetch(file,file==='current.json'?{cache:'no-store'}:{});if(!r.ok)throw Error(file);return r.json()};
let live,data,rows,shown=[],key='2395',prof,points=[],wave,token=0;const cache={};
const columns=[
 ['V8 研究','v8'],['V8 日線 / 80','score8'],['V6 追蹤','watch'],['V7 研究','v7'],['漲停狀態','limit7'],['整日均價','dayVW'],['5 日成本','vw5'],['20 日成本','vw20'],['60 日成本','vw60x'],['錨定成本','anchorVW'],['V8 乖離 %','dev8'],['60 日成本 V7','cost60'],['成本乖離 %','dev60',15,'alert'],['籌碼分 / 4','chips7',2,'alert'],['高點預警','warn',90,'alert'],['空方 V1','short',90,'dn'],['多方 V1','long',95,'up'],
 ['收盤價','c'],['五日漲幅 %','r5'],['借賣Δ5 張','sold'],['千張大戶 %','pct'],['千張Δ週 pp','w1'],['千張Δ4週 pp','big'],
 ['RSI6','rsi',80,'alert'],['量比','vol',1.5,'alert'],['5日乖離 %','bias',10,'alert'],
 ['外資5日 張','f'],['投信5日 張','t5'],['融資Δ5 張','mg'],['借券餘額 張','loan'],['借券Δ5 張','loan5'],['借券Δ60 張','loan60'],['借賣餘額 張','sale'],['借賣Δ60 張','sold60'],
 ['距20日高 %','gap'],['近期創高','t'],['創高日弱收','weak'],['創高日低','low'],['五日線','ma'],['跌破條件','broken'],['空方 V2','ridge',90,'dn'],
 ['三年波峰','waves'],['V1 歷史筆數','testN'],['V1 勝率 %','testWin'],['V1 筆均 %','testMean']];
const fields=Object.fromEntries(columns.map(c=>[c[1],c]));
fields.chip8=['籌碼 / 30','chip8'];fields.regime=['弱市急漲','regime'];
const versions={
 '8':['c chip8 dev8 dayVW vw5 vw20 vw60x anchorVW rsi vol f t5 mg sold pct w1 big v8 score8','daily8 v8','score8 dev8 sold rsi','日線 80 分中須達 50 分，另檢查籌碼、成本乖離與轉弱條件。盤中確認需通過 15 分和 5 分 K。','v8.html?ui=86','成本線與回測'],
 '7':['v7 limit7 c dayVW cost60 dev60 chips7 vol f t5 mg sold big','hit7 proxy7 v7','hit7 dev60 sold','漲停後收低於成交均價，60 日乖離至少 15%，四項籌碼至少符合兩項，再看開板與反彈失敗。','v7.html','開板回放'],
 '6':['watch c r5 sold big f t5 mg loan loan5 loan60 sale sold60 pct w1','watch','watch sold r5','站上月線占比低於 50%、五日漲逾 15%、借賣五日增加，且大戶等必要資料完整。','#calc','費率試算'],
 '5':['','','','反彈限價，僅提供歷史回測。','method.html#summary','研究說明'],
 '4':['','','','跨年篩選，僅提供歷史回測。','method.html#summary','研究說明'],
 '3':['regime c r5 rsi vol bias f t5 mg sold big','regime','regime r5 rsi','站上月線占比低於 50%、個股五日漲逾 15%，並有基礎資料。','method.html#rules','策略說明'],
 '2':['ridge c rsi vol bias f t5 mg sold big pct w1 loan loan5 loan60 sale sold60','ridge','ridge sold rsi','以含籌碼的五日淨報酬模型排名，空方觀察門檻為第 90 分位。','method.html#weights','策略說明'],
 '1':['warn short long c rsi vol bias gap t weak low ma broken waves testN testWin testMean','warn short long new weak','warn short long rsi','預警、空方觀察門檻為第 90 分位，多方為第 95 分位。破兩線指跌破近期創高日低點及五日線。','method.html#alerts','策略說明']
};
const filterText={all:'全部訊號',daily8:'日線候選',v8:'盤中確認',hit7:'觸漲停',proxy7:'日線候選',v7:'收盤確認',watch:'符合觀察',regime:'弱市急漲',ridge:'籌碼空方',warn:'高點預警',short:'空方研究',long:'多方研究',new:'近期創高',weak:'收破任一線'};
const sortText={score8:'日線分數',dev8:'成本乖離',dev60:'成本乖離',sold:'借賣增量',rsi:'RSI',rank:'市值順序',r5:'五日漲幅',watch:'觀察優先',hit7:'觸漲停優先',regime:'弱市急漲優先',ridge:'空方分位',short:'空方優先',long:'多方優先',warn:'預警優先'};
const rateLabels={
 f:'外資5日買賣超占成交量 %',t5:'投信5日買賣超占成交量 %',
 mg:'融資5日餘額增減率 %',sold:'借券賣出5日餘額增減率 %',sold60:'借券賣出60日餘額增減率 %',
 loan5:'借券5日餘額增減率 %',loan60:'借券60日餘額增減率 %'
};
const rateSort={f:'外資占量 %',t5:'投信占量 %',mg:'融資5日 %',sold:'借賣5日 %',sold60:'借賣60日 %',loan5:'借券5日 %',loan60:'借券60日 %'};
let chipView='both',ascending=false;
const costFields=['vw5','vw20','vw60x'];
const identity=[['代號','code'],['名稱','name']];
const collator=new Intl.Collator('zh-Hant',{numeric:true});
function heading([label,f]){
 const sort=$('sort').value,chip=rateLabels[f],rate=chip&&chipView==='rate';
 const field=rate?f+'Pct':f,text=rate?rateSort[f]:label;
 const active=sort===field||(chip&&chipView==='both'&&sort===f+'Pct');
 const dir=active?(ascending?'ascending':'descending'):'none';
 const tip=active&&sort===f+'Pct'?rateLabels[f]:text;
 const detail=chip?' data-chip="'+f+'"':'';
 return '<th scope="col" aria-sort="'+dir+'"'+detail+'><button type="button" data-sort="'+(active?sort:field)+'" title="'+tip+' · 點選'+(active&&!ascending?'遞增':'遞減')+'排序">'+text+'</button></th>'
}
function sortValue(k,f){
 const row=rows[k];
 if(f==='code')return k;
 if(f==='t')return row.t;
 if(['watch','regime','weak','broken'].includes(f))return row[f];
 const v=value(row,f);
 return v==='—'||v==='缺報價'?null:v
}
function compareRows(a,b,f){
 const x=sortValue(a,f),y=sortValue(b,f);
 if(x==null||y==null)return (x==null)-(y==null);
 const cmp=typeof x==='string'?collator.compare(x,y):Number(x)-Number(y);
 return (ascending?cmp:-cmp)||((rows[b].warn??-1)-(rows[a].warn??-1))
}
function sortBy(field){
 const grid=$('grid'),left=grid.scrollLeft;
 ascending=$('sort').value===field?!ascending:false;
 $('sort').value=field;
 drawGrid();grid.scrollLeft=left;updateJump();
 grid.querySelector('th[aria-sort]:not([aria-sort="none"]) button')?.focus({preventScroll:true})
}
function movement(delta,weekly=false){
 if(!Number.isFinite(delta))return '';
 const up=delta>0;
 const glyph=weekly?(up?'↗':'↘'):(up?'▲':'▼').repeat(Math.abs(delta)>=Number($('strongMove').value)?2:1);
 return '<span class="move '+(delta===0?'dim':up?'up':'dn')+'">'+(delta===0?'→':glyph)+'</span>'
}
function signed(v,unit){
 return v==null?'—':(v>0?'+':'')+fmt(v,v&&Math.abs(v)<.005?5:2)+unit
}
function costCell(x,f){
 const delta=x[f+'Move'];
 return movement(delta)+fmt(x[f])+'<small class="moveDetail">'+signed(delta,'%')+'</small>'
}
function rateCell(row,f){
 const n=row[f+'Pct'],v=row[f];
 const rate=n==null?'—':(n>0?'+':'')+n.toFixed(n&&Math.abs(n)<.005?4:2)+'%';
 const lots=v==null?'—':(v>0?'+':'')+fmt(v)+' 張';
 const tone=x=>x>0?'up':x<0?'dn':'dim';
 const a='<strong class="subRate '+tone(n)+'" title="'+rateLabels[f]+'">'+rate+'</strong>';
 const b='<span class="chipLots '+(chipView==='lots'?tone(v):'')+'">'+lots+'</span>';
 return chipView==='lots'?b:chipView==='rate'?a:b+a
}
function changeChipView(view){
 const sort=$('sort'),base=sort.value.replace(/Pct$/,'');
 if(rateLabels[base]&&view!=='both')sort.value=view==='rate'?base+'Pct':base;
 chipView=view;
 for(const b of document.querySelectorAll('#ratesHint button'))b.setAttribute('aria-pressed',String(b.dataset.view===view));
 const grid=$('grid'),top=grid.scrollTop,left=grid.scrollLeft;
 drawGrid();grid.scrollTop=top;grid.scrollLeft=left;updateJump()
}
function exportGrid(){
 const cols=specs.flatMap(s=>rateLabels[s[1]]?[s,[rateLabels[s[1]],s[1]+'Pct']]:[s]);
 save('signals_V'+version+'_'+live.cut,[['代號','名稱',...cols.map(s=>s[0])],
  ...shown.map(k=>[k,rows[k].name,...cols.map(s=>value(rows[k],s[1]))])])
}
let specs=[],version='8';
function totals(){
 const list=Object.values(rows),count=fn=>list.filter(fn).length+' 檔';
 const past=benchRows.find(r=>r[0].startsWith('V'+version));
 const values={
  8:['日線候選',count(r=>r.daily8),'盤中確認',count(r=>r.v8)],
  7:['觸漲停',count(r=>r.hit7),'收盤確認',count(r=>r.v7)],
  6:['符合觀察',count(r=>r.watch),'前瞻已平倉',live.forward.n+' 筆'],
  3:['符合觀察',count(r=>r.regime),'2026 回測',past?.[3]+' 筆'],
  2:['空方觀察',count(r=>r.ridge>=90),'2026 回測',past?.[3]+' 筆'],
  1:['高點預警',count(r=>r.warn>=90),'多方觀察',count(r=>r.long>=95)]
 }[version]||['2026 回測',past[3]+' 筆','平均淨利',past[5]];
 ['labelA','valueA','labelB','valueB'].forEach((id,i)=>$(id).textContent=values[i]);
}
function selectVersion(v){
 version=v;$('version').value=v;ascending=false;
 $('slopeOptions').hidden=v!=='8';
 const [cols,filters,sorts,help,url,label]=versions[v];
 const opts=(str,map)=>str.split(' ').filter(Boolean).map(f=>new Option(map[f],f));
 specs=cols.split(' ').filter(Boolean).map(f=>fields[f]);
 $('filter').replaceChildren(...opts('all '+filters,filterText));
 const rates=specs.map(s=>s[1]).filter(f=>rateLabels[f]);
 $('ratesHint').hidden=$('jumpChips').hidden=!rates.length;
 const options=opts(sorts+' rank',sortText);
 for(const [label,f] of [...identity,...specs]){
  if(!options.some(o=>o.value===f))options.push(new Option(label,f));
 }
 $('sort').replaceChildren(...options,...rates.map(f=>new Option(rateSort[f],f+'Pct')));
 $('gridTitle').textContent='V'+v+' 逐股燈號';
 $('detail').href=url;$('detail').textContent=label+' →';
 $('how').textContent=help;
 $('versionNote').textContent=({8:'盤中訊號仍在驗證，日線候選只供觀察。',7:'46 個歷史候選股日待補分鐘線，完整策略尚無可比較績效。',6:'2026 年模擬 60 筆，勝率 70%，扣成本每筆平均 −0.145%。'})[v]||help;
 $('panel').hidden=!cols;$('backtest').hidden=!['2','3','4','5','6'].includes(v);
 for(const id of ['six','frictionLink','exitsLink'])$(id).hidden=v!=='6';
 $('first').hidden=v!=='1';
 $('results').innerHTML=benchRows.filter(r=>r[0].startsWith('V'+v)).map(benchRow).join('');
 totals();drawGrid();
}
function value(x,f){
 if(f==='regime')return x.halt?'缺報價':x.regime?'觀察':'—';
 if(f==='watch')return x.halt?'缺報價':x.watch?'觀察':'—';
 if(f==='v8')return x.score8==null?'—':x.v8?'盤中確認':!x.daily8?'未達':x.ok15==null||x.ok5==null?'日線待查':'僅日線';
 if(f==='v7')return x.halt||x.v7==null?'—':x.v7?'確認':x.proxy7&&!x.minute7?'待分鐘線':x.minute7?.invalid?'曾失效':x.proxy7?'未確認':'—';
 if(f==='limit7')return x.halt||!x.hit7?'—':x.c===x.cap7?'收漲停':x.minute7?.firstOpen?'開板收低':'觸頂收低';
 if(f==='waves')return x.hist.length;
 const v=x[f];if(v==null)return null;
 if(f==='broken')return ['守住','破一線','破兩線'][v];
 if(f==='weak')return v?'弱收':'否';
 if(f==='t')return date(v).slice(5);
 return v;
}
function cell(x,[_,f,t,color]){
 if(rateLabels[f])return rateCell(x,f);
 const v=value(x,f);if(v==null)return '—';
 if(costFields.includes(f))return costCell(x,f);
 if(f==='pct')return movement(x.w1,true)+fmt(v)+'%';
 if(f==='big'||f==='w1')return movement(v,true)+signed(v,'');
 let tone=t!=null?(v>=t?color:'dim'):null;
 if(f==='v8'&&x.daily8)tone=x.v8?'dn':'alert';
 if(f==='v7'&&x.v7)tone='dn';
 if((f==='watch'&&x.watch)||(f==='regime'&&x.regime))tone='alert';


 if(f==='broken')tone=x[f]?'dn':'dim';
 if(f==='weak')tone=x[f]?'alert':'dim';
 return (tone?'<span class="'+tone+'">● </span>':'')+fmt(v,t?1:2)
}
function drawGrid(){
 const filter=$('filter').value,sort=$('sort').value,query=$('search').value.toUpperCase().trim().split(/[ ,，、]+/).filter(Boolean);
 shown=data.order.filter(k=>{
  let r=rows[k];return (!query.length||query.some(q=>(k+r.name).toUpperCase().includes(q)))&&(!$('sector').value||r.cat===$('sector').value)&&({all:true,regime:r.regime,ridge:r.ridge>=90,daily8:r.daily8,v8:r.v8,hit7:r.hit7,proxy7:r.proxy7,v7:r.v7,watch:r.watch,new:!!r.t,weak:r.broken>0,warn:r.warn>=90,short:r.short>=90,long:r.long>=95}[filter])
 });
 if(sort!=='rank')shown.sort((a,b)=>compareRows(a,b,sort));
 $('count').textContent=date(live.cut).slice(5)+' · '+shown.length+' / '+data.order.length+' 檔';
 // Use the CSV field order. Additional percentages share the original lot cells.
 const header=[...identity,...specs].map(heading).join('');
 const body=shown.map(k=>'<tr data-id="'+k+'"><td>'+k+'</td><td><button data-k="'+k+'" aria-label="'+k+' '+rows[k].name+'">'+rows[k].name+'</button></td>'+specs.map(s=>'<td>'+cell(rows[k],s)+'</td>').join('')+'</tr>').join('');
 $('grid').innerHTML=shown.length?'<table><thead><tr>'+header+'</tr></thead><tbody>'+body+'</tbody></table>':'<p>　目前沒有符合條件的股票。</p>';
 $('grid').scrollTop=0;
 $('csv').disabled=$('jumpChips').disabled=!shown.length;$('grid').scrollLeft=0;mark();updateJump()
}
function updateJump(){
 $('jumpChips').textContent=$('grid').scrollLeft>1?'回表首':'看籌碼'
}
function jumpChips(){
 const grid=$('grid'),target=grid.querySelector('th[data-chip="mg"]')||grid.querySelector('th[data-chip]');
 if(!target)return;
 const pinned=grid.querySelector('th:nth-child(2)');
 grid.scrollLeft=grid.scrollLeft>1?0:target.getBoundingClientRect().left-pinned.getBoundingClientRect().right;
 updateJump()
}
function mark(){document.querySelectorAll('[data-id]').forEach(e=>e.classList.toggle('sel',e.dataset.id===key))}
function save(name,a){
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob(['\uFEFF'+a.map(r=>r.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 link.download=name+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
function svg(paths,min,max,at,box){
 const w=Math.max(260,$(box).clientWidth||600),h=w<600?202:236;
 const all=paths.flat().filter(Number.isFinite);
 if(!all.length){$(box).innerHTML='<p>此區間沒有可核對的資料。</p>';return}
 let lo=Math.min(...all),hi=Math.max(...all);
 if(hi===lo){lo--;hi++}
 let X=i=>51+(w-68)*(i-min)/(max-min),Y=v=>12+(h-44)*(hi-v)/(hi-lo);
 let out='<svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="波峰交易日序列">';
 for(let i=0;i<=4;i++){
  let v=lo+(hi-lo)*i/4;out+='<path stroke="#e1e9ef" d="M51 '+Y(v)+' H'+(w-17)+'"/><text x="45" text-anchor="end" y="'+(Y(v)+4)+'" font-size="11" fill="#526677">'+fmt(v,1)+'</text>'
 }
 for(let i of [-60,-40,-20,0,20,40,60].filter(i=>i>=min&&i<=max&&(w>420||i%60===0)))out+='<text x="'+X(i)+'" y="'+(h-8)+'" text-anchor="middle" font-size="12" fill="#526677">'+(i===0?'T':i>0?'+'+i:i)+'</text>';
 out+='<path stroke="#9da9ba" stroke-dasharray="4,4" d="M'+X(0)+' 8 V'+(h-28)+'"/>';
 paths.forEach((p,j)=>{
  let line='',prev=false;let c=j?'#be6429':'#03766c';
  p.forEach((v,i)=>{if(v!=null)line+=(prev?' L':' M')+X(i+min)+' '+Y(v);prev=v!=null});
  out+='<path stroke="'+c+'" fill="none" stroke-width="2.3" d="'+line+'"/>';
  if(at!=null&&p[at-min]!=null)out+='<circle fill="'+c+'" cx="'+X(at)+'" cy="'+Y(p[at-min])+'" r="4"/>'
 });
 if(at!=null)out+='<path stroke="#18334e" d="M'+X(at)+' 8 V'+(h-28)+'"/>';
 $(box).innerHTML=out+'</svg>'
}
async function stock(k,move=false){
 key=k;mark();const x=rows[k];$('stock').value=k;
 $('title').textContent=k+' '+x.name+' · '+x.hist.length+' 波';
 $('wave').innerHTML=x.hist.map((h,i)=>'<option value="'+i+'">'+date(h[0])+(h[3]?' 急跌':' 其餘')+'｜'+fmt(h[2])+' 元</option>').reverse().join('');
 if(move)$('review').scrollIntoView({behavior:'smooth'});
 const t=++token;points=[];$('readout').textContent='載入所選股票…';$('plot').innerHTML=$('day').innerHTML='';$('export').disabled=true;
 try{const full=cache[x.file]??=await get(x.file);if(t!==token)return;points=full[key];changeWave()}
 catch(e){if(t===token)$('readout').textContent='日資料載入失敗，請重新選擇個股。'}
}
function changeWave(){
 if(!points.length)return;
 wave=rows[key].hist[+$('wave').value];
 let pre=Math.min(60,wave[1]),post=Math.min(60,points.length-wave[1]-1);
 let r=rows[key],msg=wave[0]<'20260101'?'測試期外':wave[4]?'前五日最早在 T−'+wave[4]+' 預警':'前五日未預警';
 $('readout').textContent=date(wave[0])+' 高點 '+fmt(wave[2])+' 元　｜　'+msg+'　｜　前 '+pre+' 日、後 '+post+' 日'+(pre+post<120?'（部分窗口）':'')+(r.pending.length?'　｜　另有 '+r.pending.map(date).join('、')+' 創高尚待確認。':'');
 Object.assign($('cursor'),{min:-pre,max:post,value:0});$('export').disabled=false;draw()
}
function series(i){let p=points[i+wave[1]],base=points[wave[1]];return [p[0],100*(p[1]/base[1]-1),100*(p[2]/base[2]-1),...p.slice(3)]}
function windowData(){let a=[];for(let i=+$('cursor').min;i<=+$('cursor').max;i++)a.push(series(i));return a}
function draw(){
 if(!points.length)return;
 let min=+$('cursor').min,max=+$('cursor').max,i=+$('cursor').value,m=+$('metric').value;
 let labels=['','個股 %','加權 %','RSI6','量比','外資 %','投信 %','融資 %','借賣 %','千張Δ4週 pp','借券 張','借賣 張','千張 %'],ids=[1,5,7,10].includes(m)?[m,m+1]:[m];
 let a=windowData(),r=series(i);
 $('key').innerHTML=ids.map((n,j)=>'<span class="'+(j?'orange':'teal')+'">● '+labels[n]+'</span>').join('　');
 svg(ids.map(n=>a.map(r=>r[n])),min,max,i,'plot');
 $('day').textContent=date(r[0])+'　T'+(i>0?'+':'')+(i||'')+'　'+r.slice(1).map((v,j)=>labels[j+1]+' '+fmt(v)).join('　｜　')
}
function compare(){svg([prof['1'],prof['0']],-60,60,null,'compare')}
async function init(){
 const [d,p,b]=await Promise.all(['snapshot.json','profile.json','current.json'].map(get));
 data=d;prof=p;live=b;
 const apply=()=>{
  rows={};
  for(const k of d.order){
   const {name,cat,hist,pending,file,testN,testWin,testMean}=d.rows[k];
   rows[k]={name,cat,hist,pending,file,testN,testWin,testMean,...live.rows[k]};
  }
  if(specs.length||$('panel').hidden)totals();
  $('stamp').textContent='台股研究　／　收盤 '+date(live.cut)+'　集保 '+date(live.weekly);
  $('breadth').textContent=fmt(live.breadth)+'%';
  const days=(Date.now()-Date.parse(date(live.cut).replaceAll('/','-')+'T13:30:00+08:00'))/86400000;
  const weeks=(Date.now()-Date.parse(date(live.weekly).replaceAll('/','-')+'T13:30:00+08:00'))/86400000;
  $('status').textContent=live.count+' 檔有收盤價。'+(days>3.3?'收盤已超過三天，請核對休市與更新狀態。':'')+(weeks>9?'集保週報已超過九天。':'');
 };
 apply();
 const initial=new URLSearchParams(location.search).get('v')?.replace(/^v/i,'');
 selectVersion(['#backtest','#calc'].includes(location.hash)?'6':Object.hasOwn(versions,initial)?initial:'8');
 $('version').disabled=false;
 $('version').onchange=e=>{
  selectVersion(e.target.value);
  const u=new URL(location.href);u.searchParams.set('v',version);u.hash='';history.replaceState(null,'',u)
 };
 if(['#backtest','#calc'].includes(location.hash))$(location.hash.slice(1)).scrollIntoView();
 const remote='https://raw.githubusercontent.com/pc007ya/TAIEX-LeverageX2/main/signals/current.json';
 if(location.hostname==='pc007ya.github.io'){
  fetch(remote,{cache:'no-store',signal:AbortSignal.timeout(8500)}).then(r=>r.json()).then(q=>{
   if(!/^\d{8}$/.test(q.cut)||!/^\d{8}$/.test(q.weekly)||!q.forward||!d.order.every(k=>q.rows[k]))throw Error('invalid');
   if(q.cut>b.cut||(q.cut===b.cut&&q.weekly>=b.weekly&&d.order.some(k=>'vw5Move' in q.rows[k]))){
    const grid=$('grid'),left=grid.scrollLeft,top=grid.scrollTop;
    live=q;apply();drawGrid();grid.scrollLeft=left;grid.scrollTop=top;updateJump()
   }
   $('status').textContent+=' 已核對 GitHub 最新檔。';
  }).catch(()=>{$('status').textContent+=' 無法核對最新檔，顯示站內備份。'})
 }
 $('sector').innerHTML+=[...new Set(Object.values(rows).map(x=>x.cat))].map(c=>'<option>'+c+'</option>').join('');
 $('stock').innerHTML=data.order.map(k=>'<option value="'+k+'">'+k+' '+rows[k].name+'</option>').join('');
 $('perf').innerHTML='<table><thead><tr>'+['五日策略','筆數','勝率 %','平均淨利 %','中位 %','最差 %'].map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+d.performance.filter(r=>r[0]===2026&&(!r[2]||r[2]===d.chosen[r[1]])).map(r=>'<tr><td>'+(r[1]==='short'?'空方':'多方')+(r[2]?' ≥ '+r[2]:' 基準')+'</td>'+r.slice(3,8).map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
 for(let id of ['filter','sector','search'])$(id).oninput=drawGrid;
 $('sort').onchange=()=>{ascending=false;drawGrid()};
 $('strongMove').onchange=()=>changeChipView(chipView);
 for(const btn of document.querySelectorAll('#ratesHint button'))btn.onclick=()=>changeChipView(btn.dataset.view);
 $('jumpChips').onclick=jumpChips;$('grid').onscroll=updateJump;
 $('prev').onclick=()=>$('grid').scrollBy({left:-Math.max(100,$('grid').clientWidth-140),behavior:'smooth'});
 $('next').onclick=()=>$('grid').scrollBy({left:Math.max(100,$('grid').clientWidth-140),behavior:'smooth'});
 $('grid').onclick=e=>{
  const btn=e.target.closest('th')?.querySelector('[data-sort]');
  if(btn){sortBy(btn.dataset.sort);return}
  const el=e.target.closest('[data-id]');if(el)stock(el.dataset.id,true)
 };
 $('reset').onclick=()=>{ascending=false;$('strongMove').value='1';$('search').value=$('sector').value='';$('filter').value='all';$('sort').selectedIndex=0;$('grid').scrollLeft=0;changeChipView('both')};
 $('stock').onchange=e=>stock(e.target.value);$('wave').onchange=changeWave;
 $('center').onclick=()=>{$('cursor').value=0;draw()};$('cursor').oninput=draw;$('metric').onchange=draw;
 $('plot').onpointermove=$('plot').onclick=e=>{if(!points.length)return;let r=$('plot').getBoundingClientRect(),lo=+$('cursor').min,hi=+$('cursor').max;$('cursor').value=Math.round(lo+(hi-lo)*(e.clientX-r.left-51)/(r.width-68));draw()};
 $('export').onclick=()=>save(key+'_'+wave[0],[['日序','日期','個股%','加權%','RSI6','量比','外資%','投信%','融資%','借賣%','千張Δ4週pp','借券張','借賣張','千張占比%'],...windowData().map((v,i)=>[i+(+$('cursor').min),...v.map(n=>n==null?null:+n.toFixed(4))])]);
 $('csv').onclick=exportGrid;
 window.onresize=()=>{draw();compare()};drawGrid();compare();await stock(key)
}
const benchRows=[
['V2 籌碼模型','3 / 6%',5,88,'53.4%','−1.521%','−10.30%'],
['V3 弱市急漲','4 / 7%',3,110,'67.3%','−0.465%','−13.64%'],
['V4 跨年篩選','10 / 7%',5,232,'42.7%','−0.864%','−16.56%'],
['V5 反彈限價','8 / 6%',1,169,'43.2%','−0.536%','−6.81%'],
['V3 ＋大戶減持','4 / 7%',3,62,'67.7%','−0.576%','−13.64%'],
['V3 ＋兩項同時','4 / 7%',3,40,'70.0%','−0.214%','−13.64%'],
['V6 ＋借賣增加','4 / 7%',3,60,'70.0%','−0.145%','−13.64%']
];
const benchRow=r=>'<tr>'+r.map((v,i)=>'<td>'+v+(i===2?' 日':'')+'</td>').join('')+'</tr>';
init().catch(e=>{$('count').textContent='資料載入失敗，請重新整理。';console.error(e)});
