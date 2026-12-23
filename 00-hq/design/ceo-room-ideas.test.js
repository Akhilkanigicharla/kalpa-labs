// Idea pipeline (money scout) check: the standalone page 00-hq/design/idea-pipeline.html and the CEO Room card from
// ceo-room-ideas.js, in Chromium at 390 px with touch, plus reduced motion. Data: 00-hq/status/money-scout.sample.json
// with hostile rows added (a <script> concept, javascript: and data: links), a missing file, an empty file, bad JSON and
// a slow answer. Usage: node 00-hq/design/ceo-room-ideas.test.js   (NODE_PATH must reach playwright@1.56.0)
const fs = require('fs'), path = require('path'), assert = require('assert');
const { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..', '..');
const SAMPLE = JSON.parse(fs.readFileSync(path.join(ROOT, '00-hq/status/money-scout.sample.json'), 'utf8'));
const HOSTILE = JSON.parse(JSON.stringify(SAMPLE));
HOSTILE.ideas.push(
  { id: 'MS-9001', concept: '<script>window.pwned=1</script>Sample hostile concept', world: 'b4', score: 12, hot: false, stage: 'new',
    features: { demand: 2, revenue: -1, competition: 'x' }, money_quote: '<img src=x onerror="window.pwned=2">',
    sources: [{ source: 'github', url: 'javascript:window.pwned=3', title: 'Bad link one', ok: true },
      { source: 'reels', url: ' JaVaScRiPt:alert(1)', title: 'Bad link two', ok: false },
      { source: 'hn', url: 'data:text/html,<script>window.pwned=4</script>', title: 'Bad link three', ok: false }] },
  { id: 'MS-9002', concept: 'Sample very long concept '.repeat(12) + 'Supercalifragilisticexpialidocious'.repeat(4), world: 'b9', score: 'NaN',
    stage: 'mystery', features: {}, sources: 'not a list', result: { metric: 'signups', before: 1, after: 2, won: true } });
for (let i = 1; i <= 3; i++) HOSTILE.ideas.push({ id: 'MS-95' + i, concept: 'Sample filler idea ' + i, world: 'hq', score: 5 - i, stage: 'new', sources: [] });
const TOTAL = HOSTILE.ideas.length; // 15: more than the 12 shown at first

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.woff': 'font/woff', '.woff2': 'font/woff2' };
async function open(b, answer, opts = {}) {
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, reducedMotion: opts.motion || 'no-preference' });
  await ctx.route('http://kalpa.test/**', async r => {
    const p = new URL(r.request().url()).pathname;
    if (p === '/00-hq/status/money-scout.json') {
      const a = typeof answer === 'function' ? answer() : answer;
      if (opts.delay) await new Promise(res => setTimeout(res, opts.delay));
      return a.status ? r.fulfill({ status: a.status, body: 'nope' }) : r.fulfill({ contentType: 'application/json', body: a.body });
    }
    const f = path.join(ROOT, p);
    if (!f.startsWith(ROOT) || !fs.existsSync(f)) return r.fulfill({ status: 404, body: '' });
    return r.fulfill({ contentType: TYPES[path.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) });
  });
  const pg = await ctx.newPage(), errs = [];
  pg.on('pageerror', e => errs.push(String(e))); pg.on('console', m => m.type() === 'error' && errs.push(m.text()));
  await pg.goto('http://kalpa.test/00-hq/design/idea-pipeline.html');
  return { pg, ctx, errs };
}
const ok = body => ({ body: JSON.stringify(body) });

// WCAG AA: every text node's colour against the solid background behind it (alpha blended up the tree), via canvas.
const contrastFails = pg => pg.evaluate(() => {
  const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = c => { const m = /^color\(srgb ([-\d.e]+) ([-\d.e]+) ([-\d.e]+)(?: \/ ([\d.e]+))?\)$/.exec(c); if (m) return [m[1] * 255, m[2] * 255, m[3] * 255, m[4] == null ? 1 : +m[4]];
    cv.clearRect(0, 0, 1, 1); cv.fillStyle = '#000'; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1); const d = cv.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const over = (top, bot) => [0, 1, 2].map(i => top[i] * top[3] + bot[i] * (1 - top[3])).concat(1);
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const bgOf = el => { const layers = []; for (let e = el; e; e = e.parentElement) { const c = rgba(getComputedStyle(e).backgroundColor); if (c[3] > 0) layers.push(c); if (c[3] >= 1) break; }
    return layers.reverse().reduce((acc, c) => over(c, acc), [255, 255, 255, 1]); };
  const out = [];
  document.querySelectorAll('#ip-root *, #ideas *').forEach(el => {
    if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || !el.getClientRects().length || el.closest('[disabled]')) return;
    const bg = bgOf(el), fg = over(rgba(cs.color), bg), L = [lum(fg), lum(bg)].sort((a, b) => b - a), ratio = (L[0] + .05) / (L[1] + .05);
    const large = parseFloat(cs.fontSize) >= 24 || (parseFloat(cs.fontSize) >= 18.66 && +cs.fontWeight >= 700);
    if (ratio < (large ? 3 : 4.5)) out.push(`${el.className || el.tagName} "${el.textContent.trim().slice(0, 30)}" ${ratio.toFixed(2)}`);
  });
  return out;
});

(async () => {
  const b = await chromium.launch(); let fails = 0;
  const check = async (name, fn) => { try { await fn(); console.log('ok  ', name); } catch (e) { fails++; console.error('FAIL', name, '\n  ', e.message); } };

  for (const motion of ['no-preference', 'reduce']) {
    await check(`page renders the sample at 390 px (${motion})`, async () => {
      const { pg, ctx, errs } = await open(b, ok(HOSTILE), { motion });
      await pg.waitForSelector('.ip-idea');
      assert.strictEqual(await pg.locator('.ip-idea').count(), 12, 'first 12 ideas shown');
      await pg.getByRole('button', { name: `Show all ${TOTAL} ideas` }).tap();
      assert.strictEqual(await pg.locator('.ip-idea').count(), TOTAL, 'Show all shows every idea');
      for (const i of HOSTILE.ideas) assert.strictEqual(await pg.locator(`.ip-idea[data-id="${i.id}"]`).count(), 1, 'row for ' + i.id);
      assert.deepStrictEqual(await pg.locator('.ip-idea').evaluateAll(n => n.map(x => x.dataset.id)).then(a => a.slice(0, 2)), ['MS-0007', 'MS-0003'], 'best score first');
      assert.strictEqual(await pg.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, 'no sideways scroll');
      assert.strictEqual(await pg.locator('.ip-rows').first().locator('li').count(), 8, 'funnel has 8 stages');
      assert.match(await pg.locator('.ip-rows').first().textContent(), /Found.*140.*Carded.*64.*46% of found/s, 'funnel numbers and conversion');
      assert.strictEqual(await pg.locator('.ip-table tbody tr').count(), SAMPLE.sources.length, 'source yield rows');
      assert.match(await pg.locator('#ip-root').textContent(), /How the score is weighted.*Demand.*25%.*Proof.*10%/s, 'weights shown');
      assert.strictEqual(await pg.locator('.ip-notes li').count(), 2, 'notes shown');
      const quoted = HOSTILE.ideas.filter(i => i.money_quote).length;
      assert.strictEqual(await pg.getByText('Quoted from source').count(), quoted, 'quotes marked as quoted');
      assert.strictEqual(await pg.locator('.ip-unproven').count(), TOTAL - quoted, 'no quote = unproven');
      assert.match(await pg.locator('.ip-idea[data-id="MS-0026"] .ip-blocked').textContent(), /Blocked: Sample reason: .*GPL/, 'blocked reason');
      assert.match(await pg.locator('.ip-idea[data-id="MS-0002"]').textContent(), /clicks per day 12 → 40 · won/, 'result line');
      assert.match(await pg.locator('.ip-idea[data-id="MS-0003"]').textContent(), /✕ broken link/, 'broken source marked');
      // hostile text stays text
      const evil = pg.locator('.ip-idea[data-id="MS-9001"]');
      assert.match(await evil.locator('.ip-concept').textContent(), /^<script>window\.pwned=1<\/script>Sample hostile/, '<script> concept shown as text');
      assert.strictEqual(await pg.locator('#ip-root script, #ip-root img').count(), 0, 'no elements from data');
      assert.strictEqual(await pg.evaluate(() => window.pwned), undefined, 'nothing ran');
      assert.strictEqual(await evil.locator('a').count(), 0, 'javascript:/data: urls are not links');
      assert.strictEqual(await evil.getByText('(not a web address, so no link)').count(), 3, 'bad urls say why');
      const hrefs = await pg.locator('#ip-root a').evaluateAll(a => a.map(x => x.getAttribute('href')));
      assert(hrefs.length >= 10 && hrefs.every(h => /^https?:\/\//.test(h)), 'only http(s) links: ' + hrefs.filter(h => !/^https?:/.test(h)));
      assert.strictEqual(await pg.locator('#ip-root a[target=_blank]:not([rel~=noopener])').count(), 0, 'new-tab links are noopener');
      assert.match(await pg.locator('.ip-idea[data-id="MS-9002"]').textContent(), /0\.0.*Mystery.*No sources listed/s, 'odd stage, NaN score, bad sources survive');
      // taps and contrast
      const small = await pg.locator('#ip-root button:visible, #ip-root a:visible').evaluateAll(n => n.filter(e => e.offsetHeight < 44 || e.offsetWidth < 44).map(e => e.textContent.trim().slice(0, 20))); // layout size, not the tap press-in
      assert.deepStrictEqual(small, [], 'every button and link is at least 44 px');
      const low = await contrastFails(pg); assert.deepStrictEqual(low, [], 'WCAG AA contrast');
      const anim = await pg.locator('.ip-bar > span').first().evaluate(e => getComputedStyle(e).animationName);
      assert.strictEqual(anim === 'none', motion === 'reduce', 'bars animate only without reduced motion');
      assert.deepStrictEqual(errs, [], 'no console errors');
      await ctx.close();
    });
  }

  await check('filters work by keyboard and touch', async () => {
    const { pg, ctx, errs } = await open(b, ok(HOSTILE));
    await pg.waitForSelector('.ip-idea');
    let found = false;
    for (let i = 0; i < 60 && !found; i++) { await pg.keyboard.press('Tab'); found = await pg.evaluate(() => /Hot only/.test(document.activeElement.textContent)); }
    assert(found, 'Hot only reachable with Tab');
    await pg.keyboard.press('Enter');
    const hot = HOSTILE.ideas.filter(i => i.hot).length;
    assert.strictEqual(await pg.locator('.ip-idea').count(), hot, 'Enter toggles Hot only');
    assert.strictEqual(await pg.getByRole('button', { name: /Hot only/ }).getAttribute('aria-pressed'), 'true', 'pressed state');
    assert.strictEqual(await pg.evaluate(() => /Hot only/.test(document.activeElement.textContent)), true, 'focus stays on the filter');
    await pg.getByRole('button', { name: /Hot only/ }).tap();
    await pg.getByRole('button', { name: /^Verified \(2\)/ }).tap();
    assert.strictEqual(await pg.locator('.ip-idea').count(), 2, 'stage filter');
    assert.match(await pg.locator('#ip-root').textContent(), /Showing 2 of 2 ideas/, 'count line');
    assert.deepStrictEqual(errs, [], 'no console errors');
    await ctx.close();
  });

  await check('empty, missing, error, retry and loading states', async () => {
    let r = await open(b, { status: 404 });
    await r.pg.waitForSelector('.ip-empty'); assert.match(await r.pg.textContent('.ip-empty'), /No idea file yet/);
    assert.deepStrictEqual(r.errs.filter(e => !/404/.test(e)), [], 'no errors besides the 404'); await r.ctx.close();
    r = await open(b, ok({ at: new Date().toISOString(), funnel: { found: 3 }, ideas: [], sources: [], weights: {}, notes: [] }));
    await r.pg.waitForSelector('.ip-empty'); assert.match(await r.pg.textContent('.ip-empty'), /No ideas yet/);
    assert.match(await r.pg.textContent('.ip-age'), /Updated just now/); assert.match(await r.pg.textContent('#ip-root'), /No source counts yet/);
    assert.deepStrictEqual(r.errs, []); await r.ctx.close();
    let n = 0; r = await open(b, () => (n++ ? ok({ ...SAMPLE, at: '2020-01-02T03:04:05Z' }) : { body: '{"ideas": [oops' }));
    await r.pg.waitForSelector('.ip-fail'); assert.match(await r.pg.textContent('.ip-fail'), /Couldn't load the idea file\. The file is not valid JSON\./);
    assert.match(await r.pg.textContent('.ip-age'), /Not loaded/);
    await r.pg.getByRole('button', { name: 'Try again' }).tap(); await r.pg.waitForSelector('.ip-idea');
    assert.strictEqual(await r.pg.locator('.ip-idea').count(), SAMPLE.ideas.length, 'retry loads the file');
    assert.match(await r.pg.textContent('.ip-age'), /Old data · from/, 'old sample date is flagged'); await r.ctx.close();
    r = await open(b, ok(SAMPLE), { delay: 800 });
    await r.pg.waitForSelector('.ip-sk'); assert.strictEqual(await r.pg.getAttribute('#ip-root', 'aria-busy'), 'true', 'loading is announced');
    await r.pg.waitForSelector('.ip-idea'); assert.strictEqual(await r.pg.getAttribute('#ip-root', 'aria-busy'), 'false'); await r.ctx.close();
  });

  await check('CEO Room card: mounts at the top of the Work tab from the money_scout dataset', async () => {
    const js = fs.readFileSync(path.join(__dirname, 'ceo-room-ideas.js'), 'utf8');
    const stub = st => `window.__refreshed=[];(function(){const L={},F=[];let st=${JSON.stringify(st)};const A=${JSON.stringify(JSON.stringify(HOSTILE)).replace(/</g, '\\u003c')};let memo=null;
     window.dash={loader:(id,o)=>{L[id]=o},data:id=>{if(id!=='money_scout')return{status:'missing',data:[]};if(st!=='ok')return{status:st,data:[]};
      if(!memo)memo={status:'ok',data:L[id].fn({answer:A})};return memo;},onData:f=>{F.push(f);f()},refresh:id=>{__refreshed.push(id);st='ok';F.forEach(f=>f())},calc:()=>{}};})();`;
    for (const [st, scheme] of [['ok', 'light'], ['ok', 'dark'], ['missing', 'light'], ['error', 'light']]) {
      const pg = await b.newPage({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, colorScheme: scheme }), errs = [];
      pg.on('pageerror', e => errs.push(String(e))); pg.on('console', m => m.type() === 'error' && errs.push(m.text()));
      await pg.setContent(`<!doctype html><html><head><meta name=viewport content="width=device-width"><style>:root{color-scheme:light dark;--color-fg:light-dark(#1f1e1b,#ece9e1);--color-fg-muted:light-dark(#5f5b52,#a8a397);--color-bg:light-dark(#faf8f3,#191815);
       --color-panel:light-dark(#fff,#23221e);--color-border-line:light-dark(#e6e1d6,#3a3833);--color-ok:#2f7d3a;--color-warn:#9c700e;--color-bad:#b3261e}body{margin:0;padding:12px;background:var(--color-bg)}</style></head>
       <body><div class="kx" id="ceo-room"><section class="kx-page" id="work"><div class="kx-card" id="pipeline">Where the agent work is</div></section></div>
       <script>${stub(st)}</script><script>${js}</script></body></html>`);
      assert.strictEqual(await pg.evaluate(() => document.querySelector('#work').firstElementChild.id), 'ideas', st + ': card is first in Work');
      if (st === 'ok') {
        assert.strictEqual(await pg.locator('#ideas .ip-idea').count(), 12, 'ok: ideas from the dataset');
        assert.strictEqual(await pg.locator('#ideas a[href^="javascript"], #ideas script').count(), 0, 'ok: hostile rows stay text');
        await pg.getByRole('button', { name: /Hot only/ }).tap();
        await pg.evaluate(() => dash.refresh('other'));
        assert.strictEqual(await pg.getByRole('button', { name: /Hot only/ }).getAttribute('aria-pressed'), 'true', 'ok: other datasets do not reset the card');
        assert.deepStrictEqual(await contrastFails(pg), [], `ok: contrast (${scheme})`);
      } else if (st === 'missing') assert.match(await pg.textContent('#ideas'), /No idea file yet/);
      else {
        assert.match(await pg.textContent('#ideas'), /Couldn't load the idea file/);
        await pg.getByRole('button', { name: 'Try again' }).tap();
        assert.deepStrictEqual(await pg.evaluate(() => __refreshed), ['money_scout'], 'error: Try again re-asks the dataset');
        assert.strictEqual(await pg.locator('#ideas .ip-idea').count(), 12, 'error: then shows the ideas');
      }
      assert.strictEqual(await pg.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, st + ': no sideways scroll');
      assert.deepStrictEqual(errs, [], st + ': no console errors');
      await pg.close();
    }
  });

  await check('normalize and safeUrl rules', async () => {
    const { pg, ctx } = await open(b, ok(SAMPLE));
    await pg.waitForSelector('.ip-idea');
    const r = await pg.evaluate(() => [kxIdeas.safeUrl('https://example.com/a'), kxIdeas.safeUrl('javascript:alert(1)'), kxIdeas.safeUrl('//example.com'),
      kxIdeas.safeUrl('http://'), kxIdeas.safeUrl(42), kxIdeas.normalize('{"ideas":[{"score":"9"},{"score":50}]}').ideas.map(i => i.score),
      (() => { try { kxIdeas.normalize('null'); return 'no throw'; } catch (e) { return 'throws'; } })()]);
    assert.deepStrictEqual(r, ['https://example.com/a', null, null, null, null, [50, 9], 'throws']);
    await ctx.close();
  });

  await b.close();
  console.log(fails ? `FAIL (${fails})` : 'PASS'); process.exit(fails ? 1 : 0);
})();
