import test from 'node:test';
import assert from 'node:assert/strict';
import { parseBackup, exportText, MAX_BYTES } from '../web/js/backup.js';
import { grade, newCard } from '../web/js/scheduler.js';

const NOW = '2026-12-23T04:30:00.000Z';
const EXAMS = ['ssc-cgl', 'tgpsc-group-2'];
const T1 = 't0123456789', T2 = 'tabcdefabcd';

function sample() {
  const r = grade(newCard(NOW), 'good', NOW, 0.9, { topic: T1 });
  const state = { v: 1, settings: { lang: 'te', exam: 'ssc-cgl', hours: 4, goal: 6, retention: 0.85, onboarded: true, created: NOW },
    plans: { 'ssc-cgl': { examDate: '2027-06-01', start: '2026-12-01', picked: [0, 1], levels: { 0: 2 }, started: { [T1]: '2026-12-23' }, cards: { [T1]: r.card }, seen: ['p2-1:4'], today: { day: '2026-12-23', ids: [T1] } } },
    days: { '2026-12-23': { n: 2 } }, repairs: ['2026-12-14@2026-12-22'] };
  return { state, reviews: [{ exam: 'ssc-cgl', ...r.log }] };
}

test('export then import gives the same plan, settings and review log back', () => {
  const { state, reviews } = sample();
  const r = parseBackup(exportText(state, reviews, NOW), EXAMS, NOW);
  assert.equal(r.ok, true);
  assert.deepEqual(r.state.settings, state.settings);
  assert.deepEqual(r.state.plans['ssc-cgl'], state.plans['ssc-cgl']);
  assert.deepEqual(r.state.days, state.days);
  assert.deepEqual(r.state.repairs, state.repairs);
  assert.equal(r.reviews.length, 1);
  assert.equal(r.reviews[0].topic, T1);
});

test('junk files are refused with a reason the screen can say', () => {
  assert.equal(parseBackup('', EXAMS, NOW).error, 'empty');
  assert.equal(parseBackup('{nope', EXAMS, NOW).error, 'not_json');
  assert.equal(parseBackup('{"app":"other","v":1,"state":{}}', EXAMS, NOW).error, 'not_ours');
  assert.equal(parseBackup('x'.repeat(MAX_BYTES + 1), EXAMS, NOW).error, 'too_big');
});

test('hostile content is dropped: unknown exams, bad topic ids, bad cards, __proto__ keys, bad grades', () => {
  const { state, reviews } = sample();
  const p = state.plans['ssc-cgl'];
  p.cards['../../etc'] = p.cards[T1];
  p.cards[T2] = { due: 'never' };
  p.started['<img src=x>'] = '2026-12-23';
  state.plans['evil-exam'] = p;
  reviews.push({ topic: T1, t: NOW, grade: 'perfect' }, { topic: '<script>', t: NOW, grade: 'good' });
  const text = exportText(state, reviews, NOW).replace('"plans":{', '"plans":{"__proto__":{"polluted":true},');
  const r = parseBackup(text, EXAMS, NOW);
  assert.equal(r.ok, true);
  assert.deepEqual(Object.keys(r.state.plans), ['ssc-cgl']);
  assert.deepEqual(Object.keys(r.state.plans['ssc-cgl'].cards), [T1]);
  assert.deepEqual(Object.keys(r.state.plans['ssc-cgl'].started), [T1]);
  assert.equal(r.reviews.length, 1);
  assert.equal({}.polluted, undefined);
});

test('settings out of range are clamped; an unknown exam is not trusted', () => {
  const { state } = sample();
  Object.assign(state.settings, { hours: 50, goal: 0, retention: 2, lang: 'xx', exam: 'nope' });
  const r = parseBackup(exportText(state, [], NOW), EXAMS, NOW);
  assert.deepEqual([r.state.settings.hours, r.state.settings.goal, r.state.settings.retention, r.state.settings.lang, r.state.settings.exam, r.state.settings.onboarded],
    [10, 3, 0.97, 'en', '', false]);
});

test('an older Kalpa tracker backup is converted: studied topics become cards due now', () => {
  const tracker = { v: 2, exam: 'tgpsc-group-2', lang: 'te', target: '2027-03-01', days: ['2026-12-20', 'junk'],
    topics: { [T1]: { s: 2, d: '2026-12-20', r: 1, rd: '' }, [T2]: { s: 0, d: '', r: 0, rd: '' } } };
  const r = parseBackup(JSON.stringify(tracker), EXAMS, NOW);
  assert.equal(r.ok, true);
  assert.equal(r.from, 'tracker');
  const p = r.state.plans['tgpsc-group-2'];
  assert.deepEqual(Object.keys(p.started), [T1]);
  assert.equal(p.started[T1], '2026-12-20');
  assert.equal(p.cards[T1].due, NOW);
  assert.equal(p.examDate, '2027-03-01');
  assert.deepEqual(Object.keys(r.state.days), ['2026-12-20']);
  assert.equal(parseBackup(JSON.stringify({ ...tracker, exam: 'mars-exam' }), EXAMS, NOW).error, 'unknown_exam');
});
