// Calendar helpers. A study day is the student's own local day, written 'YYYY-MM-DD' (same rule as the tracker app).
// Review times are stored as full ISO times in UTC; only the screen turns them into the local day.
const ISO = /^\d{4}-\d{2}-\d{2}$/;

const pad = (n) => (n < 10 ? '0' : '') + n;
export const iso = (d) => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
export const parse = (s) => { const p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); };
export function isIso(s) {
  if (typeof s !== 'string' || !ISO.test(s)) return false;
  const d = parse(s);
  return !isNaN(d) && iso(d) === s;
}
export const addDays = (s, n) => { const d = parse(s); d.setDate(d.getDate() + n); return iso(d); };
export const daysBetween = (a, b) => Math.round((parse(b) - parse(a)) / 864e5);
export const todayOf = (now) => iso(now instanceof Date ? now : new Date(now));
// Weeks start on Monday (India and most of the world outside the US count it so).
export function weekStart(s) { const dow = (parse(s).getDay() + 6) % 7; return addDays(s, -dow); }
