import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readUnlock, markLayout, PAY } from '../unlock.mjs';

const mem = (v) => ({ getItem: (k) => (k === 'kalpa-unlock:photo' ? v : null) });
const good = { item: 'photo', pid: 'pay_XYZ789', exp: Date.UTC(2027, 0, 11), sig: 'a'.repeat(32) };

test('no unlock, broken JSON, wrong item, bad ids: not paid', () => {
  assert.deepEqual(readUnlock(mem(null)), { paid: false, until: 0 });
  assert.equal(readUnlock(mem('{oops')).paid, false);
  assert.equal(readUnlock(mem(JSON.stringify({ ...good, item: 'naming-kit' }))).paid, false);
  assert.equal(readUnlock(mem(JSON.stringify({ ...good, pid: 'x' }))).paid, false);
  assert.equal(readUnlock(mem(JSON.stringify({ ...good, sig: 'zz' }))).paid, false);
  assert.equal(readUnlock({ getItem() { throw new Error('private mode'); } }).paid, false);
});

test('a saved unlock counts until its end date, then says expired', () => {
  const now = Date.UTC(2026, 11, 12);
  assert.deepEqual(readUnlock(mem(JSON.stringify(good)), now), { paid: true, until: good.exp, pid: 'pay_XYZ789' });
  const r = readUnlock(mem(JSON.stringify(good)), good.exp + 1);
  assert.equal(r.paid, false); assert.equal(r.expired, true);
});

test('pay links point at the Kalpa site checkout; preview mark covers the whole photo', () => {
  assert.equal(PAY.in, '/apps/pay/photo-in/'); assert.equal(PAY.intl, '/apps/pay/photo-intl/');
  const m = markLayout(600, 600);
  assert.ok(m.size >= 14 && m.rows.length >= 3);
  assert.ok(m.rows[0] <= -600 && m.rows[m.rows.length - 1] >= 600);
});
