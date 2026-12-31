// Recall formats, checked questions and placement.
import test from 'node:test';
import assert from 'node:assert/strict';
import { formatFor, questionsByTopic, pickQuestions, gradeFromScore, FORMATS } from '../web/js/recall.js';
import { steps, levelFromQuiz, cleanLevel } from '../web/js/placement.js';
import { exam } from './fixture.js';

const E = exam();
const quant = E.topics[0], ga = E.topics[6], vocab = E.topics.find((t) => /Vocabulary/.test(t.en));
const paper = { id: 'p1', title: { en: 'Practice paper 1' }, checked: '2026-12-06', sections: [{ en: 'Percentages' }, { en: 'Not in syllabus' }], passages: [],
  questions: [
    { n: 1, s: 0, q: { en: '10% of 50?' }, o: [{ en: '5' }, { en: '10' }], a: 0, e: { en: '50 × 0.1' } },
    { n: 2, s: 0, q: { en: '20% of 50?' }, o: [{ en: '10' }, { en: '5' }], a: 0, e: { en: '' } },
    { n: 3, s: 1, q: { en: 'orphan' }, o: [{ en: 'a' }, { en: 'b' }], a: 1 },
    { n: 4, s: 0, q: { en: 'broken' }, o: [{ en: 'a' }], a: 3 },
  ] };

test('formats rotate between reviews, and every one is a known format', () => {
  const seen = new Set([0, 1, 2, 3].map((r) => formatFor(E, ga, r, false)));
  assert.ok(seen.size >= 3);
  for (const t of [quant, ga, vocab]) for (let r = 0; r < 6; r++) assert.ok(FORMATS.includes(formatFor(E, t, r, r % 2 === 0)));
});

test('maths topics are tested by solving; word lists by using the words', () => {
  assert.equal(formatFor(E, quant, 0, false), 'solve');
  assert.equal(formatFor(E, vocab, 1, false), 'use');
});

test('real questions are used only for the topic line they belong to, each with its source', () => {
  const q = questionsByTopic(E, [paper]);
  assert.deepEqual(Object.keys(q), [quant.id]);
  assert.equal(q[quant.id].length, 2);   // the orphan section and the broken question are dropped
  assert.deepEqual(q[quant.id][0].src, { paper: 'p1', n: 1, title: { en: 'Practice paper 1' }, checked: '2026-12-06' });
  assert.equal(formatFor(E, quant, 0, true), 'mcq');
});

test('no checked questions means no quiz: nothing is invented', () => {
  assert.deepEqual(questionsByTopic(E, []), {});
  assert.ok(steps(E, [], {}).every((s) => s.mode === 'rate'));
});

test('questions not seen before come first', () => {
  const q = questionsByTopic(E, [paper])[quant.id];
  assert.equal(pickQuestions(q, ['p1:1'], 1)[0].src.n, 2);
  assert.equal(gradeFromScore(3, 3), 'good');
  assert.equal(gradeFromScore(1, 2), 'hard');
  assert.equal(gradeFromScore(0, 3), 'again');
  assert.equal(gradeFromScore(0, 0), null);
});

test('placement: a quiz where checked questions exist, self-rating elsewhere; levels 0-3', () => {
  const s = steps(E, [], questionsByTopic(E, [paper]));
  assert.equal(s.find((x) => x.sub === 0).mode, 'quiz');
  assert.equal(s.find((x) => x.sub === 0).qs.length, 2);
  assert.equal(s.find((x) => x.sub === 1).mode, 'rate');
  assert.deepEqual([levelFromQuiz(5, 5), levelFromQuiz(3, 5), levelFromQuiz(2, 5), levelFromQuiz(0, 5), levelFromQuiz(0, 0)], [3, 2, 1, 0, 1]);
  assert.deepEqual([cleanLevel('2'), cleanLevel(9), cleanLevel('x')], [2, 1, 1]);
});
