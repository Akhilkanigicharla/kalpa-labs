// The X-ray numbers: totals, cost by model / feature / customer / day, unattributed share, anomalies and a month-end
// forecast. Everything is computed from the buyer's own records; nothing here assumes a saving.
// Anomalies: robust z-score on daily cost, z = 0.6745 (x - median) / MAD, flagged above 3.5 (Iglewicz and Hoaglin, 1993),
// so one big spike does not hide a second one the way a mean and standard deviation would.
// Forecast: least-squares line through the last 30 days of daily cost. Under 30 days of data it is marked low confidence
// (FinOps Foundation, Oct 2026: measure a 30-60 day baseline before setting budgets).
export const Z_FLAG = 3.5;
export const BASELINE_DAYS = 30;
export const TOP = 50;

function group(records, keyFn) {
  const m = new Map();
  for (const r of records) {
    const k = keyFn(r);
    let g = m.get(k);
    if (!g) m.set(k, (g = { key: k, cost: 0, req: 0, inTok: 0, outTok: 0, cr: 0, n: 0, unpriced: 0, billed: 0 }));
    g.cost += r.cost; g.req += r.req; g.inTok += r.inTok; g.outTok += r.outTok; g.cr += r.cr; g.n++;
    if (r.costSrc === "unpriced") g.unpriced++;
    if (r.costSrc === "billed") g.billed++;
  }
  return [...m.values()].sort((a, b) => b.cost - a.cost || b.inTok + b.outTok - (a.inTok + a.outTok));
}

export const median = (xs) => {
  if (!xs.length) return 0;
  const s = [...xs].sort((a, b) => a - b), h = s.length >> 1;
  return s.length % 2 ? s[h] : (s[h - 1] + s[h]) / 2;
};

export function anomalies(series) {
  if (series.length < 7) return { flags: [], note: "Needs at least 7 days of data." };
  const xs = series.map((d) => d.cost), med = median(xs);
  let mad = median(xs.map((x) => Math.abs(x - med)));
  let k = 0.6745;
  if (mad === 0) { mad = xs.reduce((s, x) => s + Math.abs(x - med), 0) / xs.length; k = 0.7979; }   // mean absolute deviation fallback
  if (mad === 0) return { flags: [], note: "Daily cost does not vary." };
  const flags = series.map((d) => ({ day: d.day, cost: d.cost, z: (k * (d.cost - med)) / mad, median: med }))
    .filter((f) => Math.abs(f.z) > Z_FLAG).sort((a, b) => Math.abs(b.z) - Math.abs(a.z));
  return { flags, note: "" };
}

export function daysBetween(a, b) {
  return Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86400000);
}

// Fill missing days with 0 so a quiet day counts as a day.
export function dailySeries(records) {
  const by = new Map();
  for (const r of records) by.set(r.day, (by.get(r.day) || 0) + r.cost);
  const days = [...by.keys()].sort();
  if (!days.length) return [];
  const out = [], n = daysBetween(days[0], days[days.length - 1]);
  for (let i = 0; i <= Math.min(n, 3660); i++) {
    const day = new Date(Date.parse(`${days[0]}T00:00:00Z`) + i * 86400000).toISOString().slice(0, 10);
    out.push({ day, cost: by.get(day) || 0 });
  }
  return out;
}

export function forecast(series) {
  if (series.length < 3) return null;
  const pts = series.slice(-BASELINE_DAYS), n = pts.length;
  const mx = (n - 1) / 2, my = pts.reduce((s, p) => s + p.cost, 0) / n;
  let sxy = 0, sxx = 0;
  pts.forEach((p, i) => { sxy += (i - mx) * (p.cost - my); sxx += (i - mx) ** 2; });
  const slope = sxx ? sxy / sxx : 0, icept = my - slope * mx;
  const resid = Math.sqrt(pts.reduce((s, p, i) => s + (p.cost - (icept + slope * i)) ** 2, 0) / Math.max(1, n - 2));
  const last = series[series.length - 1].day, [y, m] = last.split("-").map(Number);
  const monthDays = new Date(Date.UTC(y, m, 0)).getUTCDate(), today = Number(last.slice(8, 10)), left = monthDays - today;
  const soFar = series.filter((d) => d.day.startsWith(last.slice(0, 7))).reduce((s, d) => s + d.cost, 0);
  let rest = 0;
  for (let i = 1; i <= left; i++) rest += Math.max(0, icept + slope * (n - 1 + i));
  const spread = 1.96 * resid * Math.sqrt(Math.max(left, 1));
  return { month: last.slice(0, 7), soFar, projected: soFar + rest, low: Math.max(soFar, soFar + rest - spread), high: soFar + rest + spread,
    perDaySlope: slope, daysLeft: left, lowConfidence: series.length < BASELINE_DAYS, days: series.length };
}

export function analyze(records, { harnessMonthly = 0 } = {}) {
  const total = records.reduce((s, r) => s + r.cost, 0);
  const req = records.reduce((s, r) => s + r.req, 0);
  const series = dailySeries(records);
  const span = series.length;
  const noCust = records.filter((r) => !r.customer).reduce((s, r) => s + r.cost, 0);
  const noFeat = records.filter((r) => !r.feature).reduce((s, r) => s + r.cost, 0);
  const harness = harnessMonthly > 0 ? (harnessMonthly * span) / 30 : 0;
  const customers = group(records.filter((r) => r.customer), (r) => r.customer);
  return {
    total, req, span, first: series[0]?.day || null, last: series[span - 1]?.day || null,
    inTok: records.reduce((s, r) => s + r.inTok, 0), outTok: records.reduce((s, r) => s + r.outTok, 0),
    perReq: req ? total / req : null, perReqAll: req ? (total + harness) / req : null, harness,
    unattributed: { customer: total ? noCust / total : 0, feature: total ? noFeat / total : 0 },
    byModel: group(records, (r) => `${r.provider || "?"}|${r.model}`).slice(0, TOP),
    byFeature: group(records, (r) => r.feature || "(no feature tag)").slice(0, TOP),
    byCustomer: customers.slice(0, TOP), customerCount: customers.length,
    topCustomerShare: total && customers.length ? customers.slice(0, Math.max(1, Math.ceil(customers.length / 10))).reduce((s, c) => s + c.cost, 0) / total : 0,
    series, anomalies: anomalies(series), forecast: forecast(series),
    cachedShare: (() => { const i = records.reduce((s, r) => s + r.inTok, 0); return i ? records.reduce((s, r) => s + r.cr, 0) / i : 0; })(),
  };
}
