/* CEO Room · the Kalpavruksha tree, grown from real work (11 Dec 2026, Akhil: "the tree showing no progress").
   The old tree only counted Kingdom quests Akhil ticked by hand (9 of 85), so it never moved. This one grows from
   00-hq/ROADMAP.md (the `roadmap` dataset, refreshed by the build sprint every 2 h): every world is a branch, its
   leaves are finished roadmap items, and fresh leaves are items finished in the last 7 days. Loaded as files/tree.js. */
(function(){
 const W={hq:'HQ',b1:'BotBhai',b2:'Mobile app',b3:'Exam kits',b4:'Tab Lifeboat',b5:'Telugu deals',b6:'AI FinOps',b7:'Trading Lab',b8:'Micro-apps'};
 const ORDER=['b1','b2','b3','b4','b5','b6','b7','b8'];
 const norm=w=>{w=String(w||'').toLowerCase().split('+')[0].trim(); return W[w]&&w!=='hq'?w:'hq';};
 dash.calc('tree_worlds',{inputs:['roadmap'],title:'Real progress per world',
  description:'Roadmap items (agent + yours) per world: done, total, and done in the last 7 days by their done date. Mixed worlds like b1+b2 count for the first one; design, growth and all count for HQ.',
  fn:(roadmap)=>{const week=new Date(Date.now()-7*864e5).toISOString().slice(0,10); const m={};
   ['hq',...ORDER].forEach(k=>m[k]={world:k,name:W[k],done:0,total:0,week:0});
   roadmap.forEach(r=>{const o=m[norm(r.world)]; o.total++; if(r.status==='done'){o.done++; if(r.done_on&&r.done_on>=week) o.week++;}});
   return Object.values(m).map(o=>({...o,pct:o.total?Math.round(o.done/o.total*100):0}));}});
 const NS='http://www.w3.org/2000/svg', KV=['var(--kv-c2)','var(--kv-c3)','var(--kv-c0)','var(--kv-c4)','var(--kv-c1)','var(--kv-c5)','var(--kv-c6)','var(--kv-c7)'];
 const s=(tag,a,p)=>{const e=document.createElementNS(NS,tag); for(const k in a) e.setAttribute(k,a[k]); if(p) p.append(e); return e;};
 const h=(tag,cls,t)=>{const e=document.createElement(tag); if(cls) e.className=cls; if(t!=null) e.textContent=t; return e;};
 // UX 20 (17 Dec audit): a failed box says so and offers Retry, never a dead end
 const failBox=(...ids)=>{const x=h('div','kx-fail',"Couldn't load this."); const b=h('button','kx-btn','Retry'); b.type='button';
  b.addEventListener('click',()=>{b.disabled=true; b.textContent='Loading…'; ids.forEach(id=>{try{dash.refresh(id);}catch(_){}});}); x.append(b); return x;};
 const reduce=!!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches);
 const css=document.createElement('style');
 css.textContent=`
#realtree .rt-svg{display:block;width:100%;max-width:560px;margin:0 auto;height:auto}
#realtree .rt-lab{font:600 11px var(--font-anthropic-sans);fill:var(--color-fg)}
#realtree .rt-sub{font:500 10px var(--font-anthropic-sans);fill:var(--color-fg-muted)}
#realtree .rt-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,15rem),1fr));gap:var(--cds-gap-sm)}
#realtree .rt-row{display:flex;flex-direction:column;gap:.3rem;padding:.6rem .7rem;border-radius:14px;background:var(--tint);min-width:0}
#realtree .rt-top{display:flex;justify-content:space-between;gap:.5rem}
#realtree .rt-top b{font-weight:600;overflow-wrap:anywhere}
@media (prefers-reduced-motion:no-preference){#realtree .rt-fresh{animation:rt-glow 2.4s ease-in-out infinite}@keyframes rt-glow{0%,100%{opacity:.55}50%{opacity:1}}}`;
 document.head.append(css);
 function leaves(g,cx,cy,n,fresh,col){ // up to 18 leaves around a branch tip; fresh ones glow gold
  const show=Math.min(18,n), fr=Math.min(show,fresh);
  for(let i=0;i<show;i++){const a=i*2.399, r=6+3.2*Math.sqrt(i); const x=cx+Math.cos(a)*r, y=cy+Math.sin(a)*r*.8;
   s('ellipse',{cx:x.toFixed(1),cy:y.toFixed(1),rx:4.6,ry:3,transform:`rotate(${(a*57.3%180).toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})`,
    fill:i<fr?'var(--kv-gold)':col,class:i<fr?'rt-fresh':'',opacity:i<fr?1:.9},g);}
  if(!n) s('circle',{cx,cy,r:4,fill:'none',stroke:col,'stroke-dasharray':'2 2'},g);
 }
 function draw(){
  const card=document.getElementById('realtree'); if(!card) return;
  const d=dash.data('tree_worlds'), box=document.getElementById('rt-svg'), list=document.getElementById('rt-list'), sum=document.getElementById('rt-sum');
  if(d.status!=='ok'){ if(d.status==='error') box.replaceChildren(failBox('roadmap')); return; }
  const rows=Object.fromEntries(d.data.map(r=>[r.world,r])), all=d.data.reduce((a,r)=>({done:a.done+r.done,total:a.total+r.total,week:a.week+r.week}),{done:0,total:0,week:0});
  sum.replaceChildren(); const t1=h('span',null,String(all.done)); t1.setAttribute('data-source','tree_worlds'); t1.setAttribute('data-field','done');
  sum.append(t1,document.createTextNode(` of ${all.total} roadmap items finished across 9 worlds · ${all.week} in the last 7 days (gold leaves; +N on a branch = finished this week).`));
  const svg=s('svg',{viewBox:'0 0 360 330',class:'rt-svg',role:'img','aria-label':'Kalpavruksha tree: HQ trunk, one branch per world, leaves are finished roadmap items'});
  const hq=rows.hq; const tx=180, base=318, top=170;
  s('path',{d:`M${tx-16},${base} C${tx-10},${top+60} ${tx-8},${top+20} ${tx-3},${top} L${tx+3},${top} C${tx+8},${top+20} ${tx+10},${top+60} ${tx+16},${base} Z`,fill:'var(--kv-bark)'},svg);
  s('ellipse',{cx:tx,cy:base+2,rx:46,ry:6,fill:'var(--kv-bark)',opacity:.25},svg);
  ORDER.forEach((k,i)=>{const r=rows[k]; // two tiers so labels never touch: even branches high, odd branches low
   const ox=tx, oy=top+12, ex=40+i*40, ey=i%2?132:62;
   const col=KV[i%8], g=s('g',{},svg);
   s('path',{d:`M${ox},${oy} Q${(ox+ex)/2},${Math.min(oy,ey)-10} ${ex.toFixed(1)},${ey.toFixed(1)}`,stroke:'var(--kv-bark)','stroke-width':4+Math.round(r.pct/25),fill:'none','stroke-linecap':'round'},g);
   leaves(g,ex,ey,Math.round(r.done/3),Math.ceil(r.week/3),col);
   const lab=s('text',{x:ex.toFixed(1),y:(ey+(ey<120?-16:24)).toFixed(1),'text-anchor':'middle',class:'rt-lab'},g); lab.textContent=r.name;
   const sub=s('text',{x:ex.toFixed(1),y:(ey+(ey<120?-5:35)).toFixed(1),'text-anchor':'middle',class:'rt-sub'},g); sub.textContent=r.pct+'%'+(r.week?' · +'+r.week:'');});
  leaves(s('g',{},svg),tx,top+6,Math.round(hq.done/6),Math.ceil(hq.week/6),'var(--kv-leaf)');
  const hl=s('text',{x:tx,y:base-30,'text-anchor':'middle',class:'rt-lab',fill:'#F4EEDC'},svg); hl.setAttribute('style','fill:#F4EEDC'); hl.textContent='HQ '+hq.pct+'%';
  box.replaceChildren(svg);
  list.replaceChildren(...['hq',...ORDER].map((k,i)=>{const r=rows[k], where='world='+k; const row=h('div','rt-row'); row.dataset.key=k;
   const top=h('div','rt-top'); top.append(h('b',null,r.name)); const p=h('span','kx-sub',r.pct+'%'); p.setAttribute('data-source','tree_worlds'); p.setAttribute('data-field','pct'); p.setAttribute('data-where',where); top.append(p);
   const bar=h('div','kx-bar'); bar.style.setProperty('--c',k==='hq'?'var(--kv-leaf)':KV[(i-1+8)%8]); const sp=h('span'); bar.append(sp); requestAnimationFrame(()=>{sp.style.transform='translateX('+(Math.min(100,r.pct)-100)+'%)';});
   const line=h('span','kx-sub'); const dn=h('span',null,String(r.done)); dn.setAttribute('data-source','tree_worlds'); dn.setAttribute('data-field','done'); dn.setAttribute('data-where',where);
   const wk=h('span',null,String(r.week)); wk.setAttribute('data-source','tree_worlds'); wk.setAttribute('data-field','week'); wk.setAttribute('data-where',where);
   line.append(dn,document.createTextNode(' of '+r.total+' items done · '),wk,document.createTextNode(' in the last 7 days'));
   row.append(top,bar,line); return row;}));
 }
 dash.onData(draw);
 const tab=document.getElementById('tab-game'); if(tab) tab.addEventListener('click',()=>requestAnimationFrame(draw));
})();
