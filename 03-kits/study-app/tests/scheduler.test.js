import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { newCard, grade, isDue, dueDay, recallChance, preview, clampRetention, toJSON, fromJSON, TS_FSRS_VERSION, RETENTION } from '../web/js/scheduler.js';

const NOW = '2026-12-23T04:30:00.000Z';   // 10:00 IST
const later = (iso, days) => new Date(Date.parse(iso) + days * 864e5).toISOString();

test('ts-fsrs is the pinned, unmodified 5.4.2 file (MIT licence kept beside it)', () => {
  const f = new URL('../web/vendor/ts-fsrs-5.4.2.js', import.meta.url);
  assert.equal(TS_FSRS_VERSION, '5.4.2');
  assert.equal(createHash('sha256').update(readFileSync(f)).digest('hex'), 'ad4a4b3b7e259fcbf02764454c8f9db4ea3bf5aae2f473198129ecb7728f1a19');
  assert.match(readFileSync(new URL('../web/vendor/LICENSE-ts-fsrs.txt', import.meta.url), 'utf8'), /MIT License/);
});

test('first "Got it" brings the topic back in 1-6 days at 90% retention (Adesope et al. 2017)', () => {
  const r = grade(newCard(NOW), 'good', NOW, 0.9, { topic: 't0000000001' });
  assert.ok(r.card.scheduled_days >= 1 && r.card.scheduled_days <= 6, String(r.card.scheduled_days));
  assert.equal(r.log.topic, 't0000000001');
  assert.equal(r.log.grade, 'good');
  assert.equal(r.log.t, NOW);
});

test('every grade is logged with what the FSRS optimizer needs (time, rating, state, stability, difficulty, elapsed)', () => {
  const r = grade(newCard(NOW), 'hard', NOW, 0.9, { topic: 't0000000001', format: 'explain' });
  for (const k of ['topic', 't', 'grade', 'rating', 'state', 's', 'd', 'elapsed', 'next', 'format', 'retention']) assert.ok(k in r.log, k);
  assert.equal(r.log.rating, 2);
  assert.equal(r.log.format, 'explain');
});

test('intervals grow with good answers and shrink after "Forgot"', () => {
  let c = grade(newCard(NOW), 'good', NOW, 0.9).card;
  const first = c.scheduled_days;
  c = grade(c, 'good', c.due, 0.9).card;
  assert.ok(c.scheduled_days > first);
  const lapse = grade(c, 'again', c.due, 0.9).card;
  assert.ok(lapse.scheduled_days < c.scheduled_days);
  assert.equal(lapse.lapses, 1);
});

test('higher target retention means sooner reviews', () => {
  const at = (r) => { let c = grade(newCard(NOW), 'good', NOW, r).card; c = grade(c, 'good', c.due, r).card; return c.scheduled_days; };
  assert.ok(at(0.95) < at(0.8));
});

test('retention is clamped to 0.75-0.97; junk falls back to 0.9', () => {
  assert.equal(clampRetention(0.5), RETENTION.min);
  assert.equal(clampRetention(1), RETENTION.max);
  assert.equal(clampRetention('x'), 0.9);
  assert.equal(clampRetention('0.85'), 0.85);
});

test('a card due any time today counts as due today (local day)', () => {
  const c = grade(newCard(NOW), 'good', NOW, 0.9).card;
  assert.equal(isDue(c, dueDay(c)), true);
  assert.equal(isDue(c, '2026-12-23'), false);
  assert.equal(isDue(null, '2026-12-23'), false);
});

test('recall chance falls with time and is unknown before the first review', () => {
  const c = grade(newCard(NOW), 'good', NOW, 0.9).card;
  assert.equal(recallChance(newCard(NOW), NOW, 0.9), null);
  assert.ok(recallChance(c, later(NOW, 1), 0.9) > recallChance(c, later(NOW, 30), 0.9));
});

test('preview gives days for each grade, in grade order', () => {
  const p = preview(newCard(NOW), NOW, 0.9);
  assert.ok(p.again <= p.hard && p.hard <= p.good && p.good <= p.easy);
});

test('cards survive JSON round trips; broken cards are refused', () => {
  const c = grade(newCard(NOW), 'easy', NOW, 0.9).card;
  assert.deepEqual(toJSON(fromJSON(JSON.parse(JSON.stringify(c)))), c);
  assert.equal(fromJSON({ due: 'nope' }), null);
  assert.equal(fromJSON({ ...c, stability: -1 }), null);
  assert.equal(fromJSON({ ...c, state: 9 }), null);
  assert.throws(() => grade(c, 'maybe', NOW, 0.9));
});
