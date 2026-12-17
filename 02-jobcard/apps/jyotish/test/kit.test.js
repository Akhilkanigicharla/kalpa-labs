const test = require('node:test');
const assert = require('node:assert/strict');
const J = require('../src/core.js'), D = require('../src/data.js'), N = require('../src/names.js'), K = require('../src/kit.js');

const birth = { date: '2026-11-20', time: '10:30', lat: 17.385, lon: 78.4867, tz: 'Asia/Kolkata' }; // Hyderabad

test('kit: star, pada, syllable in three scripts, from the same chart the app shows', () => {
  const k = K.buildKit(J, D, N, birth);
  const c = J.birthChart(birth);
  assert.equal(k.nakshatra.index, c.nakshatra.index);
  assert.equal(k.pada, c.nakshatra.pada);
  assert.deepEqual(k.syllable, c.nakshatra.akshara);
  assert.ok(k.syllable.te && k.syllable.dev && k.syllable.ro);
});

test('kit: own-syllable names first, then other padas of the same star, capped at 30, no repeats', () => {
  const k = K.buildKit(J, D, N, birth);
  assert.ok(k.names.length <= 30);
  const own = k.names.filter((n) => n.own), other = k.names.filter((n) => !n.own);
  assert.equal(own.length, J.suggestNames(N, k.syllable.dev, {}).length > 30 ? 30 : J.suggestNames(N, k.syllable.dev, {}).length);
  assert.ok(k.names.findIndex((n) => !n.own) === -1 || k.names.findIndex((n) => !n.own) === own.length, 'own names come first');
  assert.equal(new Set(k.names.map((n) => n.en)).size, k.names.length);
  for (const n of other) assert.ok(D.NAKSHATRAS[k.nakshatra.index].ak.includes(n.from));
});

test('kit: naming-ceremony days start on day 11, skip amavasya and rikta tithi, at most 10', () => {
  const k = K.buildKit(J, D, N, birth);
  assert.ok(k.days.length > 0 && k.days.length <= 10);
  const first = new Date(Date.UTC(2026, 10, 20 + 11)).toISOString().slice(0, 10);
  assert.ok(k.days[0].date >= first, k.days[0].date);
  for (const d of k.days) assert.equal(d.flags.length, 0);
});

test('kit: ready only when the syllable has enough checked names; counts every syllable honestly', () => {
  const s = K.coverage(J, D, N);
  assert.equal(s.total, 108);
  assert.equal(s.total, s.ready + s.thin + s.none);
  assert.equal(K.MIN_NAMES, 10);
  const k = K.buildKit(J, D, N, birth);
  assert.equal(k.ready, k.names.filter((n) => n.own).length >= K.MIN_NAMES);
});

test('candidate names never reach the app or the kit before review', () => {
  const fs = require('node:fs'), path = require('node:path');
  const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
  assert.doesNotMatch(html, /candidates|review-sheet|research\//);
  for (const f of ['app.js', 'kit.js', 'names.js', 'core.js']) {
    assert.doesNotMatch(fs.readFileSync(path.join(__dirname, '..', 'src', f), 'utf8'), /name-candidates|review-sheet/, f);
  }
});
