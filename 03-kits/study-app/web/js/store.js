// App state on the phone: one 'state' record (settings, one plan per exam, study days, streak repairs) + the review log.
// Every change is saved at once (autosave). Functions here touch no DOM, so the screens stay thin.
import { grade, newCard, isDue, clampRetention } from './scheduler.js';
import { cleanSettings, cleanPlan, exportText, parseBackup } from './backup.js';
import { todayOf } from './dates.js';
import { isVocab } from './planner.js';

export function fresh(now) {
  return { v: 1, settings: { lang: '', exam: '', hours: 3, goal: 5, retention: 0.9, onboarded: false, created: new Date(now).toISOString() }, plans: {}, days: {}, repairs: [] };
}

export async function load(db, examIds, now) {
  const raw = await db.get('state');
  if (!raw) return fresh(now);
  const ex = new Set(examIds);
  const st = { v: 1, settings: { ...cleanSettings(raw.settings, ex), lang: raw.settings && raw.settings.lang === 'te' ? 'te' : raw.settings && raw.settings.lang === 'en' ? 'en' : '' },
    plans: {}, days: raw.days && typeof raw.days === 'object' ? raw.days : {}, repairs: Array.isArray(raw.repairs) ? raw.repairs : [] };
  for (const k of Object.keys(raw.plans || {})) if (ex.has(k)) st.plans[k] = cleanPlan(raw.plans[k]);
  return st;
}

export const save = (db, st) => db.put('state', st);

export function plan(st, exam = st.settings.exam) {
  if (!st.plans[exam]) st.plans[exam] = cleanPlan({});
  return st.plans[exam];
}

export function markDay(st, day) {
  st.days[day] = { n: ((st.days[day] && st.days[day].n) || 0) + 1 };
}

// First study of a topic: it is now "started" and gets its FSRS card from the first grade.
export async function study(db, st, topicId, g, now, format) {
  const p = plan(st);
  const day = todayOf(now);
  if (!p.started[topicId]) p.started[topicId] = day;
  return review(db, st, topicId, g, now, format);
}

export async function review(db, st, topicId, g, now, format) {
  const p = plan(st);
  const r = grade(p.cards[topicId] || newCard(now), g, now, st.settings.retention, { topic: topicId, format });
  p.cards[topicId] = r.card;
  if (!p.started[topicId]) p.started[topicId] = todayOf(now);
  markDay(st, todayOf(now));
  await save(db, st);
  await db.addReview({ exam: st.settings.exam, ...r.log });
  return r;
}

// Due topics for today, oldest due first, then interleaved across subjects (word lists kept together at the end).
export function dueToday(st, exam, today) {
  const p = plan(st, exam.id);
  const by = new Map(exam.topics.map((t) => [t.id, t]));
  const due = Object.entries(p.cards).filter(([id, c]) => by.has(id) && isDue(c, today)).sort((a, b) => (a[1].due < b[1].due ? -1 : 1)).map(([id]) => id);
  return interleave(exam, due);
}

export function interleave(exam, ids) {
  const by = new Map(exam.topics.map((t) => [t.id, t]));
  const words = ids.filter((i) => isVocab(by.get(i)));
  const rest = ids.filter((i) => !words.includes(i));
  const groups = new Map();
  for (const i of rest) { const s = by.get(i).sub; if (!groups.has(s)) groups.set(s, []); groups.get(s).push(i); }
  const out = [];
  while (out.length < rest.length) for (const g of groups.values()) if (g.length) out.push(g.shift());
  return out.concat(words);
}

export const setRetention = (st, x) => { st.settings.retention = clampRetention(x); };

export async function backupText(db, st, now) {
  return exportText(st, await db.reviews(), now);
}

export async function restore(db, text, examIds, now) {
  const r = parseBackup(text, examIds, now);
  if (!r.ok) return r;
  const st = { ...fresh(now), ...r.state, settings: { ...fresh(now).settings, ...r.state.settings } };
  await db.replaceAll({ state: st }, r.reviews);
  return { ok: true, state: st, from: r.from, reviews: r.reviews.length };
}

export async function wipe(db, now) {
  const st = fresh(now);
  await db.replaceAll({ state: st }, []);
  return st;
}
