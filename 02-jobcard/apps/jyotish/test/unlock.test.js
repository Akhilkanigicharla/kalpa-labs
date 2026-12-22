// Naming kit unlock: nothing stored in the browser opens the kit without the Kalpa server's yes (audit 17 Dec 2026, row 6),
// and the purchase check sends only the stored receipt or a typed payment ID, never birth details (22 Dec 2026).
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const K = require('../src/kit.js');
const U = require('../src/unlock.js');

const receipt = { item: 'naming-kit', pid: 'pay_XYZ789', exp: 0, sig: 'a'.repeat(64) };
const real = JSON.stringify(receipt);

// A phone's storage holding a receipt next to saved birth details, language and theme.
function phone(extra = {}) {
  const m = new Map(Object.entries({ 'kj.birth': JSON.stringify({ date: '2026-11-20', time: '10:30', city: '3' }), 'kj.lang': 'te', 'kj.theme': 'dark', ...extra }));
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k), m };
}
function server(status, body) {
  const calls = [];
  const f = async (url, init) => { calls.push({ url, init, body: JSON.parse(init.body) }); return { status, json: async () => body }; };
  f.calls = calls;
  return f;
}

test('a hand-typed or stored unlock never opens the kit on its own', () => {
  assert.equal(K.kitUnlocked(real, false), false);
  assert.equal(K.kitUnlocked(real, undefined), false);
  assert.equal(K.kitUnlocked('{"item":"naming-kit","pid":"pay_AAAAAA","exp":0,"sig":"00000000000000000000000000000000"}', true), false);
  assert.equal(K.kitUnlocked('{oops', true), false);
  assert.equal(K.kitUnlocked(null, true), false);
  assert.equal(K.kitUnlocked(JSON.stringify({ item: 'photo', pid: 'pay_XYZ789', exp: 0, sig: 'a'.repeat(64) }), true), false);
});

test('with the server\'s yes, a well-formed kit unlock opens it', () => {
  assert.equal(K.kitUnlocked(real, true), true);
});

test('no receipt stored: no network call at all', async () => {
  const f = server(200, { ok: true });
  assert.deepEqual(await U.check(phone(), { fetchImpl: f }), { paid: false, why: 'none' });
  assert.deepEqual(await U.check(phone({ [U.KEY]: '{"item":"naming-kit","pid":"x"}' }), { fetchImpl: f }), { paid: false, why: 'none' });
  assert.equal(f.calls.length, 0);
});

test('the check sends only the receipt, to /apps/api/unlock, with no cookies or referrer', async () => {
  const f = server(200, { ok: true, item: 'naming-kit', exp: 0 });
  const r = await U.check(phone({ [U.KEY]: real }), { fetchImpl: f });
  assert.deepEqual(r, { paid: true, why: '' });
  assert.equal(f.calls.length, 1);
  const c = f.calls[0];
  assert.equal(c.url, '/apps/api/unlock');
  assert.deepEqual(c.body, { unlock: receipt });
  assert.equal(c.init.credentials, 'omit');
  assert.equal(c.init.referrerPolicy, 'no-referrer');
  assert.doesNotMatch(c.init.body, /2026-11-20|10:30|kj\.|dark|"te"/);
});

test('server answers map to plain reasons, and only an exact yes counts', async () => {
  const st = phone({ [U.KEY]: real });
  const cases = [
    [server(503, {}), 'off'], [server(400, {}), 'refused'], [server(500, {}), 'offline'], [server(200, { ok: false }), 'refused'],
    [server(200, { ok: false, refunded: true }), 'refunded'], [server(200, { ok: false, expired: true }), 'expired'],
    [server(200, { ok: true, item: 'photo', exp: 0 }), 'refused'], [server(200, { ok: true, item: 'naming-kit', exp: 5 }), 'refused'],
    [async () => { throw new Error('net'); }, 'offline'],
  ];
  for (const [f, why] of cases) assert.deepEqual(await U.check(st, { fetchImpl: f }), { paid: false, why }, why);
  const old = phone({ [U.KEY]: JSON.stringify({ ...receipt, exp: 1000 }) });
  assert.deepEqual(await U.check(old, { fetchImpl: server(200, {}), now: 2000 }), { paid: false, why: 'expired' });
});

test('restore sends only the payment ID and saves the signed receipt', async () => {
  const st = phone();
  const bad = server(200, {});
  assert.deepEqual(await U.restore(st, 'hello', { fetchImpl: bad }), { ok: false, why: 'badId' });
  assert.equal(bad.calls.length, 0);
  const f = server(200, { paid: true, unlock: receipt });
  assert.deepEqual(await U.restore(st, ' pay_XYZ789 ', { fetchImpl: f }), { ok: true });
  assert.equal(f.calls[0].url, '/apps/api/restore');
  assert.deepEqual(f.calls[0].body, { payment_id: 'pay_XYZ789', unlocks: 'naming-kit' });
  assert.equal(st.getItem(U.KEY), real);
  for (const [s, why] of [[202, 'pending'], [410, 'refunded'], [503, 'off'], [404, 'notFound'], [409, 'notFound'], [429, 'offline'], [502, 'offline']]) {
    assert.deepEqual(await U.restore(phone(), 'pay_XYZ789', { fetchImpl: server(s, { paid: false }) }), { ok: false, why }, String(s));
  }
});

test('the app asks the server only through src/unlock.js and passes its answer to kitUnlocked', () => {
  const app = fs.readFileSync(path.join(__dirname, '../src/app.js'), 'utf8');
  assert.match(app, /K\.kitUnlocked\(store\.get\(U\.KEY\), kitCheck\.paid === true\)/);
  assert.match(app, /U\.check\(localStorage\)/);
  assert.match(app, /if \(!U\.readStored\(localStorage\)\)/);
  const html = fs.readFileSync(path.join(__dirname, '../index.html'), 'utf8');
  assert.ok(html.indexOf('src/unlock.js') > 0 && html.indexOf('src/unlock.js') < html.indexOf('src/app.js'));
  // every reason the check or restore can give has words in all three languages
  const I = require('../src/i18n.js');
  for (const why of ['offline', 'storage', 'pending', 'refunded', 'off', 'notFound', 'expired', 'refused', 'badId']) assert.ok(I.T['kitR_' + why], why);
});
