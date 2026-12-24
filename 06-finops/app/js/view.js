// Pure helpers for the page (no DOM): money and number formats, chart geometry, the evidence sentences and the
// {{placeholder}} filling of the paid pack. Kept apart from main.js so node tests cover them (tests/js/view.test.mjs).

export const CURRENCIES = ["USD", "INR"];

// Money from USD: in INR only with a dated reference rate; without one the page stays in USD and says why.
export function money(usd, { currency = "USD", fx = null, digits = null } = {}) {
  if (usd === null || usd === undefined || !Number.isFinite(usd)) return "unpriced";
  const inr = currency === "INR" && fx && fx.inr_per_usd > 0;
  const v = inr ? usd * fx.inr_per_usd : usd;
  const abs = Math.abs(v);
  const d = digits ?? (abs === 0 ? 2 : abs < 0.01 ? 4 : abs < 1 ? 3 : abs >= 10000 ? 0 : 2);
  return new Intl.NumberFormat(inr ? "en-IN" : "en-US", { style: "currency", currency: inr ? "INR" : "USD",
    minimumFractionDigits: d, maximumFractionDigits: d }).format(v);
}

export const pct = (x, d = 0) => (Number.isFinite(x) ? `${(x * 100).toFixed(d)}%` : "–");

export function num(n) {
  if (!Number.isFinite(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e9) return `${(n / 1e9).toFixed(1)}B`;
  if (a >= 1e6) return `${(n / 1e6).toFixed(1)}M`;
  if (a >= 1e4) return `${(n / 1e3).toFixed(0)}k`;
  return new Intl.NumberFormat("en-US").format(Math.round(n));
}

export function day(d) {
  if (!d || !/^\d{4}-\d{2}-\d{2}/.test(d)) return "";
  return new Date(`${d.slice(0, 10)}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
}

// "openai|gpt-4o" -> {provider, model}
export function splitKey(k) {
  const i = String(k).indexOf("|");
  return i < 0 ? { provider: "", model: String(k) } : { provider: k.slice(0, i), model: k.slice(i + 1) };
}

// Trend chart geometry in a W x H box: one point per day, y from 0 to the max (or the forecast top).
export function chartGeometry(series, { w = 640, h = 220, pad = [12, 8, 24, 44] } = {}) {
  const [pt, pr, pb, pl] = pad;
  if (!series || !series.length) return null;
  const max = Math.max(...series.map((d) => d.cost), 0) || 1;
  const nice = niceMax(max);
  const iw = w - pl - pr, ih = h - pt - pb, n = series.length;
  const x = (i) => pl + (n === 1 ? iw / 2 : (i * iw) / (n - 1));
  const y = (v) => pt + ih - (v / nice) * ih;
  const pts = series.map((d, i) => [x(i), y(d.cost)]);
  const line = pts.map(([a, b], i) => `${i ? "L" : "M"}${a.toFixed(1)} ${b.toFixed(1)}`).join("");
  const area = `${line}L${pts[n - 1][0].toFixed(1)} ${(pt + ih).toFixed(1)}L${pts[0][0].toFixed(1)} ${(pt + ih).toFixed(1)}Z`;
  const ticks = [0, 0.5, 1].map((f) => ({ v: nice * f, y: y(nice * f) }));
  return { w, h, line, area, pts, ticks, x, y, max: nice, base: pt + ih, left: pl, right: w - pr };
}

export function niceMax(v) {
  if (!(v > 0)) return 1;
  const p = 10 ** Math.floor(Math.log10(v)), f = v / p;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
}

// One sentence per evidence source for the controls table, from the buyer's own X-ray (or what is still needed).
export function evidence(kind, x) {
  if (kind === "you") return "Needs your input: name the owner and attach your own record.";
  if (!x || !x.summary) return "Run the X-ray above with your usage files to fill this in.";
  const s = x.summary, models = s.byModel.length, provs = x.providers.filter((p) => p !== "?");
  switch (kind) {
    case "inventory": return `${models} model${models === 1 ? "" : "s"} across ${provs.length} provider${provs.length === 1 ? "" : "s"} (${provs.join(", ")}) seen in usage ${x.period}.`;
    case "providers": return `Providers in use: ${provs.join(", ") || "none named"}. Each needs a current data-processing agreement on file.`;
    case "features": return `${s.byFeature.filter((g) => g.key).length} features tagged; ${pct(s.unattributed.feature)} of cost has no feature tag.`;
    case "pii": return x.piiTotal ? `The scan found ${x.piiTotal} possible personal-data values (${x.piiTypes}) in the usage files; values were not kept.` : "The scan found no personal-data patterns in the usage files.";
    case "anomalies": return s.anomalies.flags.length ? `${s.anomalies.flags.length} cost spike day${s.anomalies.flags.length === 1 ? "" : "s"} flagged (robust z-score over 3.5).` : `No cost spike flagged over ${s.span} days${s.anomalies.note ? ` (${s.anomalies.note})` : ""}.`;
    case "monitoring": return "Not shown by a one-time export: set up the 30-day monitoring plan in section 4 and keep its alerts.";
    case "logs": return `Usage records from ${x.files} file${x.files === 1 ? "" : "s"}, ${x.period}, ${num(x.records)} rows.`;
    case "policy": return "Policy templates in section 2, filled with your numbers; approval by your owner is still needed.";
    case "aiact": return "EU AI Act dates table in section 3; check which apply to you with your lawyer.";
    default: return "";
  }
}

// Fill {{name}} from vals; anything unknown stays visible as [name] so nothing is silently blank.
export function fill(text, vals) {
  return String(text).replace(/\{\{([a-z_]+)\}\}/g, (_, k) => {
    const v = vals[k];
    return v === undefined || v === null || v === "" ? `[${k.replace(/_/g, " ")}]` : String(v);
  });
}

export function packValues(x, form = {}, opts = {}) {
  const s = x && x.summary;
  const f = s && s.forecast;
  const m = (v) => money(v, opts);
  return {
    company: (form.company || "").trim().slice(0, 80) || null,
    owner: (form.owner || "").trim().slice(0, 80) || null,
    budget: Number(form.budget) > 0 ? m(Number(form.budget) / (opts.currency === "INR" && opts.fx ? opts.fx.inr_per_usd : 1)) : null,
    model_count: s ? s.byModel.length : null,
    provider_list: x ? x.providers.filter((p) => p !== "?").join(", ") : null,
    period: x ? x.period : null,
    per_request: s && s.perReq !== null ? m(s.perReq) : null,
    unattributed_customer: s ? pct(s.unattributed.customer) : null,
    forecast: f ? m(f.projected) : null,
    forecast_month: f ? f.month : null,
    forecast_note: f ? (f.lowConfidence ? `low confidence: only ${f.days} days of data` : `range ${m(f.low)} to ${m(f.high)}`) : null,
    pii_summary: x ? (x.piiTotal ? `${x.piiTotal} possible personal-data values (${x.piiTypes})` : "no personal-data patterns found") : null,
  };
}

// The whole pack as Markdown (the download), filled the same way as the page.
export function packMarkdown(pack, vals, x) {
  const L = [`# AI audit pack${vals.company ? `: ${vals.company}` : ""}`, "", `> ${pack.notice}`, "",
    `Prepared with Ledger Peaks (pack version ${pack.version}). Usage period: ${vals.period || "not loaded"}.`, "",
    "## 1. Controls and evidence", "", "| Framework | Ref | Control | Evidence from your X-ray |", "|---|---|---|---|"];
  for (const c of pack.controls) L.push(`| ${c.framework} | ${c.ref} | ${md(c.title)} | ${md(evidence(c.evidence, x))} |`);
  L.push("", "## 2. Guardrails policy set", "");
  for (const p of pack.policies) {
    L.push(`### ${fill(p.title, vals)}`, "");
    for (const para of p.paras || []) L.push(fill(para, vals), "");
    for (const li of p.list || []) L.push(`- ${fill(li, vals)}`);
    L.push("");
  }
  L.push("## 3. EU AI Act dates", "", "| Date | What applies |", "|---|---|");
  for (const a of pack.ai_act) L.push(`| ${a.date} | ${md(a.what)} |`);
  L.push("", "## 4. 30-day monitoring setup (free, self-hosted)", "");
  for (const s of pack.monitoring) L.push(`- ${fill(s, vals)}`);
  L.push("", "## Sources", "");
  for (const s of pack.sources) L.push(`- ${s}`);
  L.push("", `> ${pack.notice}`, "");
  return L.join("\n");
}
const md = (s) => String(s).replace(/\|/g, "\\|").replace(/\n/g, " ");
