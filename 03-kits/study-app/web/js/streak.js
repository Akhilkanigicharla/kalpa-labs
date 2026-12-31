// Weekly goal instead of a daily streak (Silverman & Barasch 2023: a broken daily streak makes people quit; one missed
// day does not matter for habits, Lally et al. 2010). A week counts when the student studied on `goal` of its 7 days.
// One free repair every 28 days rescues a week that ended one day short. Nothing here is shown to anyone else.
import { addDays, isIso, weekStart, daysBetween } from './dates.js';

export const REPAIR_EVERY = 28;

function countIn(set, start) {
  let n = 0;
  for (let i = 0; i < 7; i++) if (set.has(addDays(start, i))) n++;
  return n;
}

// days: study days ('YYYY-MM-DD'); repairs: 'weekMonday@dayUsed' rows; returns this week and the run of good weeks.
export function weekly(days, goal, repairs, today) {
  const set = new Set((days || []).filter(isIso));
  const fixed = new Set(repairedWeeks(repairs));
  const g = Math.min(7, Math.max(1, goal | 0));
  const start = weekStart(today);
  const done = countIn(set, start);
  const left = 7 - daysBetween(start, today) - 1 + (set.has(today) ? 0 : 1);   // days still open this week, today included
  const met = (w) => countIn(set, w) >= g || fixed.has(w);
  let run = 0;
  for (let w = addDays(start, -7); met(w) && run < 520; w = addDays(w, -7)) run++;
  const thisMet = done >= g;
  const last = addDays(start, -7);
  const lastDone = countIn(set, last);
  const firstDay = [...set].sort()[0];
  const lastCounts = !!firstDay && firstDay < start;   // no study before this week = nothing to repair yet
  return {
    week: start, done, goal: g, met: thisMet, left: Math.max(0, left), canStill: done + Math.max(0, left) >= g,
    streak: run + (thisMet ? 1 : 0),
    repair: lastCounts && !met(last) && lastDone === g - 1 && canRepair(repairs, today) ? last : null,
  };
}

// A repair is free once every 28 days, counted from the day it was used.
export function canRepair(repairs, today) {
  return !(repairs || []).some((r) => {
    const used = String(r).split('@')[1] || addDays(String(r).split('@')[0], 7);
    return isIso(used) && daysBetween(used, today) < REPAIR_EVERY;
  });
}

// Week Mondays from stored repairs (both forms), for weekly().
export const repairedWeeks = (repairs) => (repairs || []).map((r) => String(r).split('@')[0]).filter(isIso);
