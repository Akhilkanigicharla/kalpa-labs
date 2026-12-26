// Family pack: free/locked lessons, and the paid unlock. The unlock reader talks to the real Kalpa checkout code
// (00-hq/site/netlify/functions/_apps/pay-core.mjs) through a fake fetch, like Photo Studio's tests, so these prove the loop:
// server-signed unlock -> app asks the server -> paid; a typed unlock -> not paid; offline -> only an earlier yes counts.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { lessonsFor } from '../src/lessons.js';
import { ITEM, PAY_URL, PRICE, PAYWALL_ON, FREE_LESSONS, SEEN_KEY, isOpen, openLessons, lockedLessons, paywallFor, readStored,
  confirmedBefore, checkUnlock, restoreUnlock, statusLine } from '../src/pack.js';
import { checkUnlock as serverCheck, unlockKey, unlockSig } from '../../../../00-hq/site/netlify/functions/_apps/pay-core.mjs';

const load = f => JSON.parse(readFileSync(new URL(f, import.meta.url), 'utf8'));
const te = lessonsFor(load('../data/te.json')), hi = lessonsFor(load('../data/hi.json'));
const CATALOG = load('../../../../00-hq/site/netlify/functions/_apps/catalog.json');
const env = { APP_UNLOCK_SECRET: 'k'.repeat(48) };   // made-up test value, memory only
const NOW = Date.UTC(2026, 11, 22);
let n = 0;
const ip = () => `10.7.0.${++n}`;
const mem = (init = {}) => {
  const m = new Map(Object.entries(init));
  return { getItem: k => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: k => m.delete(k), m };
};
const signed = (pid = 'pp_8XK21234AB567890') => { const u = { item: 'kids-pack', pid, exp: 0 }; u.sig = unlockSig(u, unlockKey(env)); return u; };
const KEY = 'kalpa-unlock:kids-pack', OK = 'kalpa-unlock-ok:kids-pack';
// The Kalpa server, faked at the network edge only: the request goes to the real handler. Every body is recorded.
const sent = [];
const kalpa = (e = env) => async (url, init) => {
  sent.push({ url, body: JSON.parse(init.body) });
  if (url === '/apps/api/unlock') return serverCheck(new Request('https://kalpalabs.dpdns.org' + url, init), { env: e, ip: ip(), now: NOW, fetchImpl: async () => { throw new Error('no payment company in tests'); } });
  throw new Error('unexpected ' + url);
};
const offline = async () => { throw new TypeError('Failed to fetch'); };
const reply = (status, j) => async () => new Response(JSON.stringify(j), { status });

test('pack matches the catalog offer: item, price, pay page, and the lock is on only when the offer is on sale', () => {
  const c = CATALOG.items[ITEM];
  assert.ok(c, 'catalog has kids-pack');
  assert.equal(c.unlocks, ITEM);
  assert.equal(c.amount, PRICE.amount);
  assert.equal(c.currency, PRICE.currency);
  assert.equal(PRICE.label, '$' + (c.amount / 100).toFixed(2));
  assert.equal(c.days, 0, 'one payment, no end date');
  assert.equal(PAY_URL, `/apps/pay/${ITEM}/`);
  assert.equal(c.app, '/apps/bhasha-kids/');
  assert.equal(PAYWALL_ON, c.on_sale, 'switch PAYWALL_ON in src/pack.js together with catalog on_sale');
  assert.match(c.what, /Every Telugu and Hindi lesson/);
});

test('free lessons exist in both languages; the pack adds every other lesson; nothing is lost', () => {
  for (const ls of [te, hi]) {
    const ids = ls.map(l => l.id);
    for (const f of FREE_LESSONS) assert.ok(ids.includes(f), `free lesson ${f} exists`);
    const on = { paywall: true, paid: false };
    const free = openLessons(ls, on), locked = lockedLessons(ls, on);
    assert.deepEqual(free.map(l => l.id), ids.filter(i => FREE_LESSONS.includes(i)));
    assert.equal(free.length + locked.length, ls.length);
    assert.ok(locked.length >= 1);
    assert.equal(openLessons(ls, { paywall: true, paid: true }).length, ls.length, 'paid: every lesson');
    assert.equal(openLessons(ls, { paywall: false, paid: false }).length, ls.length, 'pack not on sale yet: every lesson');
  }
  assert.equal(isOpen('review', { paywall: true, paid: false }), true);
  assert.equal(isOpen('food', { paywall: true, paid: false }), false);
  assert.equal(isOpen('food', undefined), true);
});

test('?pack=preview turns the lock on for a look; it can only close lessons, never open them', () => {
  assert.equal(paywallFor('?pack=preview'), true);
  assert.equal(paywallFor('?x=1&pack=preview'), true);
  assert.equal(paywallFor('?pack=previewx'), PAYWALL_ON);
  assert.equal(paywallFor(''), PAYWALL_ON);
});

test('a server-signed unlock: paid on the server\'s yes, and the request carries only the unlock (no child data)', async () => {
  sent.length = 0;
  const s = mem({ [KEY]: JSON.stringify(signed()), 'kalpa-bhasha-kids-v1': JSON.stringify({ name: 'child data' }) });
  assert.equal(confirmedBefore(s), false);
  const r = await checkUnlock(s, { fetchImpl: kalpa(), now: NOW });
  assert.equal(r.paid, true);
  assert.equal(r.offline, undefined);
  assert.equal(sent.length, 1);
  assert.equal(sent[0].url, '/apps/api/unlock');
  assert.deepEqual(Object.keys(sent[0].body), ['unlock']);
  assert.deepEqual(Object.keys(sent[0].body.unlock).sort(), ['exp', 'item', 'pid', 'sig']);
  assert.equal(confirmedBefore(s), true, 'the yes is remembered for offline use');
});

test('a hand-typed or edited unlock is refused by the server and never counts', async () => {
  const fake = { ...signed(), sig: 'a'.repeat(64) };
  const s = mem({ [KEY]: JSON.stringify(fake), [OK]: 'a'.repeat(64) });
  const r = await checkUnlock(s, { fetchImpl: kalpa(), now: NOW });
  assert.deepEqual([r.paid, r.why], [false, 'refused']);
  assert.equal(s.getItem(OK), null, 'a typed "confirmed" mark is wiped');
  const other = { ...signed(), item: 'photo' };
  assert.equal(readStored(mem({ [KEY]: JSON.stringify(other) })), null);
  const timed = signed(); timed.exp = NOW + 1000; timed.sig = unlockSig(timed, unlockKey(env));
  assert.equal((await checkUnlock(mem({ [KEY]: JSON.stringify(timed) }), { fetchImpl: kalpa(), now: NOW })).paid, false, 'lifetime offer only');
});

test('nothing stored or broken storage: not paid, and the server is not asked', async () => {
  const never = async () => { throw new Error('should not be called'); };
  assert.equal((await checkUnlock(mem(), { fetchImpl: never })).why, 'none');
  assert.equal((await checkUnlock(mem({ [KEY]: '{oops' }), { fetchImpl: never })).paid, false);
  assert.equal((await checkUnlock({ getItem() { throw new Error('private mode'); }, removeItem() { throw new Error('x'); } }, { fetchImpl: never })).paid, false);
  assert.equal((await checkUnlock(null, { fetchImpl: never })).paid, false);
});

test('offline: an unlock the server confirmed before stays open; one never confirmed does not', async () => {
  const s = mem({ [KEY]: JSON.stringify(signed()) });
  assert.deepEqual(await checkUnlock(s, { fetchImpl: offline }), { paid: false, why: 'offline', pid: 'pp_8XK21234AB567890' });
  await checkUnlock(s, { fetchImpl: kalpa(), now: NOW });
  const r = await checkUnlock(s, { fetchImpl: offline });
  assert.deepEqual([r.paid, r.offline, r.why], [true, true, 'offline']);
  const r2 = await checkUnlock(s, { fetchImpl: reply(503, { ok: false }) });
  assert.deepEqual([r2.paid, r2.why], [true, 'off']);
  const r3 = await checkUnlock(s, { fetchImpl: reply(429, { error: 'Too many checks.' }) });
  assert.equal(r3.paid, true, 'a busy server is not a "no"');
  // A newer unlock (another payment) needs its own yes.
  s.setItem(KEY, JSON.stringify(signed('pp_9ZZ99999ZZ999999')));
  assert.equal((await checkUnlock(s, { fetchImpl: offline })).paid, false);
});

test('a refund or a "no" from the server closes the pack again, also after an earlier yes', async () => {
  const s = mem({ [KEY]: JSON.stringify(signed()) });
  await checkUnlock(s, { fetchImpl: kalpa(), now: NOW });
  const r = await checkUnlock(s, { fetchImpl: reply(200, { ok: false, refunded: true }) });
  assert.deepEqual([r.paid, r.why], [false, 'refunded']);
  assert.equal(confirmedBefore(s), false);
  assert.equal((await checkUnlock(s, { fetchImpl: offline })).paid, false, 'no offline grace after a refund');
  await checkUnlock(s, { fetchImpl: kalpa(), now: NOW });
  assert.equal((await checkUnlock(s, { fetchImpl: reply(400, { ok: false }) })).why, 'refused');
  assert.equal(confirmedBefore(s), false);
  // Unlock checks not switched on (no key on the server): no yes, so not paid.
  assert.equal((await checkUnlock(mem({ [KEY]: JSON.stringify(signed()) }), { fetchImpl: kalpa({}), now: NOW })).why, 'off');
});

test('restore with a payment ID: checks the ID first, saves only a kids-pack unlock, plain messages', async () => {
  const never = async () => { throw new Error('should not be called'); };
  assert.match((await restoreUnlock(mem(), 'hello', { fetchImpl: never })).message, /starts with pp_/);
  const s = mem();
  let body;
  const ok = async (url, init) => { body = JSON.parse(init.body); return new Response(JSON.stringify({ paid: true, unlock: signed() }), { status: 200 }); };
  const r = await restoreUnlock(s, '  pp_8XK21234AB567890 ', { fetchImpl: ok });
  assert.equal(r.ok, true);
  assert.deepEqual(body, { payment_id: 'pp_8XK21234AB567890', unlocks: 'kids-pack' });
  assert.ok(readStored(s));
  const wrong = await restoreUnlock(mem(), 'pp_8XK21234AB567890', { fetchImpl: reply(200, { paid: true, unlock: { ...signed(), item: 'photo' } }) });
  assert.equal(wrong.ok, false);
  const refunded = await restoreUnlock(mem(), 'pp_8XK21234AB567890', { fetchImpl: reply(410, { paid: false, error: 'This payment was refunded, so the unlock has ended.' }) });
  assert.match(refunded.message, /refunded/);
  assert.match((await restoreUnlock(mem(), 'pp_8XK21234AB567890', { fetchImpl: offline })).message, /Check your internet/);
  const noSave = { getItem: () => null, setItem() { throw new Error('quota'); } };
  assert.match((await restoreUnlock(noSave, 'pp_8XK21234AB567890', { fetchImpl: ok })).message, /private mode/);
});

test('status lines: one plain sentence for each state, no internal words', () => {
  const lines = [null, { paid: true }, { paid: true, offline: true }, { paid: false, why: 'none' }, { paid: false, why: 'offline' },
    { paid: false, why: 'off' }, { paid: false, why: 'refused' }, { paid: false, why: 'refunded' }, { paid: false, why: 'expired' }]
    .map(st => statusLine(st, { paywall: true }));
  for (const l of lines) { assert.ok(l.length > 10); assert.doesNotMatch(l, /server|API|token|localStorage|HMAC|AI|model/); }
  assert.match(statusLine({ paid: false, why: 'none' }, { paywall: false }), /opens soon/);
  assert.equal(SEEN_KEY, 'kalpa-unlock-seen:kids-pack');
});
