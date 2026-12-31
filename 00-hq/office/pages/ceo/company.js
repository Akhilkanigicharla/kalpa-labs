/* CEO Room · "Company right now" (11 Dec 2026, Akhil: "show me updated timely basis, update dashboard").
   Reads the `company` dataset (00-hq/tools/company_status.py): one row per world. Loaded as files/company.js.
   Money is only what 00-hq/revenue/received.csv lists. Data values are shown with textContent only. */
(function(){
 dash.loader('company',{description:'Cloudflare D1 answers [{results:[rows]}] (table company_live, refreshed every 2 hours); this takes the rows.',
  fn:({answer})=>{const a=typeof answer==='string'?JSON.parse(answer):answer; const f=Array.isArray(a)?a[0]:a; if(!f||!Array.isArray(f.results)) throw new Error('D1 answer had no results'); return f.results;}});
 dash.calc('company_totals',{inputs:['company','steps'],title:'Company totals',
  description:'Money received across all worlds, worlds with something live, agent jobs in the last 7 days, and your open steps.',
  fn:(company,steps)=>[{metric:'revenue',value:company.reduce((s,r)=>s+(Number(r.revenue_inr)||0),0)},
   {metric:'live_worlds',value:company.filter(r=>!/^Nothing/i.test(String(r.live||''))).length},
   {metric:'jobs_week',value:company.reduce((s,r)=>s+(Number(r.jobs_week)||0),0)},
   {metric:'your_steps',value:steps.filter(r=>r.group==='now').length}]});
 const h=(tag,cls,t)=>{const e=document.createElement(tag); if(cls) e.className=cls; if(t!=null) e.textContent=t; return e;};
 // UX 20 (17 Dec audit): a failed box says so and offers Retry, never a dead end
 const failBox=(...ids)=>{const x=h('div','kx-fail',"Couldn't load this."); const b=h('button','kx-btn','Retry'); b.type='button';
  b.addEventListener('click',()=>{b.disabled=true; b.textContent='Loading…'; ids.forEach(id=>{try{dash.refresh(id);}catch(_){}});}); x.append(b); return x;};
 const mark=(e,src,field,where)=>{e.setAttribute('data-source',src); e.setAttribute('data-field',field); if(where) e.setAttribute('data-where',where); return e;};
 const inr=n=>'₹'+Number(n||0).toLocaleString('en-IN');
 const ago=iso=>{if(!iso) return 'no job yet'; const m=Math.round((Date.now()-new Date(iso).getTime())/60000);
  return m<60?m+' min ago':m<1440?Math.round(m/60)+' h ago':Math.round(m/1440)+' d ago';};
 const css=document.createElement('style');
 css.textContent=`
#company .co-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,17rem),1fr));gap:var(--cds-gap-md)}
#company .co-w{border:1px solid var(--color-border-line);border-radius:14px;padding:.75rem .85rem;display:flex;flex-direction:column;gap:.4rem;min-width:0;background:var(--color-panel)}
#company .co-top{display:flex;justify-content:space-between;align-items:center;gap:.5rem;flex-wrap:wrap}
#company .co-top b{font-weight:600;overflow-wrap:anywhere}
#company .co-live{margin:0;font-size:var(--cds-font-size-body);overflow-wrap:anywhere}
#company .co-line{margin:0;font-size:var(--cds-font-size-caption);color:var(--color-fg-muted);overflow-wrap:anywhere}
#company .co-line b{color:var(--color-fg);font-weight:600}
#company .co-next{margin:0;font-size:var(--cds-font-size-caption);padding:.45rem .6rem;border-radius:10px;background:var(--tint);overflow-wrap:anywhere}`;
 document.head.append(css);
 function draw(){
  const box=document.getElementById('co-list'), sum=document.getElementById('co-sum'); if(!box) return;
  const d=dash.data('company'), t=dash.data('company_totals');
  if(d.status!=='ok'){ if(d.status==='error'){box.replaceChildren(failBox('company'));} else if(d.status==='loading'&&!box.children.length){box.replaceChildren(h('p','kx-note','Loading the worlds…'));} return; }
  const tv=m=>t.status==='ok'?(t.data.find(r=>r.metric===m)||{}).value:null;
  sum.replaceChildren(...[['revenue','Money received',v=>inr(v)],['live_worlds','Worlds with something live',v=>v+' of '+d.data.length],['jobs_week','Agent jobs, last 7 days',v=>String(v)],['your_steps','Steps that need you now',v=>String(v)]].map(([m,k,f])=>{
   const x=h('div','kx-fact'); x.append(h('div','k',k)); const v=tv(m); x.append(mark(h('div','kx-count',v==null?'—':f(v)),'company_totals','value','metric='+m)); return x;}));
  box.replaceChildren(...d.data.map(r=>{const w='world='+encodeURIComponent(r.world); const c=h('div','co-w'); c.dataset.key=r.world;
   const top=h('div','co-top'); top.append(mark(h('b',null,r.name),'company','name',w));
   const money=h('span','kx-pill '+(Number(r.revenue_inr)>0?'p-ok':'')); money.append(document.createElement('i'),mark(h('span',null,inr(r.revenue_inr)),'company','revenue_inr',w),document.createTextNode(' received'));
   top.append(money); c.append(top);
   c.append(mark(h('p','co-live',r.live),'company','live',w));
   const money2=h('p','co-line'); money2.append(h('b',null,'How money comes in: '),mark(h('span',null,r.money_path),'company','money_path',w)); c.append(money2);
   const ag=h('p','co-line'); ag.append(h('b',null,'Agents this week: '),mark(h('span',null,String(r.jobs_week)),'company','jobs_week',w),document.createTextNode(' jobs, '),
    mark(h('span',null,String(r.passed_week)),'company','passed_week',w),document.createTextNode(' passed Vigil, '),mark(h('span',null,String(r.redo_week)),'company','redo_week',w),
    document.createTextNode(' sent back · last '+ago(r.last_job))); c.append(ag);
   const rd=h('p','co-line'); rd.append(h('b',null,'Roadmap: '),mark(h('span',null,String(r.agent_open)),'company','agent_open',w),document.createTextNode(' agent items open, '),
    mark(h('span',null,String(r.blocked)),'company','blocked',w),document.createTextNode(' blocked, '),mark(h('span',null,String(r.your_steps)),'company','your_steps',w),document.createTextNode(' need you now')); c.append(rd);
   if(r.your_next){const n=h('p','co-next'); n.append(h('b',null,'Your next step: '),mark(h('span',null,r.your_next),'company','your_next',w)); c.append(n);}
   c.append(h('p','co-line','Live status checked '+r.checked));
   return c;}));
 }
 dash.onData(draw);
})();
