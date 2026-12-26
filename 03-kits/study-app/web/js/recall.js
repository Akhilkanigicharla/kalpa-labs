// What "test yourself" looks like for a topic. Practice testing beats rereading (Dunlosky et al. 2013) and mixed formats
// beat one format (Adesope et al. 2017), so each review rotates the format. We never invent facts: a prompt asks the
// student to recall the official topic from their own book; real questions appear only where a checked paper has them.
import { isQuant, isVocab } from './planner.js';

export const FORMATS = ['recall', 'explain', 'example', 'solve', 'use', 'mcq'];

// reps = reviews done so far for this topic; hasQs = checked questions exist for it.
export function formatFor(exam, topic, reps, hasQs) {
  const n = Math.max(0, reps | 0);
  if (hasQs && n % 2 === 0) return 'mcq';
  if (isVocab(topic)) return n % 2 ? 'use' : 'recall';
  const cycle = isQuant(exam, topic) ? ['solve', 'recall', 'solve', 'explain'] : ['recall', 'explain', 'example'];
  return cycle[n % cycle.length];
}

// Checked questions per topic id, from a practice paper whose sections are the topic lines word for word.
// Every question keeps its source (paper id + number) so the screen can say where it came from.
export function questionsByTopic(exam, papers) {
  const out = {};
  for (const p of papers || []) {
    const bySection = (p.sections || []).map((s) => exam.topics.find((t) => t.en === s.en || t.head === s.en));
    for (const q of p.questions || []) {
      const t = bySection[q.s];
      if (!t || !validQ(q)) continue;
      (out[t.id] = out[t.id] || []).push({ ...q, src: { paper: p.id, n: q.n, title: p.title, checked: p.checked }, passage: q.p != null ? (p.passages || [])[q.p] : null });
    }
  }
  return out;
}

function validQ(q) {
  return q && q.q && typeof q.q.en === 'string' && Array.isArray(q.o) && q.o.length >= 2 && q.o.length <= 6 &&
    Number.isInteger(q.a) && q.a >= 0 && q.a < q.o.length;
}

// A few questions for one sitting, not seen before where possible; stable order (seen ones last).
export function pickQuestions(list, seen, n = 3) {
  const s = new Set(seen || []);
  const key = (q) => q.src.paper + ':' + q.src.n;
  return [...(list || [])].sort((a, b) => (s.has(key(a)) - s.has(key(b))) || a.n - b.n).slice(0, n);
}
export const qKey = (q) => q.src.paper + ':' + q.src.n;

// Suggested grade from a quiz score; the student still taps the grade.
export function gradeFromScore(right, total) {
  if (!total) return null;
  const r = right / total;
  return r === 1 ? 'good' : r >= 0.5 ? 'hard' : 'again';
}
