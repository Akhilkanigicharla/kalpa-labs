/* CEO Room · every agent in the company (Akhil, 12 Nov 2026: "update ceo dashboard with all the agents").
   Reads the `registry` dataset (00-hq/tools/registry_json.js from 00-hq/agents/registry.js) and draws the
   "All agents" card on the AI team page: counts, filters, search, and a detail panel per agent.
   Data values are shown with textContent only.
   Repo copy of the live artifact file files/team.js, read 17 Dec 2026 (it had no repo copy), plus two audit fixes:
   search waits 200 ms after typing stops (UX 7) and a failed load offers Retry (UX 20). Publish this file as team.js. */
(function(){
 const STATES=['ready','on call','needs you','planned'];
 dash.calc('registry_counts',{inputs:['registry'],title:'Agents by how they run',
  description:'Every agent in the registry counted by state: ready (a program or n8n runs it), on call (Claude runs it), needs you, planned.',
  fn:(registry)=>[{state:'all',n:registry.length},...STATES.map(state=>({state,n:registry.filter(a=>a.state===state).length}))]});

 const WORLD={hq:['HQ','var(--kv-c7)'],b1:['BotBhai','var(--kv-c2)'],b2:['JobCard','var(--kv-c3)'],b3:['Kits','var(--kv-c0)'],
  b4:['Tab Lifeboat','var(--kv-c4)'],b5:['Deals','var(--kv-c1)'],b6:['Ledger Peaks','var(--kv-c5)'],b7:['Trading Lab','var(--kv-c6)']};
 const LOOK={ready:['p-ok','Ready: runs by itself'],'on call':['','On call: runs when needed'],'needs you':['p-warn','Needs you'],planned:['','Planned']};
 const RUNS={code:'A program in the repo',n8n:'An n8n workflow',claude:'The free builder, or Claude when you ask',human:'Akhil (the agents prepare it)',planned:'Not built yet'};
 const SHOW=36, NS='http://www.w3.org/2000/svg';
 const h=(tag,cls,t)=>{const e=document.createElement(tag); if(cls) e.className=cls; if(t!=null) e.textContent=t; return e;};
 const s=(tag,a,p)=>{const e=document.createElementNS(NS,tag); for(const k in a) e.setAttribute(k,a[k]); if(p) p.append(e); return e;};
 const sel={world:'all',state:'all',q:'',all:false,picked:null};

 const css=document.createElement('style');
 css.textContent=`
#allagents .aa-sum{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,7.5rem),1fr));gap:var(--cds-gap-sm)}
#allagents .aa-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,13.5rem),1fr));gap:var(--cds-gap-sm)}
#allagents .aa-a{all:unset;box-sizing:border-box;cursor:pointer;display:flex;gap:.6rem;align-items:center;min-height:56px;padding:.5rem .6rem;border-radius:14px;border:1px solid var(--color-border-line);background:var(--color-panel);min-width:0}
#allagents .aa-a:focus-visible{outline:2px solid var(--kx-a);outline-offset:2px}
#allagents .aa-a[aria-pressed=true]{outline:2px solid var(--kx-a)}
#allagents .aa-a svg{width:34px;height:40px;flex:none}
#allagents .aa-a .nm{font-weight:600;overflow-wrap:anywhere;line-height:1.2}
#allagents .aa-a .sm{font-size:var(--cds-font-size-caption);color:var(--color-fg-muted);overflow-wrap:anywhere}
#allagents .aa-empty{color:var(--color-fg-muted);padding:1rem 0}
#allagents .aa-det{border-radius:var(--r);border:1px solid var(--color-border-line);padding:var(--cds-pad-md);display:flex;flex-direction:column;gap:.5rem;background:var(--tint)}
#allagents .aa-det[hidden]{display:none}
#allagents .aa-det h4{margin:0;font-size:var(--cds-font-size-heading);font-weight:600;overflow-wrap:anywhere}
#allagents .aa-det p{margin:0;overflow-wrap:anywhere}
#allagents .kx-btn{min-height:44px}
@media (prefers-reduced-motion:no-preference){#allagents .aa-on .aa-eye{animation:aa-blink 4s infinite;transform-box:fill-box;transform-origin:center}
 @keyframes aa-blink{0%,92%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}}`;
 document.head.append(css);

 // a small Kalpa helper bot in the agent's world colour (same look as the website's tree robots)
 function bot(col,state){const v=s('svg',{viewBox:'-17 -40 34 42','aria-hidden':'true'}), ink='var(--color-fg)';
  s('rect',{x:-9,y:-20,width:18,height:16,rx:6,fill:col,stroke:ink,'stroke-width':1,opacity:state==='planned'?.45:1},v);
  s('rect',{x:-5,y:-16,width:10,height:7,rx:3,fill:'#F7F1E1',opacity:.9},v);
  s('path',{d:'M0-30v-5',stroke:ink,'stroke-width':1.2},v); s('circle',{cx:0,cy:-36,r:2.4,fill:'var(--kv-gold)'},v);
  s('rect',{x:-11,y:-32,width:22,height:13,rx:6,fill:'#F7F1E1',stroke:ink,'stroke-width':1},v);
  s('rect',{x:-8,y:-29.5,width:16,height:8,rx:3.5,fill:'#16201B'},v);
  const g=s('g',{class:'aa-eye'},v); [-3.5,3.5].forEach(x=>s('rect',{x:x-1.4,y:-27.5,width:2.8,height:3.6,rx:1.4,fill:'#9FE3C2'},g));
  s('rect',{x:-7,y:-4,width:5,height:5,rx:2,fill:ink,opacity:.7},v); s('rect',{x:2,y:-4,width:5,height:5,rx:2,fill:ink,opacity:.7},v);
  return v;}

 // UX 20 (17 Dec audit): a failed box says so and offers Retry, never a dead end
 const failBox=(...ids)=>{const x=h('div','kx-fail',"Couldn't load this."); const b=h('button','kx-btn','Retry'); b.type='button';
  b.addEventListener('click',()=>{b.disabled=true; b.textContent='Loading…'; ids.forEach(id=>{try{dash.refresh(id);}catch(_){}});}); x.append(b); return x;};

 function chips(box,key,opts){box.replaceChildren(...opts.map(([val,label])=>{const b=h('button','kx-btn',label); b.type='button';
  b.setAttribute('aria-pressed',String(sel[key]===val)); b.addEventListener('click',()=>{sel[key]=val; sel.all=false; draw();}); return b;}));}

 function draw(){
  const card=document.getElementById('allagents'); if(!card||card.closest('[hidden]')) return;
  const d=dash.data('registry'), grid=document.getElementById('aa-grid'), sum=document.getElementById('aa-sum');
  if(d.status!=='ok'){ if(d.status==='error') grid.replaceChildren(failBox('registry')); return; }
  const c=dash.data('registry_counts');
  sum.replaceChildren(...['all',...STATES].map(st=>{const f=h('div','kx-fact'); f.append(h('div','k',st==='all'?'All agents':(LOOK[st]||[0,st])[1]));
   const n=h('div','kx-count',c.status==='ok'?String((c.data.find(r=>r.state===st)||{}).n??'—'):'—');
   n.setAttribute('data-source','registry_counts'); n.setAttribute('data-field','n'); n.setAttribute('data-where','state='+encodeURIComponent(st)); f.append(n); return f;}));
  const rows=d.data;
  chips(document.getElementById('aa-worlds'),'world',[['all','Every world'],...Object.entries(WORLD).map(([k,[n]])=>[k,n+' · '+rows.filter(r=>r.world===k).length])]);
  chips(document.getElementById('aa-states'),'state',[['all','Any state'],...STATES.map(st=>[st,(LOOK[st]||[0,st])[1]])]);
  const q=sel.q.toLowerCase();
  const list=rows.filter(r=>(sel.world==='all'||r.world===sel.world)&&(sel.state==='all'||r.state===sel.state)&&
   (!q||(r.name+' '+r.id+' '+r.team+' '+r.mission+' '+r.tools).toLowerCase().includes(q)));
  document.getElementById('aa-count').textContent=list.length===rows.length?`Showing all ${rows.length} agents`:`${list.length} of ${rows.length} agents match`;
  const shown=sel.all?list:list.slice(0,SHOW);
  grid.replaceChildren(...(shown.length?shown.map(r=>{const [wn,col]=WORLD[r.world]||[r.world,'var(--kx-a)'];
   const b=h('button','aa-a'+(r.state==='ready'||r.state==='on call'?' aa-on':'')); b.type='button'; b.dataset.key=r.id; b.setAttribute('aria-pressed',String(sel.picked===r.id));
   b.setAttribute('aria-label',`${r.name}, ${wn}, ${(LOOK[r.state]||[0,r.state])[1]}`);
   const info=h('div'); info.style.minWidth='0'; const nm=h('div','nm',r.name); nm.setAttribute('data-source','registry'); nm.setAttribute('data-field','name'); nm.setAttribute('data-where','id='+encodeURIComponent(r.id));
   const st=h('span','kx-pill '+((LOOK[r.state]||[''])[0])); st.append(document.createElement('i'),document.createTextNode(r.state));
   info.append(nm,h('div','sm',wn+' · '+r.team),st); b.append(bot(col,r.state),info);
   b.addEventListener('click',()=>{sel.picked=sel.picked===r.id?null:r.id; draw(); const det=document.getElementById('aa-det'); if(!det.hidden) det.scrollIntoView({block:'nearest'});}); return b;})
   :[h('p','aa-empty','No agent matches. Try another word, or tap "Every world".')]));
  const more=document.getElementById('aa-more'); more.hidden=list.length<=SHOW; more.textContent=sel.all?'Show fewer':`Show all ${list.length}`; more.setAttribute('aria-expanded',String(sel.all));
  const det=document.getElementById('aa-det'), r=rows.find(x=>x.id===sel.picked); det.hidden=!r; if(!r) return;
  const [wn]=WORLD[r.world]||[r.world]; const where='id='+encodeURIComponent(r.id);
  const line=(k,f,val)=>{const p=h('p'); p.append(h('b',null,k+': ')); const v=h('span',null,val!=null?val:(r[f]===''||r[f]==null?'—':String(r[f]))); if(f){v.setAttribute('data-source','registry'); v.setAttribute('data-field',f); v.setAttribute('data-where',where);} p.append(v); return p;};
  const close=h('button','kx-btn','Close'); close.type='button'; close.addEventListener('click',()=>{sel.picked=null; draw();});
  det.replaceChildren(h('h4',null,r.name+' · '+wn), line('Job','mission'), line('Starts when','trigger'), line('Runs as',null,RUNS[r.runs_as]||r.runs_as),
   line('Goal','kpi'), line('Checked by','validator'), line('Checks','checks'), line('Tools','tools'), line('Claude tokens a day','tokens'), line('Code','code'), line('Team','team'), line('Id','id'), close);
 }
 // UX 7 (17 Dec audit): redraw the whole roster once typing stops, not on every key
 let qT; document.getElementById('aa-q').addEventListener('input',e=>{clearTimeout(qT); const v=String(e.target.value||'').slice(0,80);
  qT=setTimeout(()=>{sel.q=v; sel.all=false; draw();},200);});
 document.getElementById('aa-more').addEventListener('click',()=>{sel.all=!sel.all; draw();});
 document.getElementById('tab-team').addEventListener('click',()=>requestAnimationFrame(draw));
 dash.onData(draw);
})();
