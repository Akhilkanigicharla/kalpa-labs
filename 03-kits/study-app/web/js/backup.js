// Backup file: everything the app keeps, as one JSON file the student saves anywhere (WhatsApp to self, Drive, a pen drive).
// Import trusts nothing: size cap, our own app tag, known exam ids, topic ids of our shape, every card and review checked,
// no __proto__ keys (prototype pollution). A backup from the older Kalpa tracker app is converted, not rejected.
import { isIso, todayOf } from './dates.js';
import { fromJSON, toJSON, newCard, clampRetention, GRADES } from './scheduler.js';
import { clampHours, clampGoal } from './planner.js';
import { cleanLevel } from './placement.js';

export const APP = 'kalpa-study';
export const MAX_BYTES = 5 * 1024 * 1024;
const MAX_REVIEWS = 200000;
const EXAM_ID = /^[a-z0-9][a-z0-9-]{1,40}$/;
const TOPIC_ID = /^t[0-9a-f]{10}$/;
const QKEY = /^[a-z0-9-]{1,20}:\d{1,4}$/;
const isTime = (s) => typeof s === 'string' && s.length <= 30 && !isNaN(Date.parse(s));
const own = (o) => (o && typeof o === 'object' && !Array.isArray(o) ? Object.keys(o).filter((k) => k !== '__proto__' && k !== 'constructor' && k !== 'prototype') : []);

export function exportText(state, reviews, now) {
  return JSON.stringify({ app: APP, v: 1, exported: new Date(now).toISOString(), state, reviews });
}

export function cleanSettings(s, exams) {
  const o = s && typeof s === 'object' ? s : {};
  return {
    lang: o.lang === 'te' ? 'te' : 'en',
    exam: exams.has(o.exam) ? o.exam : '',
    hours: clampHours(o.hours), goal: clampGoal(o.goal), retention: clampRetention(o.retention),
    onboarded: o.onboarded === true && exams.has(o.exam),
    created: isTime(o.created) ? o.created : '',
  };
}

export function cleanPlan(p) {
  const o = p && typeof p === 'object' ? p : {};
  const plan = { examDate: isIso(o.examDate) ? o.examDate : '', start: isIso(o.start) ? o.start : '', picked: [], levels: {}, started: {}, cards: {}, seen: [] };
  if (Array.isArray(o.picked)) plan.picked = o.picked.filter((x) => Number.isInteger(x) && x >= 0 && x < 20).slice(0, 20);
  for (const k of own(o.levels)) if (/^\d{1,2}$/.test(k)) plan.levels[k] = cleanLevel(o.levels[k]);
  for (const k of own(o.started)) if (TOPIC_ID.test(k) && isIso(o.started[k])) plan.started[k] = o.started[k];
  for (const k of own(o.cards)) {
    const c = TOPIC_ID.test(k) && fromJSON(o.cards[k]);
    if (c) plan.cards[k] = toJSON(c);
  }
  const td = o.today;
  plan.today = td && isIso(td.day) && Array.isArray(td.ids) ? { day: td.day, ids: td.ids.filter((x) => TOPIC_ID.test(x)).slice(0, 20) } : null;
  if (Array.isArray(o.seen)) plan.seen = o.seen.filter((x) => typeof x === 'string' && QKEY.test(x)).slice(0, 5000);
  return plan;
}

function cleanReview(r) {
  if (!r || typeof r !== 'object' || !TOPIC_ID.test(r.topic) || !isTime(r.t) || !GRADES.includes(r.grade)) return null;
  const num = (x) => (Number.isFinite(+x) ? +x : 0);
  return { exam: EXAM_ID.test(r.exam) ? r.exam : '', topic: r.topic, t: r.t, grade: r.grade, rating: GRADES.indexOf(r.grade) + 1,
    state: num(r.state), s: num(r.s), d: num(r.d), elapsed: num(r.elapsed), next: num(r.next),
    format: /^[a-z]{2,10}$/.test(r.format) ? r.format : 'recall', retention: clampRetention(r.retention) };
}

// Returns { ok: true, state, reviews, from: 'study'|'tracker' } or { ok: false, error }.
export function parseBackup(text, examIds, now) {
  if (typeof text !== 'string' || !text.trim()) return { ok: false, error: 'empty' };
  if (text.length > MAX_BYTES) return { ok: false, error: 'too_big' };
  let d;
  try { d = JSON.parse(text); } catch { return { ok: false, error: 'not_json' }; }
  const exams = new Set(examIds);
  if (d && d.v === 2 && typeof d.exam === 'string' && d.topics && typeof d.topics === 'object') return fromTracker(d, exams, now);
  if (!d || d.app !== APP || d.v !== 1 || !d.state || typeof d.state !== 'object') return { ok: false, error: 'not_ours' };
  const s = d.state;
  const state = { v: 1, settings: cleanSettings(s.settings, exams), plans: {}, days: {}, repairs: [] };
  for (const k of own(s.plans)) if (exams.has(k)) state.plans[k] = cleanPlan(s.plans[k]);
  for (const k of own(s.days)) if (isIso(k)) state.days[k] = { n: Math.min(9999, Math.max(0, +(s.days[k] || {}).n || 0)) };
  if (Array.isArray(s.repairs)) state.repairs = s.repairs.filter((r) => typeof r === 'string' && /^\d{4}-\d{2}-\d{2}@\d{4}-\d{2}-\d{2}$/.test(r)).slice(0, 200);
  const reviews = (Array.isArray(d.reviews) ? d.reviews.slice(0, MAX_REVIEWS) : []).map(cleanReview).filter(Boolean);
  return { ok: true, state, reviews, from: 'study' };
}

// Older Kalpa tracker backup: { v: 2, exam, topics: { id: { s, d, r, rd } }, days: [...], target }. Same topic ids.
function fromTracker(d, exams, now) {
  if (!exams.has(d.exam)) return { ok: false, error: 'unknown_exam' };
  const today = todayOf(now);
  const plan = cleanPlan({ examDate: d.target });
  for (const k of own(d.topics)) {
    const t = d.topics[k];
    if (!TOPIC_ID.test(k) || !t || !(+t.s >= 1)) continue;
    plan.started[k] = isIso(t.d) ? t.d : today;
    plan.cards[k] = newCard(now);   // due now: each one comes back as a review, then FSRS takes over
  }
  const days = {};
  for (const x of Array.isArray(d.days) ? d.days.slice(0, 4000) : []) if (isIso(x)) days[x] = { n: 1 };
  const state = { v: 1, settings: cleanSettings({ exam: d.exam, lang: d.lang, onboarded: false }, exams), plans: { [d.exam]: plan }, days, repairs: [] };
  return { ok: true, state, reviews: [], from: 'tracker' };
}
