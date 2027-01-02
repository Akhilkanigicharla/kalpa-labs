// A632 · the BotBhai page's missed-booking sum: only the owner's own numbers, no averages, nothing removed from the page.
// Run: node --test 00-hq/site/tests/botbhai-loss.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const SITE = join(dirname(fileURLToPath(import.meta.url)), '..');
const SRC = readFileSync(join(SITE, 'botbhai', 'loss.js'), 'utf8');
const HTML = readFileSync(join(SITE, 'botbhai', 'index.html'), 'utf8');
const PRICES = JSON.parse(readFileSync(join(SITE, '..', '..', '01-botbhai', 'docs', 'sales', 'prices.json'), 'utf8'));
const m = { exports: {} };
new Function('module', SRC)(m); // the browser file, loaded the way a page would, with a module to hand its parts to
const { sum, read, WORDS } = m.exports;

test('the sum is bookings × worth a week, and a month is 52 weeks ÷ 12', () => {
  assert.deepEqual(sum(20, 5, 800), { week: 4000, month: 17333 });
  assert.deepEqual(sum(7, 7, 1), { week: 7, month: 30 });
  assert.deepEqual(sum(10, 0, 500), { week: 0, month: 0 });
});

test('no result until all three numbers make sense', () => {
  assert.equal(sum(5, 6, 100), null, 'more bookings than missed messages');
  assert.equal(sum(-1, 0, 100), null);
  assert.equal(sum(1.5, 1, 100), null);
  assert.equal(sum(NaN, 1, 100), null);
  assert.equal(sum(100000, 1, 100), null, 'count above the cap');
  assert.equal(sum(10, 1, 10000000), null, 'worth above the cap');
});

test('typed text: commas and spaces are fine, anything else is not a number', () => {
  assert.equal(read(''), null);
  assert.equal(read('  '), null);
  assert.equal(read('1,20,000'), 120000);
  assert.equal(read('1 200'), 1200);
  assert.ok(Number.isNaN(read('12a')));
  assert.ok(Number.isNaN(read('-5')));
  assert.ok(Number.isNaN(read('1.5')));
  assert.ok(Number.isNaN(read('1e5')));
});

test('no made-up numbers: the three boxes start empty, with no placeholder or value', () => {
  for (const id of ['lossMiss', 'lossBook', 'lossWorth']) {
    const tag = HTML.match(new RegExp(`<input id="${id}"[^>]*>`));
    assert.ok(tag, `${id} is on the page`);
    assert.ok(!/placeholder=|value=/.test(tag[0]), `${id} carries no example number`);
  }
  assert.ok(!/<form[^>]*id="loss"/.test(HTML), 'the sum is not a form: nothing to submit');
  assert.ok(!/fetch\(|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|cookie/.test(SRC), 'the script sends and saves nothing');
});

test('the sum comes before the demo, and the same number is offered beside the prices', () => {
  const at = (s) => { const i = HTML.indexOf(s); assert.ok(i > 0, `${s} is on the page`); return i; };
  assert.ok(at('id="cost"') < at('id="demo"'), 'sum first, demo after');
  assert.ok(at('id="founding"') < at('id="lossBeside"') && at('id="lossBeside"') < at('id="signup"'), 'the line sits in the prices block');
  assert.ok(HTML.includes('href="#demo" data-lk="c_cta"'), 'the sum leads into the demo');
});

test('three plain answers are added and the five older ones are still there', () => {
  for (const k of ['q1', 'q2', 'q3', 'q4', 'q5']) assert.ok(HTML.includes(`data-i="${k}"`), `${k} kept`);
  for (const k of ['q6', 'q7', 'q8']) assert.ok(HTML.includes(`data-lk="${k}"`), `${k} added`);
});

test('two more answers: Meta\'s own helper and message fees, and both say WhatsApp is not on yet or names Meta\'s limit', () => {
  for (const k of ['q9', 'q10']) assert.ok(HTML.includes(`data-lk="${k}"`), `${k} added`);
  assert.match(WORDS.en.a9, /not on WhatsApp yet/, 'the Meta answer does not claim WhatsApp');
  assert.match(WORDS.en.a9, /start there/, 'it says when Meta\'s helper is the right pick');
  // any line that calls replies free has to carry Meta's limit of 1,000 a month (Meta's price page, in force since 1 Oct 2026)
  for (const l of ['en', 'te']) for (const [k, v] of Object.entries(WORDS[l])) {
    if (/repl(y|ies)[^.]*\bfree\b|\bfree\b[^.]*repl(y|ies)|జవాబులు ఉచితం/.test(v)) assert.match(v, /1,000/, `${l}.${k} names the limit`);
  }
  assert.match(WORDS.en.a10, /first 1,000 replies a month are free/);
  assert.match(WORDS.te.a10, /1,000/);
  const body = HTML.slice(HTML.indexOf('<body'));
  assert.ok(!/repl(y|ies) (are|is) free(?! )/i.test(body.replace(/first 1,000 replies a month are free/g, '')), 'no bare "replies are free" on the page');
});

test('the demo salon link has its place and stays hidden until a link is set', () => {
  const tag = HTML.match(/<p class="demo-salon" id="demoSalon"[^>]*>/);
  assert.ok(tag, 'the place is there');
  assert.match(tag[0], /data-href=""/, 'no link yet');
  assert.match(tag[0], /\bhidden\b/, 'so nothing shows');
  assert.ok(HTML.indexOf('id="demo"') < HTML.indexOf('id="demoSalon"') && HTML.indexOf('id="demoSalon"') < HTML.indexOf('id="founding"'), 'it sits in the demo part');
  const run = (href) => {
    const a = { href: '#demo' }, salon = { hidden: true, dataset: { href }, querySelector: () => a };
    const none = { value: '', hidden: false, textContent: '', dataset: {}, setAttribute() {}, removeAttribute() {}, addEventListener() {}, replaceChildren() {}, append() {} };
    const document = { documentElement: { lang: 'en' }, getElementById: (id) => (id === 'demoSalon' ? salon : { ...none }), querySelectorAll: () => [], createElement: () => ({ ...none }) };
    class MutationObserver { observe() {} }
    new Function('document', 'MutationObserver', 'module', SRC)(document, MutationObserver, undefined);
    return { hidden: salon.hidden, href: a.href };
  };
  assert.deepEqual(run(''), { hidden: true, href: '#demo' });
  assert.deepEqual(run('/botbhai/demo-salon/'), { hidden: false, href: '/botbhai/demo-salon/' });
  assert.deepEqual(run('https://example.com/salon'), { hidden: false, href: 'https://example.com/salon' });
  for (const bad of ['javascript:alert(1)', '//evil.example', 'http://plain.example', 'data:text/html,x']) assert.equal(run(bad).hidden, true, bad);
});

test('prices and the free 14-day pilot are untouched', () => {
  assert.ok(HTML.includes('Every plan starts with a free 14-day pilot.'));
  const inr = (n) => '₹' + n.toLocaleString('en-IN');
  for (const t of PRICES.tiers.filter((x) => ['starter', 'lite', 'standard'].includes(x.id))) {
    for (const n of [t.setup, t.monthly].filter((x) => x > 0)) assert.ok(HTML.includes(inr(n)), `${t.id}: ${inr(n)} still on the page`);
  }
});

test('every word on the page has its Telugu, and the page text matches the English list', () => {
  assert.deepEqual(Object.keys(WORDS.te).sort(), Object.keys(WORDS.en).sort());
  const keys = [...HTML.matchAll(/data-lk="(\w+)"[^>]*>([^<]*)</g)];
  assert.ok(keys.length >= 14);
  const plain = (s) => s.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>');
  for (const [, k, text] of keys) assert.equal(plain(text), WORDS.en[k], `page text for ${k}`);
  for (const l of ['en', 'te']) for (const [k, v] of Object.entries(WORDS[l])) {
    assert.ok(!/—|–/.test(v), `${l}.${k} has no dash`);
    assert.ok(!/guarantee|will earn|you will get back|హామీ/i.test(v), `${l}.${k} promises no result`);
  }
});

// The page wiring, on a stand-in page with just the parts the script touches (the real-browser run is test_botbhai_loss.py).
function standIn() {
  const mk = (id) => ({ id, value: '', hidden: false, textContent: '', dataset: {}, attrs: {}, kids: [], on: {},
    setAttribute(k, v) { this.attrs[k] = v; }, removeAttribute(k) { delete this.attrs[k]; },
    addEventListener(k, f) { this.on[k] = f; }, replaceChildren() { this.kids = []; this.textContent = ''; },
    append(...x) { this.kids.push(...x); }, get text() { return this.kids.map((k) => (typeof k === 'string' ? k : k.textContent)).join(''); } });
  const els = {}; for (const id of ['loss', 'lossMiss', 'lossBook', 'lossWorth', 'lossOut', 'lossMonth', 'lossHow', 'loss-err', 'lossBeside']) els[id] = mk(id);
  els.lossOut.hidden = true; els['loss-err'].hidden = true;
  const worded = [...HTML.matchAll(/data-lk="(\w+)"/g)].map(([, k]) => Object.assign(mk(k), { dataset: { lk: k } }));
  let onLang = null;
  const document = { documentElement: { lang: 'en' }, getElementById: (id) => els[id] || null, querySelectorAll: () => worded, createElement: (t) => Object.assign(mk(t), { tag: t }) };
  class MutationObserver { constructor(f) { onLang = f; } observe() {} }
  new Function('document', 'MutationObserver', 'module', SRC)(document, MutationObserver, undefined);
  const type = (id, v) => { els[id].value = v; els[id].on.input(); };
  return { els, worded, type, lang: (l) => { document.documentElement.lang = l; onLang(); } };
}

test('on the page: nothing shows until all three are typed, then the sum and its working appear', () => {
  const { els, type } = standIn();
  assert.equal(els.lossOut.hidden, true);
  assert.match(els.lossBeside.text, /Not sure what missed messages cost you\? Work it out with your own numbers/);
  type('lossMiss', '20'); type('lossBook', '5');
  assert.equal(els.lossOut.hidden, true, 'two of three is not enough');
  type('lossWorth', '800');
  assert.equal(els.lossOut.hidden, false);
  assert.equal(els.lossMonth.textContent, '₹17,333');
  assert.equal(els.lossHow.textContent, '5 bookings × ₹800 = ₹4,000 a week. ₹4,000 × 52 weeks ÷ 12 months = about ₹17,333 a month.');
  assert.match(els.lossBeside.text, /about ₹17,333 a month in missed bookings.*will not win back every one/);
});

test('on the page: a wrong entry hides the result and says why; fixing it brings the result back', () => {
  const { els, type } = standIn();
  type('lossMiss', '20'); type('lossBook', '25'); type('lossWorth', '800');
  assert.equal(els.lossOut.hidden, true);
  assert.equal(els['loss-err'].hidden, false);
  assert.equal(els['loss-err'].textContent, WORDS.en.e_more);
  assert.equal(els.lossBook.attrs['aria-invalid'], 'true');
  type('lossBook', 'abc');
  assert.equal(els['loss-err'].textContent, WORDS.en.e_num);
  type('lossBook', '5');
  assert.equal(els['loss-err'].hidden, true); assert.equal(els.lossOut.hidden, false);
  assert.equal(els.lossBook.attrs['aria-invalid'], undefined);
});

test('on the page: the language button turns every added word, and the result, into Telugu and back', () => {
  const { els, worded, type, lang } = standIn();
  type('lossMiss', '20'); type('lossBook', '5'); type('lossWorth', '800');
  lang('te');
  for (const el of worded) assert.equal(el.textContent, WORDS.te[el.dataset.lk]);
  assert.match(els.lossHow.textContent, /52 వారాలు ÷ 12 నెలలు = నెలకు సుమారు ₹17,333/);
  assert.match(els.lossBeside.text, /₹17,333/);
  lang('en');
  for (const el of worded) assert.equal(el.textContent, WORDS.en[el.dataset.lk]);
});
