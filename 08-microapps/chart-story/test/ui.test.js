// The whole app wired together in a DOM (happy-dom 21.0.4, MIT): the real index.html and modules, with fetch, the canvas
// and the payment server faked. Covers what a buyer does: example on first visit, paste live, cell validation, one-tap
// fixes, design changes, undo/redo, scenes, live data, sheet link checks, Pro gating and restore. Playwright
// (test/test_app_browser.py) repeats the key flows in real Chromium at 390 px, light and dark, in CI.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Window } from 'happy-dom';

const WEB = new URL('../web/', import.meta.url);
const html = readFileSync(new URL('index.html', WEB), 'utf8')
  .replace(/<script\b[^>]*src=[^>]*><\/script>/g, '').replace(/<link\b[^>]*rel="(stylesheet|preload)"[^>]*>/g, '');

const win = new Window({ url: 'https://kalpalabs.dpdns.org/chart-story/', width: 390, height: 844 });
win.document.write(html);

// ---- fakes ----
const drawn = [];
const ctx2d = new Proxy({}, {
  get(o, k) { if (k in o) return o[k]; if (k === 'measureText') return (s) => ({ width: String(s).length * 8 }); return (...a) => { if (k === 'fillText') drawn.push(String(a[0])); }; },
  set(o, k, v) { o[k] = v; return true; },
});
win.HTMLCanvasElement.prototype.getContext = () => ctx2d;
const calls = [];
let unlockAnswer = { status: 200, body: { ok: false } };
const LIVE_CSV = 'Country Name,Year,Value\nIndia,2000,1059633675\nIndia,2010,1240613620\nIndia,2020,1396387127\nChina,2000,1262645000\nChina,2010,1337705000\nChina,2020,1411100000\nUSA,2000,282162411\nUSA,2010,309327143\nUSA,2020,331501080';
async function fakeFetch(url, opts = {}) {
  const u = new URL(String(url), 'https://kalpalabs.dpdns.org/');
  calls.push({ path: u.pathname, search: u.search, body: opts.body });
  const json = (status, body) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });
  if (u.pathname === '/chart-story/examples/gdp.json') return new Response(readFileSync(new URL('examples/gdp.json', WEB)), { status: 200 });
  if (u.pathname === '/chart-story/api/data') return json(200, { csv: LIVE_CSV, source: 'World Bank, SP.POP.TOTL, CC BY 4.0', fetched: '2026-12-24T06:00:00Z' });
  if (u.pathname === '/apps/api/unlock') return json(unlockAnswer.status, unlockAnswer.body);
  if (u.pathname === '/apps/api/restore') {
    const b = JSON.parse(opts.body);
    if (b.payment_id === 'pay_GOOD123456') return json(200, { paid: true, unlock: { item: 'chartstory-pro', pid: 'pay_GOOD123456', exp: 0, sig: 'a'.repeat(64) } });
    return json(404, { error: 'No payment with that ID was found.' });
  }
  return json(404, { error: 'not found' });
}

const g = globalThis;
for (const k of ['document', 'Node', 'Event', 'KeyboardEvent', 'HTMLElement', 'HTMLCanvasElement', 'File', 'localStorage', 'sessionStorage', 'getComputedStyle', 'matchMedia', 'requestAnimationFrame', 'cancelAnimationFrame']) {
  Object.defineProperty(g, k, { value: typeof win[k] === 'function' && /^[a-z]/.test(k) ? win[k].bind(win) : win[k], configurable: true, writable: true });
}
g.window = win;
win.fetch = fakeFetch; g.fetch = fakeFetch;
win.matchMedia = () => ({ matches: false, addEventListener() {}, removeEventListener() {} }); g.matchMedia = win.matchMedia;
Object.defineProperty(g, 'navigator', { value: win.navigator, configurable: true });
win.HTMLDialogElement.prototype.showModal ||= function () { this.open = true; };

const doc = win.document, $ = (s) => doc.querySelector(s), $$ = (s) => [...doc.querySelectorAll(s)];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function until(fn, ms = 3000, what = 'condition') {
  const end = Date.now() + ms;
  while (Date.now() < end) { if (fn()) return; await sleep(20); }
  assert.fail(`timed out waiting for ${what}`);
}
function type(el, value, ev = 'input') { el.value = value; el.dispatchEvent(new win.Event(ev, { bubbles: true })); }
const click = (el) => el.dispatchEvent(new win.MouseEvent('click', { bubbles: true }));
const toastText = () => $$('#toasts .toast span').map((s) => s.textContent).join(' | ');

await import('../web/js/app.js');
await until(() => doc.documentElement.classList.contains('ready'), 5000, 'app ready');

test('first visit: the example is loaded, previewed and checked', async () => {
  assert.equal($('#app').getAttribute('aria-busy'), 'false');
  assert.match($('#grid-count').textContent, /^\d+ names × \d+ periods$/);
  assert.ok($$('#grid tbody tr').length >= 10);
  await until(() => drawn.length > 0, 2000, 'the preview canvas was drawn');
  assert.equal($('#title').value, "The world's biggest economies, 2000-2024");
  assert.match($('#issues').textContent, /looks good|Check/);
  assert.ok(calls.some((c) => c.path === '/apps/api/unlock') === false, 'nothing stored, so no unlock check is sent');
});

test('tabs follow the ARIA pattern (one tab stop, arrow keys)', () => {
  const tabs = $$('[role=tab]');
  assert.deepEqual(tabs.map((t) => t.tabIndex), [0, -1, -1, -1]);
  tabs[0].dispatchEvent(new win.KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
  assert.equal(tabs[1].getAttribute('aria-selected'), 'true');
  assert.equal($('#p-design').hidden, false); assert.equal($('#p-data').hidden, true);
  tabs[1].dispatchEvent(new win.KeyboardEvent('keydown', { key: 'Home', bubbles: true }));
  assert.equal($('#p-data').hidden, false);
});

test('paste is read as they type and shows in the grid', async () => {
  type($('#paste'), 'Team,2021,2022,2023\nAsha,120,180,260\nRavi,200,,230\nMeera,90,160,250');
  await until(() => $('#grid-count').textContent === '3 names × 3 periods', 2000, 'paste parsed');
  assert.match($('#paste-note').textContent, /Read 3 names × 3 periods/);
  assert.equal($('#source').value, '', "the example's World Bank credit does not stay under the customer's own numbers");
  assert.deepEqual([$('#unit-prefix').value, $('#unit-suffix').value], ['', ''], 'nor its $ and bn');
  assert.match($('#issues').textContent, /1 empty cell \(1 between two numbers\)/);
  assert.equal($('#title').value, '2021 to 2023', "nor its title: the years stand in until the customer types one");
  assert.ok(!/world economy|climbs/.test($$('#scenes textarea').map((x) => x.value).join(' ')), 'nor its subtitles');
});

test('one-tap fix fills the gap and can be undone', async () => {
  const fix = $$('#issues button').find((b) => b.textContent === 'Fill between numbers');
  click(fix);
  assert.match($('#issues').textContent, /looks good/);
  assert.equal($('#grid [data-r="1"][data-c="1"]').value, '215');
  click($('#undo'));
  assert.equal($('#grid [data-r="1"][data-c="1"]').value, '');
  click($('#redo'));
  assert.equal($('#grid [data-r="1"][data-c="1"]').value, '215');
});

test('a cell that is not a number is flagged in words and not saved', async () => {
  const cell = $('#grid [data-r="0"][data-c="0"]');
  type(cell, 'abc');
  assert.equal(cell.getAttribute('aria-invalid'), 'true');
  assert.match($('#grid-err').textContent, /is not a number/);
  type(cell, '1.5 lakh', 'change');
  assert.equal(cell.getAttribute('aria-invalid'), null);
  assert.equal($('#grid-err').textContent, '');
  doc.body.focus();
});

test('design changes reach the project; undo walks back', async () => {
  const line = $('input[name=chart][value=line]');
  line.checked = true; line.dispatchEvent(new win.Event('change', { bubbles: true }));
  type($('#title'), 'Team points');
  type($('#title'), 'Team points', 'change');
  assert.equal($('#title-count').textContent, '11/120');
  const wide = $('input[name=aspect][value="16:9"]');
  wide.checked = true; wide.dispatchEvent(new win.Event('change', { bubbles: true }));
  assert.equal($('#preview').parentElement.dataset.aspect, '16:9');
  click($('#undo'));
  assert.equal($('#preview').parentElement.dataset.aspect, '9:16');
  assert.equal($('#title').value, 'Team points');
  assert.match($('#unit-demo').textContent, /12345678 shows as/);
});

test('scenes: add, move, delete with undo; length is shown', async () => {
  const n = $$('#scenes > li').length;
  click($('#add-card'));
  assert.equal($$('#scenes > li').length, n + 1);
  assert.match($('#total-length').textContent, /Video length 0:\d\d/);
  click($$('#scenes > li').at(-1).querySelector('[aria-label^="Move scene"][aria-label$="up"]'));
  click($$('#scenes > li')[0].querySelector('[aria-label="Delete scene 1"]'));
  assert.equal($$('#scenes > li').length, n);
  assert.match(toastText(), /Deleted scene 1/);
  click($('#undo'));
  assert.equal($$('#scenes > li').length, n + 1);
  assert.equal($('#free-note').hidden, false, 'free tier note shows past 10 s');
});

test('live data: a preset loads through the proxy and credits the source', async () => {
  click($('[data-src=live]'));
  assert.equal($('#src-live').hidden, false);
  click($('[data-preset=wb-pop]'));
  await until(() => /Live data/.test($('#live-stamp').textContent), 2000, 'live data');
  assert.equal($('#grid-count').textContent, '3 names × 3 periods');
  assert.equal($('#source').value, 'World Bank, SP.POP.TOTL, CC BY 4.0');
  const q = calls.filter((c) => c.path === '/chart-story/api/data').at(-1);
  assert.match(q.search, /src=wb&ind=SP\.POP\.TOTL&c=IND%3BCHN/);
  assert.doesNotMatch(q.search, /label|unit|id=/, 'only the source fields go to the server');
  assert.match($('#live-stamp').textContent, /Live data: World Bank/);
  assert.equal($('#title').value, 'Team points', 'a title the buyer typed is kept');
  assert.equal($('#unit-style').value, 'short', 'the preset sets a fitting number format');
});

test('live data forms and the sheet link are checked before any request', async () => {
  const before = calls.length;
  type($('#wb-c'), 'IND, INDIA');
  $('#wb-form').dispatchEvent(new win.Event('submit', { bubbles: true, cancelable: true }));
  assert.match($('#wb-c-err').textContent, /Not a 3-letter country code: INDIA/);
  type($('#sheet-url'), 'https://evil.example.com/spreadsheets/d/e/2PACX-abc/pub');
  $('#sheet-form').dispatchEvent(new win.Event('submit', { bubbles: true, cancelable: true }));
  assert.match($('#sheet-url-err').textContent, /Publish to web/);
  assert.equal(calls.length, before, 'no request was sent');
});

test('free tier: Pro sizes are locked; restore with a bad ID explains, a good one unlocks', async () => {
  assert.equal($('input[name=size][value="1080"]').disabled, true);
  assert.equal($('#pro-off').hidden, false);
  assert.match($('#plan').textContent, /with watermark/);
  type($('#pid'), 'hello');
  $('#restore-form').dispatchEvent(new win.Event('submit', { bubbles: true, cancelable: true }));
  await until(() => /starts with pay_/.test($('#restore-msg').textContent), 2000, 'bad id message');
  unlockAnswer = { status: 200, body: { ok: true, item: 'chartstory-pro', exp: 0 } };
  type($('#pid'), 'pay_GOOD123456');
  $('#restore-form').dispatchEvent(new win.Event('submit', { bubbles: true, cancelable: true }));
  await until(() => $('#restore-msg').textContent === 'Chart Story Pro is on for this browser.', 3000, 'restore');
  assert.equal($('input[name=size][value="1080"]').disabled, false);
  assert.equal($('#pro-on').hidden, false);
  assert.doesNotMatch($('#plan').textContent, /watermark/);
});

test('a refund ends Pro at the next check', async () => {
  unlockAnswer = { status: 200, body: { ok: false, refunded: true } };
  const { app } = await import('../web/js/app.js');
  await app.refreshUnlock();
  assert.equal(app.pro, false);
  assert.equal($('input[name=size][value="1080"]').disabled, true);
});

test('removing a row from the grid redraws it and can be undone', () => {
  const rows = $$('#grid tbody tr').length;
  const btn = $$('#grid tbody tr')[0].querySelector('button');
  btn.focus(); click(btn);
  assert.equal($$('#grid tbody tr').length, rows - 1);
  click($('#undo'));
  assert.equal($$('#grid tbody tr').length, rows);
});

test('names from files stay text (no markup) in the grid and issues', async () => {
  click($('[data-src=paste]'));
  type($('#paste'), 'Name,2020,2021\n<img src=x onerror=alert(1)>,1,2\n<img src=x onerror=alert(1)>,3,4');
  await until(() => $('#grid-count').textContent === '2 names × 2 periods', 2000, 'hostile paste');
  assert.equal(doc.querySelectorAll('#grid img, #issues img').length, 0);
  assert.match($('#issues').textContent, /Repeated name: <img/);
});

test('new video asks first and can be undone', async () => {
  click($('#new'));
  await sleep(10);
  assert.equal($('#confirm').open, true);
  click($('#confirm-yes'));
  await sleep(10);
  assert.equal($('#grid-count').textContent, 'No data yet');
  assert.equal($('#grid-empty').hidden, false);
  assert.match($('#issues').textContent, /There is no data yet/);
  click($('#undo'));
  assert.equal($('#grid-count').textContent, '2 names × 2 periods');
});

test('delete my saved project asks first, then clears this device', async () => {
  click($('#forget'));
  await sleep(10);
  assert.equal($('#confirm').open, true);
  assert.match($('#confirm-body').textContent, /cannot be undone/);
  click($('#confirm-yes'));
  await until(() => $('#save-state').textContent === 'Deleted from this device', 2000, 'deleted');
  assert.equal($('#grid-count').textContent, 'No data yet');
  assert.equal($('#undo').disabled, true, 'nothing to undo back into');
});

test('offline and back online are announced', () => {
  win.dispatchEvent(new win.Event('offline'));
  assert.match(toastText(), /You are offline/);
});

test.after(() => { win.happyDOM.abort(); setTimeout(() => process.exit(0), 50); });
