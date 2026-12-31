// Pure maths for the moving charts: where every bar or line is at a moment. No drawing here (tests run in node).
// Bar race (Heer & Robertson 2007: staged, continuous transitions): values move linearly between periods; ranks are taken
// at K sub-steps per period and positions glide between them, so bars swap smoothly instead of jumping.
export const K = 10;

export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const easeInOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
export const easeOut = (t) => 1 - (1 - t) ** 3;

const val = (v) => (v === null || v === undefined || !Number.isFinite(v) ? 0 : v);

// Values of every name at fractional period position `pos` (0 .. periods-1).
export function valuesAt(values, pos) {
  const n = values[0] ? values[0].length : 0;
  if (!n) return values.map(() => 0);
  const p = clamp(pos, 0, n - 1), i = Math.floor(p), f = p - i;
  return values.map((row) => (i >= n - 1 ? val(row[n - 1]) : lerp(val(row[i]), val(row[i + 1]), f)));
}

// Rank order (0 = top) of each name for these values. Ties keep the original row order, so frames are repeatable.
export function ranks(vals) {
  const order = vals.map((v, i) => i).sort((a, b) => vals[b] - vals[a] || a - b);
  const r = new Array(vals.length);
  order.forEach((idx, k) => { r[idx] = k; });
  return r;
}

// One race frame: bars sorted by smooth rank, with the axis max of what is on screen.
export function raceFrame(values, pos, top = 10) {
  const n = values[0] ? values[0].length : 0;
  const p = clamp(pos, 0, Math.max(0, n - 1));
  const qa = Math.floor(p * K) / K, qb = Math.min(n - 1, qa + 1 / K), f = qb > qa ? (p - qa) / (qb - qa) : 0;
  const ra = ranks(valuesAt(values, qa)), rb = ranks(valuesAt(values, qb)), now = valuesAt(values, p);
  const bars = now.map((v, i) => ({ i, value: v, rank: lerp(ra[i], rb[i], f) }))
    .filter((b) => b.rank < top + 1)
    .sort((a, b) => a.rank - b.rank);
  const shown = bars.filter((b) => b.rank < top);
  const max = Math.max(1e-9, ...shown.map((b) => b.value));
  return { bars, max, period: Math.round(p) };
}

// Line chart drawn up to `pos`: each series gets its points so far plus a partial last point. ymax/ymin grow smoothly.
export function lineFrame(values, pos) {
  const n = values[0] ? values[0].length : 0;
  const p = clamp(pos, 0, Math.max(0, n - 1)), i = Math.floor(p), f = p - i;
  let ymax = -Infinity, ymin = Infinity;
  const series = values.map((row) => {
    const pts = [];
    for (let j = 0; j <= i && j < n; j++) if (row[j] !== null && Number.isFinite(row[j])) pts.push([j, row[j]]);
    if (i < n - 1 && f > 0 && row[i] !== null && row[i + 1] !== null) pts.push([i + f, lerp(row[i], row[i + 1], f)]);
    for (const [, y] of pts) { if (y > ymax) ymax = y; if (y < ymin) ymin = y; }
    return pts;
  });
  if (!Number.isFinite(ymax)) { ymax = 1; ymin = 0; }
  return { series, xmax: Math.max(1, p), ymax, ymin: Math.min(0, ymin), period: Math.round(p) };
}

// Rising columns for one period: each column grows with a small stagger (left to right), eased out.
export function columnsFrame(values, period, t, stagger = 0.08) {
  const n = values[0] ? values[0].length : 0;
  const j = clamp(period, 0, Math.max(0, n - 1));
  const cols = values.map((row, i) => {
    const local = clamp((t - i * stagger) / Math.max(0.2, 1 - stagger * values.length), 0, 1);
    return { i, target: val(row[j]), value: val(row[j]) * easeOut(local) };
  });
  return { cols, max: Math.max(1e-9, ...cols.map((c) => c.target)) };
}

// Scene time -> period position for a moving chart. The last `hold` seconds keep the final frame (Robertson 2008:
// animation alone is weak for analysis, so the end state stays on screen long enough to read).
export function posAt(t, duration, periods, hold = 1.5) {
  const play = Math.max(0.1, duration - Math.min(hold, duration * 0.4));
  return clamp(t / play, 0, 1) * Math.max(0, periods - 1);
}

// The leader at the end and how much it changed, for the closing call-out.
export function summary(values, names) {
  const n = values[0] ? values[0].length : 0;
  if (!n || !names.length) return null;
  const last = values.map((r) => val(r[n - 1]));
  const lead = last.indexOf(Math.max(...last));
  const first = values[lead].find((v) => v !== null && Number.isFinite(v));
  return { name: names[lead], value: last[lead], from: first ?? null, change: first ? (last[lead] - first) / Math.abs(first) : null };
}
