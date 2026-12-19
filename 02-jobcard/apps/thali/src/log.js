// Food diary maths: an entry's nutrients, oil level, day and week totals. Pure functions.
import { BY_ID, gramsFor } from './foods.js';

export const MEALS = ['breakfast', 'lunch', 'snacks', 'dinner'];
// Oil level changes only the fat of dishes tagged "oil": less = 60%, home = 100%, restaurant = 160%.
export const OIL = { less: 0.6, home: 1, restaurant: 1.6 };
const MAX_QTY = 50;

/** Nutrients for one entry. Custom/AI entries carry their own per100; unknown foods give null. */
export function entryNutrients(entry) {
  const food = entry.foodId ? BY_ID.get(entry.foodId) : null;
  const per100 = food ? food.per100 : entry.per100;
  if (!per100) return null;
  const grams = food ? gramsFor(food, entry.qty, entry.unit) : Math.max(0, Number(entry.grams) || 0);
  const k = grams / 100;
  let fat = per100.f * k;
  let kcal = per100.kcal * k;
  if (food && food.tags.includes('oil')) {
    const m = OIL[entry.oil] ?? 1;
    const extra = fat * (m - 1);
    fat += extra; kcal += extra * 9;
  }
  return { grams: r1(grams), kcal: Math.round(kcal), p: r1(per100.p * k), c: r1(per100.c * k), f: r1(fat), fib: r1(per100.fib * k) };
}

/** Make a clean entry from user or parser input; throws on anything we can't trust. */
export function makeEntry({ foodId, qty = 1, unit, meal = 'lunch', oil = 'home', date, name, per100, grams, source = 'manual' }, now = new Date()) {
  const q = Number(qty);
  if (!Number.isFinite(q) || q <= 0 || q > MAX_QTY) throw new RangeError('qty');
  if (!MEALS.includes(meal)) throw new RangeError('meal');
  if (!(oil in OIL)) throw new RangeError('oil');
  const d = date || localDate(now);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) throw new RangeError('date');
  const base = { id: uid(now), date: d, meal, qty: r2(q), oil, source, at: now.toISOString() };
  if (foodId) {
    const food = BY_ID.get(foodId);
    if (!food) throw new RangeError('food');
    return { ...base, foodId, unit: (food.units[unit] || unit === 'g') ? unit : food.unit };
  }
  // Custom food (typed by the user or estimated by AI): name + nutrients per 100 g + grams eaten.
  const clean = String(name || '').replace(/[\u0000-\u001f<>]/g, '').trim().slice(0, 60);
  if (!clean) throw new RangeError('name');
  const p = per100 || {};
  const nums = ['kcal', 'p', 'c', 'f', 'fib'].map((k) => Number(p[k] ?? 0));
  if (nums.some((n) => !Number.isFinite(n) || n < 0) || nums[0] > 900) throw new RangeError('per100');
  const g = Number(grams);
  if (!Number.isFinite(g) || g <= 0 || g > 3000) throw new RangeError('grams');
  const [kcal, pp, c, f, fib] = nums;
  return { ...base, name: clean, grams: r1(g), per100: { kcal, p: pp, c, f, fib }, unit: 'g' };
}

/** Totals for a list of entries. */
export function totals(entries) {
  const t = { kcal: 0, p: 0, c: 0, f: 0, fib: 0 };
  for (const e of entries) {
    const n = entryNutrients(e);
    if (!n) continue;
    t.kcal += n.kcal; t.p += n.p; t.c += n.c; t.f += n.f; t.fib += n.fib;
  }
  return { kcal: Math.round(t.kcal), p: Math.round(t.p), c: Math.round(t.c), f: Math.round(t.f), fib: Math.round(t.fib) };
}

export function byMeal(entries) {
  const out = Object.fromEntries(MEALS.map((m) => [m, []]));
  for (const e of entries) (out[e.meal] || out.snacks).push(e);
  return out;
}

/** Last `days` dates (oldest first) with kcal and protein totals, for the week chart. */
export function series(entries, endDate, days = 7) {
  const byDate = new Map();
  for (const e of entries) { if (!byDate.has(e.date)) byDate.set(e.date, []); byDate.get(e.date).push(e); }
  const out = [];
  for (let i = days - 1; i >= 0; i--) {
    const d = addDays(endDate, -i);
    const t = totals(byDate.get(d) || []);
    out.push({ date: d, kcal: t.kcal, p: t.p, logged: byDate.has(d) });
  }
  return out;
}

/** Days in a row, ending today or yesterday, with at least one entry. */
export function streak(entries, today) {
  const dates = new Set(entries.map((e) => e.date));
  let d = dates.has(today) ? today : addDays(today, -1);
  let n = 0;
  while (dates.has(d) && n < 3650) { n++; d = addDays(d, -1); }
  return n;
}

/** Meal suggestion by local hour, so "log" defaults to the meal you are probably eating. */
export function mealForHour(h) {
  if (h >= 4 && h < 11) return 'breakfast';
  if (h >= 11 && h < 16) return 'lunch';
  if (h >= 16 && h < 19) return 'snacks';
  return 'dinner';
}

export function localDate(d = new Date()) {
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

export function addDays(iso, n) {
  const [y, m, d] = iso.split('-').map(Number);
  const t = new Date(Date.UTC(y, m - 1, d + n));
  return t.toISOString().slice(0, 10);
}

let seq = 0;
function uid(now) { seq = (seq + 1) % 1e6; return `${now.getTime().toString(36)}-${seq.toString(36)}-${Math.random().toString(36).slice(2, 7)}`; }
function r1(n) { return Math.round(n * 10) / 10; }
function r2(n) { return Math.round(n * 100) / 100; }
