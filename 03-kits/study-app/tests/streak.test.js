import test from 'node:test';
import assert from 'node:assert/strict';
import { weekly, canRepair, repairedWeeks } from '../web/js/streak.js';
import { addDays } from '../web/js/dates.js';

// 2026-12-21 is a Monday.
const week = (mon, n) => Array.from({ length: n }, (_, i) => addDays(mon, i));

test('this week counts study days against the goal; the week is not failed while days are left', () => {
  const w = weekly(['2026-12-21', '2026-12-22'], 5, [], '2026-12-23');
  assert.equal(w.week, '2026-12-21');
  assert.equal(w.done, 2);
  assert.equal(w.left, 5);   // Wed (today, not studied yet) to Sun
  assert.equal(w.canStill, true);
  assert.equal(w.met, false);
});

test('streak = weeks in a row that met the goal (a missed day inside a week changes nothing)', () => {
  const days = [...week('2026-12-07', 5), ...week('2026-12-14', 6)];
  const w = weekly(days, 5, [], '2026-12-23');
  assert.equal(w.streak, 2);
  assert.equal(w.repair, null);
});

test('this week joins the streak as soon as it meets the goal', () => {
  const days = [...week('2026-12-14', 5), ...week('2026-12-21', 5)];
  assert.equal(weekly(days, 5, [], '2026-12-25').streak, 2);
});

test('a week one day short offers a free repair, which keeps the streak', () => {
  const days = [...week('2026-12-07', 5), ...week('2026-12-14', 4)];
  const w = weekly(days, 5, [], '2026-12-22');
  assert.equal(w.streak, 0);
  assert.equal(w.repair, '2026-12-14');
  const fixed = weekly(days, 5, ['2026-12-14@2026-12-22'], '2026-12-22');
  assert.equal(fixed.streak, 2);
  assert.equal(fixed.repair, null);
});

test('the repair is free once every 28 days, and never for a week two days short', () => {
  assert.equal(canRepair(['2026-12-14@2026-12-22'], '2027-01-10'), false);
  assert.equal(canRepair(['2026-12-14@2026-12-22'], '2027-01-19'), true);
  const twoShort = [...week('2026-12-07', 5), ...week('2026-12-14', 3)];
  assert.equal(weekly(twoShort, 5, [], '2026-12-22').repair, null);
});

test('a brand-new student has nothing to repair', () => {
  const w = weekly(['2026-12-22'], 5, [], '2026-12-22');
  assert.equal(w.repair, null);
  assert.equal(w.streak, 0);
});

test('junk days and repairs are ignored; goal is kept within 1-7', () => {
  const w = weekly(['x', '2026-13-40', '2026-12-21'], 99, ['junk', '2026-12-14'], '2026-12-21');
  assert.equal(w.done, 1);
  assert.equal(w.goal, 7);
  assert.deepEqual(repairedWeeks(['junk', '2026-12-14@2026-12-22']), ['2026-12-14']);
});
