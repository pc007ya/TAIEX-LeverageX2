const validDate = s => /^\d{4}-\d{2}-\d{2}$/.test(s);
export function parseSections(source) {
  const sections = []; let current = {title:'報告摘要',scope:'common',lines:[]};
  const save = () => { if(current.lines.some(s=>s.trim()) || current.title!=='報告摘要') sections.push(current); };
  for (const line of source.replace(/\r/g,'').split('\n')) {
    const m = /^##\s+(.+)$/.exec(line);
    if (m) {
      save(); const title = m[1].trim();
      const scope = /^(?:[一二三四五六七八九十]+、)?([ABC])(?:\s|[｜|、：:])/i.exec(title)?.[1].toUpperCase() || 'common';
      current = {title,scope,lines:[]};
    } else current.lines.push(line);
  }
  save(); return sections;
}
export function normalizeEntries(data) {
  if(data.version!==1 || !Array.isArray(data.entries)) throw new Error('筆記索引格式錯誤');
  const dates=new Set();
  const entries=data.entries.map(e=>{
    if(!validDate(e.date)||dates.has(e.date)||typeof e.title!=='string'||!e.title.trim())throw new Error('筆記日期或標題不合法');
    dates.add(e.date); return e;
  }).sort((a,b)=>b.date.localeCompare(a.date));
  return entries;
}
const node=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
function inline(el,text){
  // User-visible Markdown only, no raw HTML or active content.
  const regex=/\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|\*\*([^*]+)\*\*|`([^`]+)`/g;let cursor=0;
  for(const m of text.matchAll(regex)){
    el.append(document.createTextNode(text.slice(cursor,m.index)));
    if(m[1]){const a=node('a','',m[1]);a.href=m[2];a.rel='noopener noreferrer';el.append(a)}
    else if(m[3])el.append(node('strong','',m[3]));
    else el.append(node('code','',m[4]));
    cursor=m.index+m[0].length;
  }
  el.append(document.createTextNode(text.slice(cursor)));
}
const cells=l=>l.trim().replace(/^\|/,'').replace(/\|$/,'').split('|').map(x=>x.trim());
const isTable=l=>/^\s*\|/.test(l);
const isDivider=l=>cells(l).every(x=>/^:?-{2,}:?$/.test(x));
function blocks(parent,lines){
  let i=0;
  const append=(tag,s)=>{const n=node(tag);inline(n,s);parent.append(n);return n};
  while(i<lines.length){
    const line=lines[i].trim(); if(!line){i++;continue}
    if(isTable(line)&&i+1<lines.length&&isTable(lines[i+1])&&isDivider(lines[i+1])){
      const wrap=node('div','tableWrap');wrap.tabIndex=0;wrap.setAttribute('role','region');wrap.setAttribute('aria-label','資料表，可水平捲動');
      const table=node('table'),head=node('thead'),body=node('tbody');
      const add=(target,row,tag)=>{const tr=node('tr');for(const s of cells(row)){const td=node(tag);inline(td,s);if(tag==='th')td.scope='col';tr.append(td)}target.append(tr)};
      add(head,line,'th');i+=2;while(i<lines.length&&isTable(lines[i]))add(body,lines[i++],'td');
      table.append(head,body);wrap.append(table);parent.append(wrap);continue;
    }
    const heading=/^(#{1,6})\s+(.+)$/.exec(line);
    if(heading){append(heading[1].length===1?'h2':heading[1].length<=3?'h3':'h4',heading[2]);i++;continue}
    if(/^---+$/.test(line)){parent.append(node('hr'));i++;continue}
    const bullet=/^([-*]|\d+\.)\s+/.exec(line);
    if(bullet){
      const ordered=/\d/.test(bullet[1]),re=ordered?/^\d+\.\s+/:/^[-*]\s+/;
      const list=node(ordered?'ol':'ul');
      while(i<lines.length&&re.test(lines[i].trim())){
        const li=node('li');inline(li,lines[i++].trim().replace(re,''));list.append(li);
      }
      parent.append(list);continue;
    }
    if(line.startsWith('> ')){append('blockquote',line.slice(2));i++;continue}
    append('p',line);i++;
  }
}
async function start(){
  const $=id=>document.getElementById(id);
  const select=$('date'), status=$('status'), article=$('note'), toc=$('toc');
  let entries=[], sections=[], scope='all', generation=0;
  const filters=[...document.querySelectorAll('.filter button')];
  function render(){
    article.replaceChildren();toc.replaceChildren();
    let visible=0;
    sections.forEach((s,i)=>{
      if(scope!=='all'&&s.scope!==scope)return;
      const sec=node('section','note-section');sec.id='section-'+i;sec.dataset.scope=s.scope;sec.append(node('h2','',s.title));blocks(sec,s.lines);article.append(sec);
      const link=node('a','',s.title);link.href='#'+sec.id;toc.append(link);visible++;
    });
    if(sections.length&&!visible)article.append(node('section','note-section','當日沒有此分類的獨立筆記。請切換全部或共用資料。'));
  }
  async function openDate(date){
    const e=entries.find(x=>x.date===date);if(!e)return;const seq=++generation;
    const i=entries.indexOf(e);select.value=date;$('older').disabled=i===entries.length-1;$('newer').disabled=i===0;
    $('entryTitle').textContent=e.title;
    $('entryMeta').textContent=[e.status,e.planDate?'預測 '+e.planDate:'',e.reference?'資料日 '+e.reference:''].filter(Boolean).join('　·　');
    $('original').href=date+'.md';$('original').hidden=false;
    const u=new URL(location.href);u.searchParams.set('date',date);u.hash='';history.replaceState(null,'',u);
    status.className='quiet';status.textContent='讀取 '+date+' 筆記…';sections=[];render();
    try{
      const r=await fetch(date+'.md',{cache:'no-store'});if(!r.ok)throw new Error('找不到當日筆記');
      const s=parseSections(await r.text());if(seq!==generation)return;
      if(!s.length)throw new Error('當日筆記內容為空');
      sections=s;render();status.textContent=date+'　／　'+sections.length+' 個章節';
    }catch(err){if(seq===generation){status.className='error';status.textContent=err.message+'，請稍後重新載入。'}}
  }
  filters.forEach(b=>b.addEventListener('click',()=>{scope=b.dataset.scope;filters.forEach(x=>x.setAttribute('aria-pressed',String(x===b)));render()}));
  select.addEventListener('change',()=>openDate(select.value));
  $('older').addEventListener('click',()=>{const i=entries.findIndex(e=>e.date===select.value);if(entries[i+1])openDate(entries[i+1].date)});
  $('newer').addEventListener('click',()=>{const i=entries.findIndex(e=>e.date===select.value);if(entries[i-1])openDate(entries[i-1].date)});
  try{
    const r=await fetch('index.json',{cache:'no-store'});if(!r.ok)throw new Error('筆記索引無法讀取');
    entries=normalizeEntries(await r.json());
    if(!entries.length)throw new Error('尚無已發布筆記');
    for(const e of entries){const option=node('option','',e.date);option.value=e.date;select.append(option)}
    select.disabled=false;$('archiveCount').textContent='已存檔 '+entries.length+' 日，保留每日原始紀錄。';
    const requested=new URL(location.href).searchParams.get('date');
    await openDate(entries.some(x=>x.date===requested)?requested:entries[0].date);
  }catch(err){status.className='error';status.textContent=err.message;$('entryTitle').textContent='讀取失敗';$('older').disabled=$('newer').disabled=true;}
}
if(typeof document!=='undefined')start();
