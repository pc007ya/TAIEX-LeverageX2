'use strict';
const field=id=>document.getElementById(id);
const pc=x=>(x>0?'+':'')+x.toFixed(3)+'%';
function sensitivity(book){
 const controls=['take','stop','hold','fee','slip','apr'].map(field);
 const update=()=>{
  if(controls.some(c=>c.value===''||!c.checkValidity())){
   field('calcout').textContent='請填入有效的非負費率。';field('annual').replaceChildren();return
  }
  const [take,stop,hold,fee,slip,apr]=controls.map(c=>Number(c.value));
  let rows=[],all=[],positive=0;
  for(const year of [2024,2025,2026,'合計']){
   const a=year==='合計'?all:book[[take,stop,hold,year].join('-')];
   if(a!==all)all.push(...a);
   const ret=a.map(([g,d])=>g-.3-(fee+slip)*(2-g/100)-apr*d/365);
   const mean=v=>v.reduce((x,y)=>x+y,0)/v.length;
   const gross=mean(a.map(r=>r[0])),net=mean(ret);
   if(a!==all&&net>0)positive++;
   rows.push([year,a.length,(100*ret.filter(v=>v>0).length/a.length).toFixed(1)+'%',pc(gross),pc(gross-net),pc(net),pc(Math.min(...ret))])
  }
  field('annual').innerHTML=rows.map(r=>'<tr>'+r.map((v,i)=>'<td class="'+(i===5?(v.startsWith('+')?'up':'dn'):'')+'">'+v+'</td>').join('')+'</tr>').join('');
  field('calcout').textContent='試算結果　'+positive+' / 3 年筆均為正　·　2026 年 '+rows[2][5]+'　·　合計筆均 '+rows[3][5];
 };
 for(const c of controls)c.oninput=update;
 field('restore').onclick=()=>{controls.forEach((c,i)=>c.value=[4,7,3,.1425,.1,3][i]);update()};
 field('cheaper').onclick=()=>{controls[3].value=.07125;controls[4].value=.05;controls[5].value=3;update()};
 update()
}
fetch('exit-paths.json').then(r=>r.json()).then(sensitivity).catch(()=>field('calcout').textContent='試算資料載入失敗，請下載出場比較表。');
