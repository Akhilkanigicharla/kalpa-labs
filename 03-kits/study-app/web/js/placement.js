// Placement: where the student starts in each subject (Mindspark RCT: teaching at the student's real level helps).
// A subject gets a short quiz only when checked questions exist for its topics; otherwise the student rates it
// themselves. The level (0-3) only changes the order of study (weaker subjects come round more often), never skips topics.
import { subjectsIn } from './planner.js';

export const LEVELS = [0, 1, 2, 3];   // never studied · studied a little · studied well · can teach it
const PER_SUBJECT = 5;

export function steps(exam, picked, qsByTopic) {
  return subjectsIn(exam, picked).map((i) => {
    const topics = exam.topics.filter((t) => t.sub === i && (qsByTopic[t.id] || []).length);
    if (!topics.length) return { sub: i, mode: 'rate' };
    const qs = [];
    for (let k = 0; qs.length < PER_SUBJECT && k < PER_SUBJECT; k++)   // one question per topic, round by round
      for (const t of topics) if (qs.length < PER_SUBJECT && qsByTopic[t.id][k]) qs.push({ ...qsByTopic[t.id][k], topic: t.id });
    return { sub: i, mode: 'quiz', qs };
  });
}

export function levelFromQuiz(right, total) {
  if (!total) return 1;
  const r = right / total;
  return r >= 0.9 ? 3 : r >= 0.6 ? 2 : r >= 0.3 ? 1 : 0;
}

export const cleanLevel = (x) => (LEVELS.includes(+x) ? +x : 1);
