// Photo Studio paid unlock: the app's reader talks to the real Kalpa checkout code (00-hq/.../_apps/pay-core.mjs) through a fake
// fetch, so these tests prove the whole loop: pay -> signed unlock -> app asks the server -> paid; a typed unlock -> not paid.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readStored, checkUnlock, restoreUnlock, markLayout, PAY } from '../unlock.mjs';
import { verifyPayment, checkUnlock as serverCheck, restoreUnlock as serverRestore, signature } from '../../../../00-hq/site/netlify/functions/_apps/pay-core.mjs';

const env = { RAZORPAY_KEY_ID: 'rzp_test_abc123', RAZORPAY_KEY_SECRET: 's3cret', APP_UNLOCK_SECRET: 'k'.repeat(48) };
const NOW = Date.UTC(2026, 11, 12);
let n = 0;
const ip = () => `10.9.0.${++n}`;
const mem = (init = {}) => { const m = new Map(Object.entries(init)); return { getItem: k => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), m }; };

// Razorpay, faked: one captured ₹99 payment for the photo offer.
const razorpay = async (url) => {
  if (url.includes('/orders/')) return new Response(JSON.stringify({ id: 'order_ABC123', amount: 9900, currency: 'INR', notes: { item: 'photo-in' } }), { status: 200 });
  if (url.includes('/payments/pay_XYZ789')) return new Response(JSON.stringify({ id: 'pay_XYZ789', order_id: 'order_ABC123', amount: 9900, currency: 'INR', status: 'captured' }), { status: 200 });
  return new Response(JSON.stringify({ error: { code: 'BAD_REQUEST_ERROR' } }), { status: 400 });
};
// The Kalpa server, faked at the network edge only: requests go to the real handlers.
const kalpa = (e = env, now = NOW) => async (url, init) => {
  const req = new Request('https://kalpalabs.dpdns.org' + url, init);
  if (url === '/apps/api/unlock') return serverCheck(req, { env: e, fetchImpl: razorpay, ip: ip(), now });
  if (url === '/apps/api/restore') return serverRestore(req, { env: e, fetchImpl: razorpay, ip: ip(), now });
  throw new Error('unexpected ' + url);
};
async function paidUnlock() {
  const body = { razorpay_order_id: 'order_ABC123', razorpay_payment_id: 'pay_XYZ789' };
  body.razorpay_signature = signature(body.razorpay_order_id, body.razorpay_payment_id, env.RAZORPAY_KEY_SECRET);
  const r = await verifyPayment(new Request('https://x/apps/api/verify', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }),
    { env, fetchImpl: razorpay, ip: ip(), now: NOW });
  return (await r.json()).unlock;
}

test('nothing stored, broken JSON, wrong item, bad ids: not paid, and the server is not even asked', async () => {
  const never = async () => { throw new Error('should not be called'); };
  assert.equal(readStored(mem()), null);
  assert.equal((await checkUnlock(mem(), { fetchImpl: never })).why, 'none');
  assert.equal((await checkUnlock(mem({ 'kalpa-unlock:photo': '{oops' }), { fetchImpl: never })).paid, false);
  assert.equal((await checkUnlock({ getItem() { throw new Error('private mode'); } }, { fetchImpl: never })).paid, false);
  const u = await paidUnlock();
  for (const bad of [{ ...u, item: 'naming-kit' }, { ...u, pid: 'x' }, { ...u, sig: 'zz' }, { ...u, exp: -1 }])
    assert.equal((await checkUnlock(mem({ 'kalpa-unlock:photo': JSON.stringify(bad) }), { fetchImpl: never })).paid, false);
});

test('a real paid unlock counts (server says yes) until its end date, then says expired', async () => {
  const u = await paidUnlock();
  const s = mem({ 'kalpa-unlock:photo': JSON.stringify(u) });
  assert.deepEqual(await checkUnlock(s, { fetchImpl: kalpa(), now: NOW }), { paid: true, until: u.exp, pid: 'pay_XYZ789' });
  const r = await checkUnlock(s, { fetchImpl: kalpa(env, u.exp + 1), now: u.exp + 1 });
  assert.equal(r.paid, false); assert.equal(r.expired, true);
});

test('the audit\'s one typed line no longer unlocks; nor does a made-up 64-character signature or a stretched end date', async () => {
  const typed = '{"item":"photo","pid":"pay_AAAAAA","exp":0,"sig":"00000000000000000000000000000000"}';
  assert.equal((await checkUnlock(mem({ 'kalpa-unlock:photo': typed }), { fetchImpl: kalpa() })).paid, false);
  const u = await paidUnlock();
  for (const bad of [{ ...u, sig: '0'.repeat(64) }, { ...u, exp: u.exp + 365 * 86400000 }, { ...u, exp: 0 }, { ...u, pid: 'pay_SOMEONE1' }]) {
    const r = await checkUnlock(mem({ 'kalpa-unlock:photo': JSON.stringify(bad) }), { fetchImpl: kalpa(), now: NOW });
    assert.equal(r.paid, false, JSON.stringify(bad)); assert.equal(r.why, 'refused');
  }
});

test('offline or server not switched on: not paid, and the app knows to say "check again" instead of "invalid"', async () => {
  const u = await paidUnlock();
  const s = mem({ 'kalpa-unlock:photo': JSON.stringify(u) });
  const offline = await checkUnlock(s, { fetchImpl: async () => { throw new TypeError('Failed to fetch'); }, now: NOW });
  assert.equal(offline.paid, false); assert.equal(offline.why, 'offline');
  const off = await checkUnlock(s, { fetchImpl: kalpa({}), now: NOW });   // no Razorpay keys on the server: payments off
  assert.equal(off.paid, false); assert.equal(off.why, 'off');
});

test('restore with payment ID saves the same unlock, which then counts; a wrong ID gets a plain message', async () => {
  const s = mem();
  const bad = await restoreUnlock(s, 'order_123456', { fetchImpl: kalpa() });
  assert.equal(bad.ok, false); assert.match(bad.message, /starts with pay_/);
  const unknown = await restoreUnlock(s, 'pay_NOPE1234', { fetchImpl: kalpa() });
  assert.equal(unknown.ok, false); assert.match(unknown.message, /could not find/);
  const r = await restoreUnlock(s, '  pay_XYZ789 ', { fetchImpl: kalpa() });
  assert.equal(r.ok, true);
  assert.deepEqual(JSON.parse(s.getItem('kalpa-unlock:photo')), await paidUnlock());
  assert.equal((await checkUnlock(s, { fetchImpl: kalpa(), now: NOW })).paid, true);
  const net = await restoreUnlock(mem(), 'pay_XYZ789', { fetchImpl: async () => { throw new TypeError('offline'); } });
  assert.equal(net.ok, false); assert.match(net.message, /internet/);
});

test('pay links point at the Kalpa site checkout; preview mark covers the whole photo', () => {
  assert.equal(PAY.in, '/apps/pay/photo-in/'); assert.equal(PAY.intl, '/apps/pay/photo-intl/');
  const m = markLayout(600, 600);
  assert.ok(m.size >= 14 && m.rows.length >= 3);
  assert.ok(m.rows[0] <= -600 && m.rows[m.rows.length - 1] >= 600);
});

test('a refunded payment stops unlocking (server says refunded) and the app says so', async () => {
  const { endSale, _reset } = await import('../../../../00-hq/site/netlify/functions/_apps/sales.mjs');
  _reset();
  const u = await paidUnlock();
  const s = mem({ 'kalpa-unlock:photo': JSON.stringify(u) });
  assert.equal((await checkUnlock(s, { fetchImpl: kalpa(), now: NOW })).paid, true);
  await endSale({ pid: u.pid, state: 'refunded', provider: 'razorpay', item: 'photo-in' }, { env: {} });
  const r = await checkUnlock(s, { fetchImpl: kalpa(), now: NOW });
  assert.equal(r.paid, false); assert.equal(r.why, 'refunded');
  _reset();
});

test('a PayPal payment ID (pp_) is a valid shape for the stored unlock and for restore', async () => {
  const s = mem({ 'kalpa-unlock:photo': JSON.stringify({ item: 'photo', pid: 'pp_8AB12345CD678901E', exp: NOW + 86400000, sig: 'a'.repeat(64) }) });
  assert.ok(readStored(s));
  assert.ok(readStored(mem({ 'kalpa-unlock:photo': JSON.stringify({ item: 'photo', pid: 'dd_0Ab1Cd2Ef3Gh4', exp: NOW + 86400000, sig: 'a'.repeat(64) }) })), 'a Dodo payment ID (dd_) too');
  const r = await restoreUnlock(mem(), 'xx_123', { fetchImpl: async () => { throw new Error('no call'); } });
  assert.equal(r.ok, false); assert.match(r.message, /pp_/);
});

test('server busy (429 too many checks): the app says "check again", never "not valid" (security review 22 Dec 2026, row 2)', async () => {
  const u = await paidUnlock();
  const s = mem({ 'kalpa-unlock:photo': JSON.stringify(u) });
  const busy = async () => new Response(JSON.stringify({ error: 'Too many checks. Please wait a minute.' }), { status: 429 });
  const r = await checkUnlock(s, { fetchImpl: busy, now: NOW });
  assert.equal(r.paid, false); assert.equal(r.why, 'offline');
  // and the real server does answer 429 after a burst of checks from one visitor
  const who = '10.77.0.1';
  let last;
  for (let i = 0; i < 80; i++) last = await serverCheck(new Request('https://x/apps/api/unlock', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ unlock: u }) }),
    { env, fetchImpl: razorpay, ip: who, now: NOW });
  assert.equal(last.status, 429);
});

test('checkout log lines carry only event, item, payment ID and status: no email or phone even when Razorpay sends them (security review 22 Dec 2026, row 16)', async () => {
  const withContact = async (url) => {
    if (url.includes('/payments/')) return new Response(JSON.stringify({ id: 'pay_XYZ789', order_id: 'order_ABC123', amount: 9900, currency: 'INR', status: 'captured', email: 'buyer@example.com', contact: '+919876543210' }), { status: 200 });
    return razorpay(url);
  };
  const lines = [], orig = console.log;
  console.log = (...a) => lines.push(a.join(' '));
  try {
    const u = await paidUnlock();
    await serverRestore(new Request('https://x/apps/api/restore', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ payment_id: 'pay_XYZ789', unlocks: 'photo' }) }),
      { env, fetchImpl: withContact, ip: ip(), now: NOW });
    await serverCheck(new Request('https://x/apps/api/unlock', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ unlock: { ...u, sig: '0'.repeat(64) } }) }),
      { env, fetchImpl: withContact, ip: ip(), now: NOW });
  } finally { console.log = orig; }
  assert.ok(lines.length >= 1, 'the refused unlock is logged');
  for (const l of lines) {
    assert.doesNotMatch(l, /@|\+?91\d{10}|9876543210/, l);
    const j = JSON.parse(l);
    for (const k of Object.keys(j)) assert.ok(['evt', 'item', 'pid', 'status'].includes(k), `unexpected log field ${k}`);
  }
});
