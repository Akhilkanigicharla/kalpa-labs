/* CEO Room · Idea pipeline: the money scout's loop (23 Dec 2026). Shows 00-hq/status/money-scout.json: the funnel,
   ranked ideas with their six score parts and sources, source yield, scoring weights and run notes.
   Two homes, one file: inside the CEO Room (loaded as files/ideas.js; dataset `money_scout`; mounts its own card at the
   top of the Work tab) and the standalone page 00-hq/design/idea-pipeline.html (fetches the file itself).
   The JSON carries text from the internet: every value is shown with textContent only, and only http(s) become links. */
(function(){
 'use strict';
 const STAGES=[['found','Found'],['carded','Carded'],['verified','Verified'],['planned','Planned'],['building','Building'],['launched','Launched'],['won','Won'],['lost','Lost']];
 const FEAT=[['demand','Demand'],['revenue','Revenue'],['competition','Competition'],['cost','Cost'],['fit','Fit'],['proof','Proof']];
 const STAGE={new:['New','mut'],verified:['Verified','ok'],planned:['Planned','acc'],building:['Building','warn'],launched:['Launched','ok'],won:['Won','ok'],lost:['Lost','bad'],blocked:['Blocked','bad']};
 const SHOW=12, MAX_IDEAS=500, STALE_H=48;
 const h=(tag,cls,t)=>{const e=document.createElement(tag); if(cls) e.className=cls; if(t!=null) e.textContent=t; return e;};
 const str=(v,max)=>v==null||typeof v==='object'?'':String(v).slice(0,max||2000);
 const num=v=>{const n=Number(v); return Number.isFinite(n)?n:0;};
 const unit=v=>Math.max(0,Math.min(1,num(v)));
 const arr=x=>Array.isArray(x)?x:[];
 const plural=(n,w)=>n+' '+w+(n===1?'':'s');
 const stageName=k=>STAGE[k]?STAGE[k][0]:k.charAt(0).toUpperCase()+k.slice(1);
 // Only real web addresses become links: javascript:, data:, file: and anything unparsable stay plain text.
 function safeUrl(u){
  if(typeof u!=='string') return null; const t=u.trim(); if(!/^https?:\/\//i.test(t)) return null;
  try{const x=new URL(t); return x.protocol==='https:'||x.protocol==='http:'?x.href:null;}catch(_){return null;}
 }
 function normalize(doc){
  if(doc&&doc.__ip) return doc;
  if(typeof doc==='string') doc=JSON.parse(doc);
  if(Array.isArray(doc)) doc=doc[0];
  if(!doc||typeof doc!=='object') throw new Error('The idea file is not a JSON object.');
  const f=doc.funnel&&typeof doc.funnel==='object'?doc.funnel:{}, w=doc.weights&&typeof doc.weights==='object'?doc.weights:{};
  const ideas=arr(doc.ideas).filter(i=>i&&typeof i==='object').slice(0,MAX_IDEAS).map((i,n)=>{
   const r=i.result&&typeof i.result==='object'?i.result:{};
   return {id:str(i.id,40)||'#'+(n+1), concept:str(i.concept,400).trim()||'(no concept given)', world:str(i.world,20), score:num(i.score), hot:i.hot===true,
    stage:str(i.stage,20).toLowerCase().trim()||'new', feats:FEAT.map(([k,l])=>[l,unit(i.features&&i.features[k])]),
    sources:arr(i.sources).filter(s=>s&&typeof s==='object').slice(0,20).map(s=>({source:str(s.source,30),url:str(s.url,2000),title:str(s.title,300),ok:s.ok===true})),
    quote:str(i.money_quote,1000).trim(), who:str(i.who_pays,300).trim(), how:str(i.how_earns,300).trim(),
    blocked:str(i.blocked_why,400).trim(), licence:str(i.licence_note,400).trim(),
    result:str(r.metric,120)?{metric:str(r.metric,120),before:num(r.before),after:num(r.after),won:r.won===true?true:r.won===false?false:null}:null};
  }).sort((a,b)=>b.score-a.score);
  return {__ip:true, at:str(doc.at,40), funnel:STAGES.map(([k,l])=>[k,l,Math.max(0,Math.round(num(f[k])))]), ideas,
   sources:arr(doc.sources).filter(s=>s&&typeof s==='object').slice(0,50).map(s=>({name:str(s.name,40)||'?',budget:num(s.budget),finds:num(s.finds),planned:num(s.planned),wins:num(s.wins),yield:num(s.yield)}))
    .sort((a,b)=>b.yield-a.yield),
   weights:FEAT.map(([k,l])=>[l,num(w[k])]), notes:arr(doc.notes).map(n=>str(n,400).trim()).filter(Boolean).slice(0,30)};
 }
 function age(iso,now){
  const t=iso?new Date(iso).getTime():NaN; if(!(t>0)) return {stale:true,text:'Update time unknown'};
  const m=Math.max(0,Math.round(((now||Date.now())-t)/6e4)), txt=m<1?'just now':m<60?m+' min ago':m<1440?Math.round(m/60)+' h ago':Math.round(m/1440)+' d ago';
  return m>STALE_H*60?{stale:true,text:'Old data · from '+txt}:{stale:false,text:'Updated '+txt};
 }

 const CSS=`
/* status text colours are mixed toward the page's own text colour, so they pass WCAG AA on light and (in the CEO Room) dark */
.ip{--ip-ok:light-dark(color-mix(in srgb,var(--color-ok,#2f7d3a) 78%,var(--color-fg,#1f1e1b)),color-mix(in srgb,var(--color-ok,#2f7d3a) 50%,var(--color-fg,#1f1e1b)));
 --ip-warn:light-dark(color-mix(in srgb,var(--color-warn,#9c700e) 62%,var(--color-fg,#1f1e1b)),color-mix(in srgb,var(--color-warn,#9c700e) 50%,var(--color-fg,#1f1e1b)));
 --ip-bad:light-dark(color-mix(in srgb,var(--color-bad,#b3261e) 85%,var(--color-fg,#1f1e1b)),color-mix(in srgb,var(--color-bad,#b3261e) 50%,var(--color-fg,#1f1e1b)));
 --ip-acc:light-dark(color-mix(in srgb,var(--kv-leaf,#2F6A3A) 85%,var(--color-fg,#1f1e1b)),color-mix(in srgb,var(--kv-leaf,#2F6A3A) 50%,var(--color-fg,#1f1e1b)));
 --ip-mut:var(--color-fg-muted,#5f5b52);--ip-track:color-mix(in srgb,var(--color-fg,#1f1e1b) 9%,transparent);
 display:flex;flex-direction:column;gap:1rem;min-width:0;color:var(--color-fg);font-size:14px;line-height:1.45}
.ip h3{margin:0;font-size:var(--cds-font-size-heading,18px);font-weight:600}
.ip h4{margin:0 0 .45rem;font-size:15px;font-weight:600}
.ip p{margin:0}
.ip-head{display:flex;flex-wrap:wrap;gap:.4rem .8rem;align-items:center;justify-content:space-between}
.ip-age{font-size:12px;color:var(--ip-ok);font-weight:600}.ip-age.stale{color:var(--ip-warn)}
.ip-note,.ip-mut{color:var(--ip-mut);font-size:13px}
.ip-btn{min-height:44px;min-width:44px;border:1px solid var(--color-border-line);background:var(--color-panel);color:var(--color-fg);border-radius:999px;padding:.35rem .9rem;font:inherit;font-size:14px;cursor:pointer}
.ip-btn[aria-pressed=true]{background:var(--color-fg);color:var(--color-bg);border-color:var(--color-fg)}
.ip-btn:disabled{opacity:.6;cursor:default}
.ip-btn:focus-visible,.ip a:focus-visible{outline:2px solid var(--ip-acc);outline-offset:2px}
.ip-sec{min-width:0}
.ip-rows{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:.4rem}
.ip-row{display:grid;grid-template-columns:5.6rem minmax(0,1fr) 2.8rem;gap:.1rem .6rem;align-items:center}
.ip-row b{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
.ip-row .ip-mut{grid-column:2/4;font-size:12px}
.ip-bar{display:block;height:10px;border-radius:999px;background:var(--ip-track);overflow:hidden}
.ip-bar>span{display:block;height:100%;width:var(--w,0%);border-radius:999px;background:var(--kv-leaf,#2F6A3A);transform-origin:left center}
.ip-f-won .ip-bar>span{background:var(--kv-gold,#C38E12)}.ip-f-lost .ip-bar>span{background:var(--color-bad,#b3261e)}
.ip-filter{display:flex;flex-wrap:wrap;gap:.4rem}
.ip-list{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:.75rem}
.ip-idea{border:1px solid var(--color-border-line);border-radius:14px;padding:.85rem;background:var(--color-bg);display:flex;flex-direction:column;gap:.55rem;min-width:0;overflow-wrap:anywhere}
.ip-top{display:flex;justify-content:space-between;align-items:flex-start;gap:.6rem}
.ip-concept{font-size:16px;font-weight:600;margin:0}
.ip-score{flex:none;text-align:right;font-family:var(--kx-serif,Georgia,serif);font-size:1.7rem;line-height:1;font-variant-numeric:tabular-nums}
.ip-score small{display:block;font-family:var(--kx-sans,system-ui,sans-serif);font-size:11px;color:var(--ip-mut)}
.ip-chips{display:flex;flex-wrap:wrap;gap:.35rem;align-items:center}
.ip-chip{display:inline-flex;align-items:center;gap:.3rem;border-radius:999px;padding:.12rem .55rem;font-size:12px;font-weight:600;color:var(--c);background:color-mix(in srgb,var(--c) 11%,var(--color-bg))}
.ip-chip i{width:7px;height:7px;border-radius:50%;background:currentColor}
.ip-c-ok{--c:var(--ip-ok)}.ip-c-warn{--c:var(--ip-warn)}.ip-c-bad{--c:var(--ip-bad)}.ip-c-acc{--c:var(--ip-acc)}.ip-c-mut{--c:var(--ip-mut)}
.ip-c-hot{--c:var(--color-fg);background:color-mix(in srgb,var(--kv-gold,#C38E12) 24%,var(--color-bg))}
.ip-feats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.35rem .9rem}
.ip-ft{display:grid;grid-template-columns:1fr auto;gap:.15rem .4rem;font-size:12px}.ip-ft .ip-bar{grid-column:1/3;height:6px}
.ip-dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:.15rem .7rem;margin:0;font-size:13px}.ip-dl dt{color:var(--ip-mut)}.ip-dl dd{margin:0}
.ip-quote{margin:0;padding:.5rem .7rem;border-left:3px solid var(--kv-leaf,#2F6A3A);border-radius:0 10px 10px 0;background:color-mix(in srgb,var(--kv-leaf,#2F6A3A) 7%,var(--color-bg))}
.ip-quote blockquote{margin:0;font-style:italic}.ip-quote figcaption{font-size:12px;color:var(--ip-ok);font-weight:600;margin-top:.2rem}
.ip-unproven{font-size:13px;color:var(--ip-warn);font-weight:600}
.ip-blocked{font-size:13px;color:var(--ip-bad);font-weight:600}
.ip-srcs{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.ip-srcs li{display:flex;flex-wrap:wrap;gap:0 .45rem;align-items:center;font-size:13px;min-width:0}
.ip-srcs a{color:var(--ip-acc);text-decoration:underline;display:inline-flex;align-items:center;min-height:44px;min-width:44px;overflow-wrap:anywhere}
.ip-srcs .ip-plain{min-height:44px;display:inline-flex;align-items:center}
.ip-tag{font-size:11px;font-weight:600;color:var(--ip-mut);text-transform:lowercase}
.ip-st-ok{color:var(--ip-ok);font-size:12px;font-weight:600}.ip-st-bad{color:var(--ip-bad);font-size:12px;font-weight:600}
.ip-tbox{overflow-x:auto;border:1px solid var(--color-border-line);border-radius:12px;-webkit-overflow-scrolling:touch}
.ip-table{width:100%;border-collapse:collapse;font-size:13px}
.ip-table th,.ip-table td{padding:.5rem .6rem;border-bottom:1px solid var(--color-border-line);text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.ip-table th{font-weight:600;color:var(--ip-mut);font-size:12px;background:var(--color-panel)}
.ip-table th:first-child,.ip-table td:first-child{text-align:left}
.ip-table tr:last-child td{border-bottom:0}
.ip-notes{margin:0;padding-left:1.1rem;font-size:13px;overflow-wrap:anywhere}
.ip-empty{border:1px dashed var(--color-border-line);border-radius:14px;padding:1rem;text-align:center}
.ip-empty b{display:block;margin-bottom:.2rem}
.ip-fail{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;color:var(--ip-bad);font-weight:600}
.ip-sk{height:14px;border-radius:8px;background:var(--ip-track)}
.ip-sk.w6{width:60%}.ip-sk.w8{width:85%}.ip-sk.tall{height:84px;border-radius:14px}
@media (prefers-reduced-motion:no-preference){
 .ip-bar>span{animation:ip-grow .9s cubic-bezier(.2,0,0,1) both}
 .ip-idea{animation:ip-in .35s ease-out both}
 .ip-sk{animation:ip-pulse 1.1s ease-in-out infinite alternate}
}
@keyframes ip-grow{from{transform:scaleX(0)}}
@keyframes ip-in{from{opacity:0;transform:translateY(6px)}}
@keyframes ip-pulse{to{opacity:.45}}`;
 function addCss(){
  if(document.getElementById('ip-css')) return; const s=h('style'); s.id='ip-css'; s.textContent=CSS; document.head.append(s);
 }

 const bar=v=>{const b=h('span','ip-bar'); b.setAttribute('aria-hidden','true'); const f=h('span'); f.style.setProperty('--w',(Math.max(0,Math.min(1,v))*100).toFixed(1)+'%'); b.append(f); return b;};
 const chip=(text,kind,dot)=>{const c=h('span','ip-chip ip-c-'+kind); if(dot) c.append(h('i')); c.append(document.createTextNode(text)); return c;};
 const sec=(title,...kids)=>{const s=h('section','ip-sec'); s.append(h('h4',null,title),...kids); return s;};
 const empty=(title,why)=>{const e=h('div','ip-empty'); e.append(h('b',null,title),h('p','ip-mut',why)); return e;};
 const pct=v=>Math.round(v*100)+'%';

 function funnel(rows){
  const max=Math.max(1,...rows.map(r=>r[2])), ol=h('ol','ip-rows');
  rows.forEach(([k,l,n],i)=>{
   const li=h('li','ip-row ip-f-'+k); li.append(h('span',null,l), bar(n?Math.max(.02,n/max):0), h('b',null,String(n)));
   const base=i===0?null:i>=6?rows[5]:rows[i-1];
   if(base) li.append(h('span','ip-mut',base[2]?`${Math.round(n/base[2]*100)}% of ${base[1].toLowerCase()}`:`none ${base[1].toLowerCase()} yet`));
   ol.append(li);});
  return sec('Funnel: found to won',ol);
 }
 function sourceLine(s){
  const li=h('li'); if(s.source) li.append(h('span','ip-tag',s.source));
  const url=safeUrl(s.url), label=s.title||s.url||'(no title)';
  if(url){const a=h('a',null,label); a.href=url; a.target='_blank'; a.rel='noopener noreferrer nofollow'; li.append(a);}
  else li.append(h('span','ip-plain',label+' (not a web address, so no link)'));
  li.append(h('span',s.ok?'ip-st-ok':'ip-st-bad',s.ok?'✓ link works':'✕ broken link'));
  return li;
 }
 function card(i,rank){
  const li=h('li','ip-idea'); li.setAttribute('data-id',i.id);
  const top=h('div','ip-top'), left=h('div'); left.append(h('span','ip-mut','#'+rank+' · '+i.id), h('p','ip-concept',i.concept));
  const sc=h('div','ip-score',i.score.toFixed(1)); sc.append(h('small',null,'score')); top.append(left,sc);
  const sl=stageName(i.stage), sk=(STAGE[i.stage]||[0,'mut'])[1];
  const chips=h('div','ip-chips'); chips.append(chip(sl,sk,true)); if(i.hot) chips.append(chip('🔥 Hot','hot')); if(i.world) chips.append(chip('World '+i.world,'mut'));
  const feats=h('div','ip-feats'); feats.setAttribute('aria-label','Score parts');
  i.feats.forEach(([l,v])=>{const f=h('div','ip-ft'); f.append(h('span',null,l),h('b',null,pct(v)),bar(v)); feats.append(f);});
  li.append(top,chips,feats);
  if(i.who||i.how){const dl=h('dl','ip-dl'); if(i.who) dl.append(h('dt',null,'Who pays'),h('dd',null,i.who)); if(i.how) dl.append(h('dt',null,'How it earns'),h('dd',null,i.how)); li.append(dl);}
  if(i.quote){const fig=h('figure','ip-quote'); fig.append(h('blockquote',null,'“'+i.quote+'”'),h('figcaption',null,'Quoted from source')); li.append(fig);}
  else li.append(h('p','ip-unproven','Unproven: no source quote shows anyone paying for this yet.'));
  if(i.blocked||i.stage==='blocked') li.append(h('p','ip-blocked','Blocked: '+(i.blocked||'no reason given')));
  if(i.licence) li.append(h('p','ip-mut','Licence: '+i.licence));
  if(i.result){const r=i.result; li.append(h('p',null,`Result: ${r.metric} ${r.before} → ${r.after} · ${r.won===true?'won':r.won===false?'lost':'still measuring'}`));}
  const ul=h('ul','ip-srcs'); i.sources.forEach(s=>ul.append(sourceLine(s)));
  li.append(h('p','ip-mut',i.sources.length?`Sources (${i.sources.length}, ${i.sources.filter(s=>s.ok).length} working)`:'No sources listed'),ul);
  return li;
 }
 function ideasSec(ideas,ui){
  const s=h('section','ip-sec'); s.append(h('h4',null,'Ideas, best score first'));
  const bar=h('div','ip-filter'), count=h('p','ip-mut'), ol=h('ol','ip-list'), more=h('button','ip-btn');
  count.setAttribute('aria-live','polite'); more.type='button';
  const present=Object.keys(STAGE).concat([...new Set(ideas.map(i=>i.stage))].filter(k=>!STAGE[k])).filter(k=>ideas.some(i=>i.stage===k));
  if(ui.stage!=='all'&&!present.includes(ui.stage)) ui.stage='all';
  const btn=(key,label,on,click)=>{const b=h('button','ip-btn',label); b.type='button'; b.dataset.k=key; b.setAttribute('aria-pressed',String(on)); b.addEventListener('click',click); return b;};
  const draw=()=>{
   const had=bar.contains(document.activeElement)?document.activeElement.dataset.k:null; // keep focus on the filter that was pressed
   bar.replaceChildren(btn('all',`All (${ideas.length})`,ui.stage==='all',()=>{ui.stage='all';ui.all=false;draw();}),
    ...present.map(k=>btn('s:'+k,`${stageName(k)} (${ideas.filter(i=>i.stage===k).length})`,ui.stage===k,()=>{ui.stage=k;ui.all=false;draw();})),
    btn('hot','🔥 Hot only',ui.hot,()=>{ui.hot=!ui.hot;ui.all=false;draw();}));
   if(had) [...bar.children].forEach(b=>{if(b.dataset.k===had) b.focus();});
   const list=ideas.filter(i=>(ui.stage==='all'||i.stage===ui.stage)&&(!ui.hot||i.hot)), shown=ui.all?list:list.slice(0,SHOW);
   count.textContent=list.length?`Showing ${shown.length} of ${plural(list.length,'idea')}`:'No idea matches these filters.';
   ol.replaceChildren(...shown.map(i=>card(i,ideas.indexOf(i)+1)));
   more.hidden=list.length<=SHOW; more.textContent=ui.all?'Show fewer':`Show all ${list.length} ideas`; more.setAttribute('aria-expanded',String(!!ui.all));
  };
  more.addEventListener('click',()=>{ui.all=!ui.all; draw();});
  draw(); s.append(bar,count,ol,more); return s;
 }
 function yieldSec(rows){
  if(!rows.length) return sec('Where ideas come from',h('p','ip-mut','No source counts yet.'));
  const box=h('div','ip-tbox'), t=h('table','ip-table'), head=h('tr'), body=h('tbody');
  box.tabIndex=0; box.setAttribute('role','region'); box.setAttribute('aria-label','Source yield table, scrolls sideways');
  ['Source','Budget','Finds','Planned','Wins','Yield'].forEach(x=>{const th=h('th',null,x); th.scope='col'; head.append(th);});
  rows.forEach(r=>{const tr=h('tr'); [r.name,r.budget,r.finds,r.planned,r.wins,r.yield<=1?pct(r.yield):r.yield.toFixed(2)].forEach(v=>tr.append(h('td',null,String(v)))); body.append(tr);});
  const th=h('thead'); th.append(head); t.append(th,body); box.append(t);
  return sec('Where ideas come from',box);
 }
 function weightsSec(w){
  const ol=h('ol','ip-rows'), max=Math.max(...w.map(x=>x[1]),.0001);
  w.forEach(([l,v])=>{const li=h('li','ip-row'); li.append(h('span',null,l),bar(v/max),h('b',null,pct(v))); ol.append(li);});
  return sec('How the score is weighted',ol);
 }
 function notesSec(n){
  if(!n.length) return sec('Run notes',h('p','ip-mut','No notes from the last run.'));
  const ul=h('ul','ip-notes'); n.forEach(x=>ul.append(h('li',null,x))); return sec('Run notes',ul);
 }

 // view: {status:'loading'|'error'|'missing'|'ok', doc, message, reload}
 function render(root,view,ui){
  ui=ui||root.__ipui||(root.__ipui={stage:'all',hot:false,all:false});
  addCss(); root.classList.add('ip'); root.setAttribute('aria-busy',String(view.status==='loading')); root.replaceChildren();
  const head=h('div','ip-head'), title=h('h3',null,'Idea pipeline'), when=h('span','ip-age'); head.append(title,when);
  if(view.reload){const r=h('button','ip-btn','Refresh'); r.type='button';
   r.addEventListener('click',()=>{if(r.disabled) return; r.disabled=true; r.textContent='Refreshing…'; view.reload(); // one refresh per 5 s
    setTimeout(()=>{r.disabled=false; r.textContent='Refresh';},5000);}); head.append(r);}
  root.append(head,h('p','ip-note','How the money scout finds ideas, scores them and checks each one against real sources before we build.'));
  if(view.status==='loading'){when.textContent='Loading…'; ['w8','w6','tall','tall'].forEach(c=>root.append(h('div','ip-sk '+c))); return;}
  if(view.status==='error'){when.textContent='Not loaded'; when.classList.add('stale');
   const x=h('div','ip-fail',"Couldn't load the idea file."+(view.message?' '+view.message:''));
   if(view.reload){const b=h('button','ip-btn','Try again'); b.type='button'; b.addEventListener('click',()=>view.reload()); x.append(b);} root.append(x); return;}
  if(view.status!=='ok'||!view.doc){when.textContent='No file yet'; when.classList.add('stale');
   root.append(empty('No idea file yet','The money scout writes 00-hq/status/money-scout.json after its first run. This box fills in then.')); return;}
  const d=view.doc, a=age(d.at); when.textContent=a.text; when.classList.toggle('stale',a.stale);
  if(d.at) when.title=d.at;
  root.append(funnel(d.funnel));
  root.append(d.ideas.length?ideasSec(d.ideas,ui):sec('Ideas',empty('No ideas yet','The last run found nothing worth a card. The next run tries again.')));
  root.append(yieldSec(d.sources),weightsSec(d.weights),notesSec(d.notes));
 }

 // Standalone page: <main id="ip-root" data-src="../status/money-scout.json">
 function mountPage(root){
  const src=root.getAttribute('data-src')||'../status/money-scout.json';
  const load=()=>{
   render(root,{status:'loading'}); const ac=new AbortController(), timer=setTimeout(()=>ac.abort(),10000);
   fetch(src,{cache:'no-store',signal:ac.signal,credentials:'same-origin'})
    .then(r=>{if(r.status===404) return null; if(!r.ok) throw new Error('The server said '+r.status+'.'); return r.text();})
    .then(t=>render(root,t==null?{status:'missing',reload:load}:{status:'ok',doc:normalize(t),reload:load}))
    .catch(e=>render(root,{status:'error',reload:load,message:e&&e.name==='AbortError'?'It took longer than 10 s.':e instanceof SyntaxError?'The file is not valid JSON.':String(e&&e.message||e).slice(0,160)}))
    .finally(()=>clearTimeout(timer));
  };
  load();
 }
 // CEO Room: dataset money_scout (the uploaded JSON file); the card mounts itself at the top of the Work tab.
 function mountDash(){
  const host=document.getElementById('work')||document.getElementById('ceo-room'); if(!host) return;
  dash.loader('money_scout',{description:'00-hq/status/money-scout.json from the money scout run (one object); this checks it and wraps it as one row.',
   fn:({answer})=>[normalize(answer)]});
  const card=h('div','kx-card'); card.id='ideas'; host.prepend(card);
  let last=null;
  const reload=()=>{try{dash.refresh('money_scout');}catch(_){}};
  const draw=()=>{
   const r=dash.data('money_scout')||{status:'missing'}; const key=r.status+'|'+(r.data&&r.data.length);
   if(key===last&&r.status!=='ok') return;
   if(r.status==='ok'){if(card.__raw===r.data) return; card.__raw=r.data; let doc;
    try{doc=normalize(Array.isArray(r.data)?r.data[0]:r.data);}catch(e){render(card,{status:'error',message:'The file is not in the expected shape.',reload}); last=key; return;}
    render(card,{status:'ok',doc,reload});}
   else{card.__raw=null; render(card,{status:r.status==='loading'?'loading':r.status==='error'?'error':'missing',reload});}
   last=key;
  };
  dash.onData(draw);
 }
 window.kxIdeas={normalize,safeUrl,render,age};
 // The CEO Room loads this at the end of its page, so its markup is there now and the dataset loader registers at once.
 if(window.dash&&typeof dash.loader==='function'&&!document.getElementById('ip-root')) mountDash();
 else{const start=()=>{const root=document.getElementById('ip-root'); if(root) mountPage(root);};
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',start); else start();}
})();
