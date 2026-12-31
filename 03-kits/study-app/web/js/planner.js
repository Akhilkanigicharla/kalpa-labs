// Daily plan: exam date + hours a day + the official marks of each subject -> today's new topics and review load.
// Pure (no DOM, no storage), so it re-plans from scratch every day: a missed day simply spreads what is left over the
// days that are left. Nothing here is official: block sizes are our working assumption (no notification gives hours).
import { addDays, daysBetween, isIso } from './dates.js';

export const BLOCK_MIN = 50;     // one topic part: about 40 min with the book + 10 min testing yourself
export const REVIEW_MIN = 4;     // one review: recall, check with notes, grade
export const NEW_CAP = 6;        // daily load cap: never more than 6 new topics, whatever the hours (aspirant survey: overload)
export const HOURS = { min: 0.5, max: 10, def: 3 };   // 10 h cap keeps sleep in the day (19% of aspirants sleep < 6 h)
export const GOAL = { min: 3, max: 7, def: 5 };       // study days a week the plan counts on
const BUFFER = { share: 0.15, min: 7, max: 30 };      // last days kept for revision and full mocks
const REVIEW_SHARE = 0.5;        // reviews may take at most half of a day; the rest wait for tomorrow (oldest first)
const NEW_SHARE_LONG = 0.7;      // over many days about 30% of the time goes to reviews, so capacity checks use 70%
const VOCAB = /\b(vocabulary|synonyms?|antonyms?|idioms?|phrases|one[- ]word substitutions?|spellings?|word lists?|homonyms?)\b/i;
const QUANT = /quant|numer|arithmet|math|aptitude|statistic|reasoning|mental ability|data interpretation|data sufficiency/i;

export const isVocab = (t) => VOCAB.test(t.en || '') || VOCAB.test(t.head || '');
export const isQuant = (exam, t) => QUANT.test((exam.subjects[t.sub] || {}).en || '') || QUANT.test(t.en || '');
export const clampHours = (h) => (Number.isFinite(+h) ? Math.min(HOURS.max, Math.max(HOURS.min, +h)) : HOURS.def);
export const clampGoal = (g) => (Number.isInteger(+g) ? Math.min(GOAL.max, Math.max(GOAL.min, +g)) : GOAL.def);

// Subjects the student sits: all, or only the papers they picked (SSC CGL Statistics, TET Paper I/II ...).
export function subjectsIn(exam, picked) {
  const ok = Array.isArray(picked) && picked.length ? new Set(picked) : null;
  return exam.subjects.map((s, i) => i).filter((i) => !ok || ok.has(exam.subjects[i].p));
}

// Marks per topic: a subject's official marks shared by its topics. A 0-mark (qualifying) subject still counts a little.
export function weights(exam, picked) {
  const subs = new Set(subjectsIn(exam, picked));
  const count = {};
  for (const t of exam.topics) if (subs.has(t.sub)) count[t.sub] = (count[t.sub] || 0) + 1;
  const w = {};
  for (const t of exam.topics) if (subs.has(t.sub)) w[t.id] = Math.max(1, +exam.subjects[t.sub].m || 0) / count[t.sub];
  return w;
}

// Study order. Each subject keeps the official syllabus order; subjects take turns (stride scheduling) at a rate set by
// their marks and by how weak the student said they are (placement level 0-3), so days mix subjects (interleaving).
export function queue(exam, opts = {}) {
  const subs = subjectsIn(exam, opts.picked);
  const levels = opts.levels || {};
  const streams = new Map(subs.map((i) => [i, exam.topics.filter((t) => t.sub === i).map((t) => t.id)]));
  const total = subs.reduce((a, i) => a + Math.max(1, +exam.subjects[i].m || 0), 0) || 1;
  const pass = new Map(), step = new Map();
  for (const i of subs) {
    const gap = (3 - Math.min(3, Math.max(0, levels[i] ?? 1))) / 3;   // 0 = can teach it, 1 = never studied
    step.set(i, 1 / ((Math.max(1, +exam.subjects[i].m || 0) / total) * (1 + 0.5 * gap)));
    pass.set(i, step.get(i) / 2);
  }
  const out = [];
  for (;;) {
    let best = null;
    for (const i of subs) if (streams.get(i).length && (best === null || pass.get(i) < pass.get(best))) best = i;
    if (best === null) return out;
    out.push(streams.get(best).shift());
    pass.set(best, pass.get(best) + step.get(best));
  }
}

// Inside one day: different subjects alternate (already true from queue), word lists stay together in one block.
export function arrangeDay(exam, ids) {
  const by = new Map(exam.topics.map((t) => [t.id, t]));
  const vocab = ids.filter((i) => by.get(i) && isVocab(by.get(i)));
  return ids.filter((i) => !vocab.includes(i)).concat(vocab);
}

// The revision window is fixed when the plan starts (start = the day the student set the plan up), so it does not
// shrink as the exam comes closer: the last ~15% of the whole run (7 to 30 days, at most a third) is for revision + mocks.
export function horizon(examDate, today, start) {
  if (!isIso(examDate)) return { daysLeft: null, buffer: 0, learnDays: null };
  const daysLeft = daysBetween(today, examDate);
  if (daysLeft <= 0) return { daysLeft, buffer: 0, learnDays: 0 };
  const total = Math.max(daysLeft, isIso(start) ? daysBetween(start, examDate) : 0);
  const buffer = Math.min(Math.floor(total / 3), Math.max(BUFFER.min, Math.min(BUFFER.max, Math.round(total * BUFFER.share))));
  return { daysLeft, buffer, learnDays: Math.max(0, daysLeft - buffer) };
}

const newCapFor = (capMin, reviewMin) => Math.max(0, Math.min(NEW_CAP, Math.floor((capMin - reviewMin) / BLOCK_MIN)));

// s = { examDate, start, hours, goal, levels, picked, started: topic ids already studied once }; due = reviews due today.
export function dayPlan(exam, s, today, due = 0) {
  const started = s.started instanceof Set ? s.started : new Set(s.started || []);
  const order = queue(exam, s);
  const remaining = order.filter((i) => !started.has(i));
  const h = horizon(s.examDate, today, s.start);
  const capMin = Math.round(clampHours(s.hours) * 60);
  const goal = clampGoal(s.goal);
  const reviewCap = Math.floor((capMin * REVIEW_SHARE) / REVIEW_MIN);
  const reviews = Math.min(Math.max(0, due | 0), reviewCap);
  const newCap = newCapFor(capMin, reviews * REVIEW_MIN);
  const base = { daysLeft: h.daysLeft, buffer: h.buffer, total: order.length, remaining: remaining.length, reviews,
    reviewsLater: Math.max(0, (due | 0) - reviews), capMin, newIds: [], short: 0, perDay: 0 };
  if (h.daysLeft !== null && h.daysLeft <= 0) return { ...base, phase: 'after', status: 'after' };
  if (!remaining.length) return { ...base, phase: h.daysLeft !== null && h.daysLeft <= h.buffer ? 'revise' : 'learn', status: 'done' };
  const window = h.daysLeft === null ? null : (h.daysLeft > h.buffer ? h.learnDays : h.daysLeft);
  const studyDays = window === null ? null : Math.max(1, Math.round((window * goal) / 7));
  const perDay = studyDays === null ? newCap : Math.ceil(remaining.length / studyDays);
  const newToday = Math.min(newCap, perDay, remaining.length);
  const longCap = Math.min(NEW_CAP, Math.floor((capMin * NEW_SHARE_LONG) / BLOCK_MIN));
  const short = studyDays === null ? 0 : Math.max(0, remaining.length - longCap * studyDays);
  return { ...base, phase: h.daysLeft !== null && h.daysLeft <= h.buffer ? 'revise' : 'learn', perDay,
    newIds: arrangeDay(exam, remaining.slice(0, newToday)), short, status: short > 0 ? 'tight' : 'ontrack',
    minutes: newToday * BLOCK_MIN + reviews * REVIEW_MIN };
}

// The next n days of new topics, as if each day's plan is done (reviews not counted): for the "This week" list.
export function forecast(exam, s, today, n = 7) {
  const started = new Set(s.started || []);
  const out = [];
  for (let d = 0; d < n; d++) {
    const day = addDays(today, d);
    const p = dayPlan(exam, { ...s, started }, day, 0);
    out.push({ day, count: p.newIds.length, phase: p.phase });
    p.newIds.forEach((i) => started.add(i));
  }
  return out;
}

// Days with no study since the last active day (0 = studied yesterday or today). Used only for a calm "plan updated" note.
export function missedDays(lastActive, today) {
  if (!isIso(lastActive)) return 0;
  return Math.max(0, daysBetween(lastActive, today) - 1);
}
