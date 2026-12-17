// Naming kit unlock: nothing stored in the browser opens the kit without the Kalpa server's yes (audit 17 Dec 2026, row 6).
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const K = require('../src/kit.js');

const real = JSON.stringify({ item: 'naming-kit', pid: 'pay_XYZ789', exp: 0, sig: 'a'.repeat(64) });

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

test('the app passes no server yes until that check is wired (the kit is off sale)', () => {
  const app = fs.readFileSync(path.join(__dirname, '../src/app.js'), 'utf8');
  assert.match(app, /K\.kitUnlocked\(store\.get\('kalpa-unlock:naming-kit'\), false\)/);
});
