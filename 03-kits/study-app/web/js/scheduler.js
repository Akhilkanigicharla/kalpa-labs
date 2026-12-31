// Revision scheduling with FSRS through ts-fsrs 5.4.2 (MIT, vendored unmodified). One card per syllabus topic.
// Short-term (minute) steps are off: a topic is studied for a day, so the next test is days later (Adesope et al. 2017:
// the first re-test 1-6 days later works best). Every grade is logged with the fields FSRS's optimizer needs later.
import { fsrs, generatorParameters, createEmptyCard, Rating } from '../vendor/ts-fsrs-5.4.2.js';
import { iso } from './dates.js';

export const TS_FSRS_VERSION = '5.4.2';
export const GRADES = ['again', 'hard', 'good', 'easy'];
const RATING = { again: Rating.Again, hard: Rating.Hard, good: Rating.Good, easy: Rating.Easy };
export const RETENTION = { def: 0.9, min: 0.75, max: 0.97 };
const DATE_KEYS = ['due', 'last_review'];
const NUM_KEYS = ['stability', 'difficulty', 'elapsed_days', 'scheduled_days', 'reps', 'lapses', 'learning_steps', 'state'];

export function clampRetention(x) {
  const n = +x;
  return Number.isFinite(n) ? Math.round(Math.min(RETENTION.max, Math.max(RETENTION.min, n)) * 100) / 100 : RETENTION.def;
}

const cache = new Map();
export function engine(retention = RETENTION.def) {
  const r = clampRetention(retention);
  if (!cache.has(r)) cache.set(r, fsrs(generatorParameters({ request_retention: r, enable_fuzz: false, enable_short_term: false })));
  return cache.get(r);
}

// Cards are stored as plain JSON (IndexedDB and backup files): dates as ISO strings.
export function toJSON(card) {
  const o = {};
  for (const k of NUM_KEYS) o[k] = +card[k] || 0;
  for (const k of DATE_KEYS) o[k] = card[k] ? new Date(card[k]).toISOString() : null;
  return o;
}
export function fromJSON(o) {
  if (!o || typeof o !== 'object') return null;
  const due = new Date(o.due);
  if (isNaN(due)) return null;
  const c = { due, last_review: o.last_review ? new Date(o.last_review) : undefined };
  for (const k of NUM_KEYS) {
    const n = +o[k];
    if (!Number.isFinite(n) || n < 0) return null;
    c[k] = n;
  }
  if (c.state > 3 || c.difficulty > 10.5) return null;
  return c;
}

export const newCard = (now) => toJSON(createEmptyCard(new Date(now)));

// Grade one recall. Returns the next card and one review-log row: { topic, t, grade, rating, state, s, d, elapsed, next, format }.
export function grade(cardJSON, g, now, retention, extra = {}) {
  if (!RATING[g]) throw new Error('unknown grade ' + g);
  const card = fromJSON(cardJSON) || createEmptyCard(new Date(now));
  const at = new Date(now);
  const r = engine(retention).next(card, at, RATING[g]);
  const next = toJSON(r.card);
  return {
    card: next,
    log: { topic: extra.topic || '', t: at.toISOString(), grade: g, rating: RATING[g], state: r.log.state,
      s: Math.round(r.card.stability * 1e4) / 1e4, d: Math.round(r.card.difficulty * 1e4) / 1e4,
      elapsed: r.log.elapsed_days, next: next.scheduled_days, format: extra.format || 'recall', retention: clampRetention(retention) },
  };
}

// The local day a card falls due ('YYYY-MM-DD'): a card due at any time today counts as today's review.
export const dueDay = (cardJSON) => iso(new Date(cardJSON.due));
export const isDue = (cardJSON, today) => !!cardJSON && dueDay(cardJSON) <= today;

// Chance of remembering now, 0-1 (FSRS forgetting curve). A card never reviewed has no estimate.
export function recallChance(cardJSON, now, retention) {
  const c = fromJSON(cardJSON);
  if (!c || !c.reps) return null;
  return +engine(retention).get_retrievability(c, new Date(now), false);
}

// What each grade would give, in days, for the buttons ("Got it · 3 days").
export function preview(cardJSON, now, retention) {
  const card = fromJSON(cardJSON) || createEmptyCard(new Date(now));
  const all = engine(retention).repeat(card, new Date(now));
  const out = {};
  for (const g of GRADES) out[g] = all[RATING[g]].card.scheduled_days;
  return out;
}
