import test from 'node:test';
import assert from 'node:assert/strict';
import { queue, weights, dayPlan, horizon, forecast, missedDays, arrangeDay, isVocab, subjectsIn, NEW_CAP, BLOCK_MIN, REVIEW_MIN } from '../web/js/planner.js';
import { exam, ids } from './fixture.js';

const E = exam();
const base = { examDate: '2027-03-01', start: '2026-12-01', hours: 3, goal: 5, levels: {}, picked: [], started: [] };

test('queue keeps every topic once and each subject in syllabus order', () => {
  const q = queue(E);
  assert.equal(q.length, E.topics.length);
  assert.equal(new Set(q).size, q.length);
  for (const s of [0, 1, 2]) assert.deepEqual(q.filter((i) => ids(E, s).includes(i)), ids(E, s));
});

test('queue interleaves subjects: the first 4 topics come from more than one subject', () => {
  const subs = new Set(queue(E).slice(0, 4).map((i) => E.topics.find((t) => t.id === i).sub));
  assert.ok(subs.size >= 2);
});

test('higher marks come round more often; a weak subject moves up', () => {
  const firstHalf = (q) => q.slice(0, 6).filter((i) => ids(E, 0).includes(i)).length;
  assert.ok(firstHalf(queue(E)) >= 3, 'quant has 100 of 200 marks');
  const weakGA = queue(E, { levels: { 0: 3, 1: 0, 2: 3 } }).slice(0, 6).filter((i) => ids(E, 1).includes(i)).length;
  const strongGA = queue(E, { levels: { 0: 0, 1: 3, 2: 0 } }).slice(0, 6).filter((i) => ids(E, 1).includes(i)).length;
  assert.ok(weakGA > strongGA);
});

test('picked papers leave the other paper out of the plan and the weights', () => {
  assert.deepEqual(subjectsIn(E, [0]), [0, 1]);
  assert.equal(queue(E, { picked: [0] }).length, 9);
  const w = weights(E, [0]);
  assert.equal(Object.keys(w).length, 9);
  assert.ok(Math.abs(w[ids(E, 0)[0]] - 100 / 6) < 1e-9);
});

test('horizon keeps the last ~15% of days (7 to 30) for revision', () => {
  assert.deepEqual(horizon('2027-03-01', '2026-12-01'), { daysLeft: 90, buffer: 14, learnDays: 76 });
  assert.equal(horizon('2026-12-11', '2026-12-01').buffer, 3);   // never more than a third of a short window
  assert.equal(horizon('2027-12-01', '2026-12-01').buffer, 30);
  assert.equal(horizon('', '2026-12-01').daysLeft, null);
  assert.deepEqual(horizon('2027-03-01', '2027-02-20', '2026-12-01'), { daysLeft: 9, buffer: 14, learnDays: 0 });   // fixed at the start
});

test('day plan spreads what is left over the study days left', () => {
  const p = dayPlan(E, { ...base, examDate: '2027-01-20' }, '2026-12-01', 0);
  assert.equal(p.phase, 'learn');
  assert.equal(p.perDay, 1);   // 13 topics, 50 days - 7 buffer = 43 days, 5 of 7 studied = 31 days
  assert.equal(p.newIds.length, 1);
  assert.equal(p.status, 'ontrack');
});

test('a missed day re-plans: the same topics are still first and the count per day goes up, never past the cap', () => {
  const s = { ...base, examDate: '2026-12-20' };
  const d1 = dayPlan(E, s, '2026-12-01', 0);
  const d5 = dayPlan(E, s, '2026-12-05', 0);
  assert.equal(d5.newIds[0], d1.newIds[0]);
  assert.ok(d5.perDay >= d1.perDay);
  assert.ok(d5.newIds.length <= NEW_CAP);
  assert.equal(missedDays('2026-12-01', '2026-12-05'), 3);
  assert.equal(missedDays('2026-12-04', '2026-12-05'), 0);
});

test('daily load cap: reviews take at most half the day, new topics fill the rest, never more than the cap', () => {
  const p = dayPlan(E, { ...base, hours: 1, examDate: '2026-12-10' }, '2026-12-01', 40);
  assert.equal(p.reviews, Math.floor(30 / REVIEW_MIN));
  assert.equal(p.reviewsLater, 40 - p.reviews);
  assert.ok(p.newIds.length * BLOCK_MIN + p.reviews * REVIEW_MIN <= 60 + BLOCK_MIN);
  const big = dayPlan(E, { ...base, hours: 10, examDate: '2026-12-03' }, '2026-12-01', 0);
  assert.ok(big.newIds.length <= NEW_CAP);
});

test('too little time is said plainly (status tight + how many will not fit), not hidden', () => {
  const p = dayPlan(E, { ...base, hours: 0.5, examDate: '2026-12-08' }, '2026-12-01', 0);
  assert.equal(p.status, 'tight');
  assert.ok(p.short > 0);
});

test('last days are for revision; after the exam there is nothing new', () => {
  assert.equal(dayPlan(E, base, '2027-02-25', 0).phase, 'revise');
  const after = dayPlan(E, base, '2027-03-02', 3);
  assert.equal(after.phase, 'after');
  assert.deepEqual(after.newIds, []);
});

test('all topics started -> done; no exam date -> still plans at full daily capacity', () => {
  assert.equal(dayPlan(E, { ...base, started: ids(E) }, '2026-12-01', 0).status, 'done');
  const p = dayPlan(E, { ...base, examDate: '' }, '2026-12-01', 0);
  assert.equal(p.daysLeft, null);
  assert.ok(p.newIds.length > 0);
});

test('word lists are kept together at the end of a day (blocked), other topics stay mixed', () => {
  const v = E.topics.filter(isVocab).map((t) => t.id);
  assert.equal(v.length, 2);
  const day = arrangeDay(E, [v[0], ids(E, 0)[0], v[1], ids(E, 1)[0]]);
  assert.deepEqual(day.slice(2), v);
});

test('forecast never repeats a topic across the week', () => {
  const f = forecast(E, { ...base, examDate: '2026-12-20' }, '2026-12-01', 7);
  assert.equal(f.length, 7);
  assert.ok(f.reduce((a, d) => a + d.count, 0) <= E.topics.length);
});

test('hostile settings are clamped, not trusted', () => {
  const p = dayPlan(E, { ...base, hours: 99, goal: 'x', examDate: 'not-a-date' }, '2026-12-01', -5);
  assert.equal(p.capMin, 600);
  assert.equal(p.reviews, 0);
});
