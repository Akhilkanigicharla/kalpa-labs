// CEO Room parts that only the live page loads (company.js, tree.js, team.js): dashboards audit, 17 Dec 2026.
// UX 20: a failed box offers a 44 px Retry that re-asks its dataset; UX 7: the All agents search waits for typing to stop.
// Runs each file in Chromium at 390 px (light + dark) with a stand-in dashboard runtime. Usage: node 00-hq/design/ceo-room-parts.test.js
const fs = require('fs'), path = require('path'), assert = require('assert');
const { chromium } = require('playwright');
const read = f => fs.readFileSync(path.join(__dirname, f), 'utf8');
const page = read('ceo-room-dashboard.html'), css = page.slice(page.indexOf('<style>'), page.indexOf('</style>') + 8);
const markup = `<div class="kx" id="ceo-room"><button id="tab-team" type="button">Team</button>
 <div class="kx-card" id="company"><div id="co-sum"></div><div id="co-list"></div></div>
 <div class="kx-card" id="realtree"><div id="rt-sum"></div><div id="rt-svg"></div><div id="rt-list"></div></div>
 <div class="kx-card" id="allagents"><div id="aa-sum"></div><div id="aa-worlds"></div><div id="aa-states"></div>
  <input id="aa-q" maxlength="80"><p id="aa-count"></p><div id="aa-grid"></div><button id="aa-more" class="kx-btn" type="button">More</button><div id="aa-det" hidden></div></div></div>`;
const registry = Array.from({ length: 50 }, (_, i) => ({ id: 'b1.a' + i, name: 'Agent ' + i, world: 'b1', team: 'sales', state: i % 2 ? 'ready' : 'planned',
  mission: 'Job ' + i, tools: '', runs_as: 'code', trigger: '', kpi: '', validator: '', checks: '', tokens: 0, code: '' }));
const stub = fail => `window.__refreshed=[];window.__draws=0;(function(){const calcs={},subs=[];const FAIL=new Set(${JSON.stringify(fail)});const FX={registry:${JSON.stringify(registry)}};
window.dash={data(id){if(calcs[id]){const c=calcs[id];const ins=c.inputs.map(i=>dash.data(i));if(ins.some(x=>x.status!=='ok'))return{status:ins.some(x=>x.status==='error')?'error':'loading',data:[]};return{status:'ok',data:c.fn(...ins.map(x=>x.data))};}
if(FAIL.has(id))return{status:'error',data:[]};return FX[id]?{status:'ok',data:FX[id]}:{status:'loading',data:[]};},
onData(fn){subs.push(fn);fn();},calc(id,o){calcs[id]=o;},loader(){},refresh(id){__refreshed.push(id);},setLink(){},colors:[]};})();`;
const html = (scheme, fail) => `<!doctype html><html><head><meta name=viewport content="width=device-width"><style>:root{color-scheme:${scheme};--color-fg:light-dark(#1f1e1b,#ece9e1);
--color-fg-muted:light-dark(#6b675e,#a8a397);--color-bg:light-dark(#faf8f3,#191815);--color-panel:light-dark(#fff,#23221e);--color-border-line:light-dark(#e6e1d6,#3a3833);--color-bad:#b3261e;
--cds-font-size-caption:12px;--cds-font-size-body:14px}body{margin:0;padding:12px;background:var(--color-bg)}</style>${css}</head><body><div id="dash-root">${markup}</div>
<script>${stub(fail)}</script><script>${read('ceo-room-company.js')}</script><script>${read('ceo-room-tree.js')}</script><script>${read('ceo-room-team.js')}</script></body></html>`;

(async () => {
  const b = await chromium.launch(); let fails = 0;
  for (const scheme of ['light', 'dark']) {
    const p = await b.newPage({ viewport: { width: 390, height: 844 }, colorScheme: scheme, hasTouch: true, isMobile: true });
    const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    try {
      await p.setContent(html(scheme, ['company', 'roadmap', 'registry']));
      for (const [box, id] of [['#co-list', 'company'], ['#rt-svg', 'roadmap'], ['#aa-grid', 'registry']]) {
        const r = p.locator(box + ' .kx-fail button');
        assert.match(await p.locator(box + ' .kx-fail').textContent(), /Couldn't load this/, box + ' says what failed');
        const bb = await r.boundingBox(); assert.ok(bb.height >= 44 && bb.width >= 44, box + ' Retry ≥ 44 px');
        await r.tap();
        assert.ok((await p.evaluate(() => __refreshed)).includes(id), box + ' Retry re-asks ' + id);
        assert.ok(await r.isDisabled(), box + ' Retry rests while loading');
      }
      await p.setContent(html(scheme, []));
      assert.match(await p.textContent('#aa-count'), /Showing all 50 agents/, 'all agents first');
      await p.locator('#aa-q').pressSequentially('zzz', { delay: 30 });
      assert.match(await p.textContent('#aa-count'), /Showing all 50/, 'no redraw while typing');
      await p.waitForTimeout(300);
      assert.match(await p.textContent('#aa-count'), /0 of 50 agents match/, 'search applies after typing stops');
      assert.match(await p.textContent('#aa-grid'), /No agent matches/, 'empty search says so');
      assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), 'no sideways scroll');
      assert.deepStrictEqual(errs, [], 'no console errors');
      console.log('PASS', scheme);
    } catch (e) { fails++; console.log('FAIL', scheme, e.message, errs.slice(0, 3)); }
    await p.close();
  }
  await b.close(); process.exit(fails ? 1 : 0);
})();
