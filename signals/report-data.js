'use strict';
(() => {
 const remote='https://raw.githubusercontent.com/pc007ya/TAIEX-LeverageX2/main/signals/';
 const online=location.hostname==='pc007ya.github.io';
 document.querySelectorAll('a[download][href="forward.csv"],a[download][href="current.json"]').forEach(el=>{
  if(!online)return;
  el.addEventListener('click',async e=>{
   e.preventDefault();
   const name=el.getAttribute('href'), label=el.textContent;
   el.textContent='下載中…';
   try{
    const r=await fetch(remote+name,{cache:'no-store',signal:AbortSignal.timeout(12000)});
    if(!r.ok)throw Error();
    const url=URL.createObjectURL(await r.blob()),a=document.createElement('a');
    a.download=name;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);el.textContent=label
   }catch{el.textContent='暫時無法下載最新檔，點此重試'}
  })
 });
 const el=document.getElementById('runs');
 if(!el)return;
 let done=false;
 async function history(){
  if(done)return;
  done=true;
  try{
   const response=await fetch('https://api.github.com/repos/pc007ya/TAIEX-LeverageX2/actions/workflows/signals-daily.yml/runs?per_page=5',{signal:AbortSignal.timeout(9000)});
   if(!response.ok)throw Error();
   const data=await response.json();
   if(!data.workflow_runs?.length)throw Error();
   el.replaceChildren();
   for(const x of data.workflow_runs){
    const li=document.createElement('li');
    li.textContent=new Date(x.created_at).toLocaleString('zh-TW',{timeZone:'Asia/Taipei',hour12:false})+'　'+({schedule:'排程',workflow_dispatch:'手動',push:'版本更新'}[x.event]||x.event)+'　'+({success:'成功',failure:'失敗',cancelled:'已取消',queued:'排隊中',in_progress:'執行中'}[x.conclusion||x.status]||x.conclusion||x.status);
    el.append(li)
   }
  }catch{el.textContent='暫時無法載入執行紀錄，請以盤後面板上的資料日期為準。';done=false}
 }
 if('IntersectionObserver' in window)new IntersectionObserver(entries=>{if(entries.some(x=>x.isIntersecting))history()}).observe(el);
 else history()
})();
