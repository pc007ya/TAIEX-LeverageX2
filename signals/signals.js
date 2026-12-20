'use strict';
const $=id=>document.getElementById(id),fmt=(n,d=2)=>n==null?'—':typeof n==='number'?n.toLocaleString('en-US',{maximumFractionDigits:d}):n;
const date=d=>d?String(d).replace(/(....)(..)(..)/,'$1/$2/$3'):'—';
const get=async file=>{const r=await fetch(file);if(!r.ok)throw Error(file);return r.json()};
let data,rows,shown=[],key='2395',prof,points=[],wave,token=0;const cache={};
const specs=[
 ['高點預警','warn',90,'alert'],['空方研究','short',90,'dn'],['多方研究','long',95,'up'],
 ['收盤價','c'],['距20日高 %','gap'],['近期創高','t'],['創高日弱收','weak'],['創高日低','low'],['五日線','ma'],['跌破條件','broken'],
 ['RSI6','rsi',80,'alert'],['量比','vol',1.5,'alert'],['5日乖離 %','bias',10,'alert'],
 ['外資5日 張','f'],['投信5日 張','t5'],['融資Δ5 張','mg'],['借賣Δ5 張','sold'],['千張Δ週 pp','w1'],
 ['三年波峰','waves'],['測試空單數','testN'],['空單勝率 %','testWin'],['筆均淨利 %','testMean']];
function value(x,f){
 if(f==='waves')return x.hist.length;
 const v=x[f];if(v==null)return null;
 if(f==='broken')return ['守住','破一線','破兩線'][v];
 if(f==='weak')return v?'弱收':'否';
 if(f==='t')return date(v).slice(5);
 return v;
}
function cell(x,[_,f,t,color]){
 const v=value(x,f);if(v==null)return '—';
 let tone=t!=null?(v>=t?color:'dim'):null;
 if(f==='f'||f==='t5'||f==='w1')tone=v>0?'up':v<0?'dn':'dim';
 if(f==='mg'||f==='sold')tone=v>0?'alert':'dim';
 if(f==='broken')tone=x[f]?'dn':'dim';
 if(f==='weak')tone=x[f]?'alert':'dim';
 return (tone?'<span class="'+tone+'">● </span>':'')+fmt(v,t?1:2)
}
function drawGrid(){
 const filter=$('filter').value,sort=$('sort').value,query=$('search').value.toUpperCase().trim().split(/[ ,，、]+/).filter(Boolean);
 shown=data.order.filter(k=>{
  let r=rows[k];return (!query.length||query.some(q=>(k+r.name).toUpperCase().includes(q)))&&(!$('sector').value||r.cat===$('sector').value)&&({all:true,new:!!r.t,weak:r.broken>0,warn:r.warn>=90,short:r.short>=90,long:r.long>=95}[filter])
 });
 if(sort!=='rank')shown.sort((a,b)=>(rows[b][sort]??-1)-(rows[a][sort]??-1));
 $('count').textContent='顯示 '+shown.length+' / 76 檔';
 $('grid').innerHTML=shown.length?'<table><thead><tr><th>12/18 收盤</th>'+shown.map(k=>'<th data-id="'+k+'"><button data-k="'+k+'">'+rows[k].name+'<small>'+k+'</small></button></th>').join('')+'</tr></thead><tbody>'+specs.map(s=>'<tr><td>'+s[0]+'</td>'+shown.map(k=>'<td data-id="'+k+'">'+cell(rows[k],s)+'</td>').join('')+'</tr>').join('')+'</tbody></table>':'<p>　目前沒有符合條件的股票。</p>';
 $('csv').disabled=!shown.length;$('grid').scrollLeft=0;mark()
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
 let labels=['','個股 %','加權 %','RSI6','量比','外資 %','投信 %','融資 %','借賣 %','千張 pp'],ids=[1,5,7].includes(m)?[m,m+1]:[m];
 let a=windowData(),r=series(i);
 $('key').innerHTML=ids.map((n,j)=>'<span class="'+(j?'orange':'teal')+'">● '+labels[n]+'</span>').join('　');
 svg(ids.map(n=>a.map(r=>r[n])),min,max,i,'plot');
 $('day').textContent=date(r[0])+'　T'+(i>0?'+':'')+(i||'')+'　'+r.slice(1).map((v,j)=>labels[j+1]+' '+fmt(v)).join('　｜　')
}
function compare(){svg([prof['1'],prof['0']],-60,60,null,'compare')}
async function init(){
 const [d,w,p]=await Promise.all(['snapshot.json','weekly.json','profile.json'].map(get));
 data=d;prof=p;rows=d.rows;for(let k of data.order)rows[k].w1=w[k];
 $('sector').innerHTML+=[...new Set(Object.values(rows).map(x=>x.cat))].map(c=>'<option>'+c+'</option>').join('');
 $('stock').innerHTML=data.order.map(k=>'<option value="'+k+'">'+k+' '+rows[k].name+'</option>').join('');
 $('perf').innerHTML='<table><thead><tr>'+['五日策略','筆數','勝率 %','平均淨利 %','中位 %','最差 %'].map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+d.performance.filter(r=>r[0]===2026&&(!r[2]||r[2]===d.chosen[r[1]])).map(r=>'<tr><td>'+(r[1]==='short'?'空方':'多方')+(r[2]?' ≥ '+r[2]:' 基準')+'</td>'+r.slice(3,8).map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
 for(let id of ['filter','sector','search','sort'])$(id).oninput=drawGrid;
 $('prev').onclick=()=>$('grid').scrollBy({left:-Math.max(100,$('grid').clientWidth-140),behavior:'smooth'});
 $('next').onclick=()=>$('grid').scrollBy({left:Math.max(100,$('grid').clientWidth-140),behavior:'smooth'});
 $('grid').onclick=e=>{let el=e.target.closest('[data-id]');if(el)stock(el.dataset.id,true)};
 $('reset').onclick=()=>{$('search').value=$('sector').value='';$('filter').value='all';$('sort').value='warn';drawGrid()};
 $('stock').onchange=e=>stock(e.target.value);$('wave').onchange=changeWave;
 $('center').onclick=()=>{$('cursor').value=0;draw()};$('cursor').oninput=draw;$('metric').onchange=draw;
 $('plot').onpointermove=$('plot').onclick=e=>{if(!points.length)return;let r=$('plot').getBoundingClientRect(),lo=+$('cursor').min,hi=+$('cursor').max;$('cursor').value=Math.round(lo+(hi-lo)*(e.clientX-r.left-51)/(r.width-68));draw()};
 $('export').onclick=()=>save(key+'_'+wave[0],[['日序','日期','個股%','加權%','RSI6','量比','外資%','投信%','融資%','借賣%','千張pp'],...windowData().map((v,i)=>[i+(+$('cursor').min),...v.map(n=>n==null?null:+n.toFixed(4))])]);
 $('csv').onclick=()=>save('signals_20261218',[['代號','名稱',...specs.map(s=>s[0])],...shown.map(k=>[k,rows[k].name,...specs.map(s=>value(rows[k],s[1]))])]);
 window.onresize=()=>{draw();compare()};drawGrid();compare();await stock(key)
}
init().catch(e=>{$('count').textContent='資料載入失敗，請重新整理。';console.error(e)});
