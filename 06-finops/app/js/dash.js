// Ledger Peaks dashboard: filters (autosaved), KPIs, daily cost chart, spikes and the cost tables.
import { $, h, sv, write } from "./dom.js";
import { st, KEYS, $m, send } from "./state.js";
import { pct, num, day, splitKey, chartGeometry } from "./view.js";
import { drawWhatif, drawPii, drawQuality } from "./panels.js";
import { drawPack } from "./pack.js";

export function syncShell() {
  const any = [...st.files.keys()].some((id) => !st.hidden.has(id));
  const done = [...st.files.entries()].some(([id, f]) => !st.hidden.has(id) && f.status === "done");
  const busy = [...st.files.entries()].some(([id, f]) => !st.hidden.has(id) && f.status === "reading");
  $("#skeleton").hidden = !(busy && !done);
  $("#dash").hidden = !done || !st.result;
  $("#xray-empty").hidden = any;
  $("#clear").hidden = !any;
}

// ---------- settings (autosaved) ----------
let tSet = null;
export function setSetting(patch, { now = false } = {}) {
  Object.assign(st.settings, patch);
  const ok = write(KEYS.settings, st.settings);
  const s = $("#saved");
  if (s) { s.textContent = ok ? "Settings saved on this device" : "Settings not saved (private browsing)"; s.classList.add("show"); clearTimeout(s._t); s._t = setTimeout(() => s.classList.remove("show"), 1600); }
  clearTimeout(tSet);
  const go = () => send({ type: "settings", s: st.settings });
  if (now) go(); else tSet = setTimeout(go, 140);
  if ("currency" in patch || "mask" in patch) draw();
}

// ---------- dashboard ----------
// ---------- dashboard ----------
let built = false;
function buildDash() {
  const d = $("#dash");
  const field = (label, input, hint) => h("label", { class: "field" }, h("span", { text: label }), input, hint ? h("small", { class: "muted", text: hint }) : null);
  const cur = h("select", { id: "f-cur", on: { change: (e) => setSetting({ currency: e.target.value }) } },
    h("option", { value: "USD", text: "US dollars ($)" }), h("option", { value: "INR", text: "Indian rupees (₹)" }));
  const prov = h("select", { id: "f-prov", on: { change: (e) => setSetting({ provider: e.target.value }, { now: true }) } });
  const from = h("input", { type: "date", id: "f-from", on: { change: (e) => setSetting({ from: e.target.value }, { now: true }) } });
  const to = h("input", { type: "date", id: "f-to", on: { change: (e) => setSetting({ to: e.target.value }, { now: true }) } });
  const harness = h("input", { type: "number", id: "f-harness", min: "0", max: "100000000", step: "any", inputmode: "decimal", placeholder: "0",
    on: { input: (e) => { const v = Number(e.target.value); const bad = !(v >= 0) || v > 1e8; e.target.setAttribute("aria-invalid", bad ? "true" : "false");
      $("#f-harness-err").textContent = bad ? "Enter a positive number, or leave it empty." : "";
      if (!bad) setSetting({ harness: inUsd(v) }); } } });
  const mask = h("input", { type: "checkbox", id: "f-mask", on: { change: (e) => setSetting({ mask: e.target.checked }) } });
  d.replaceChildren(
    h("div", { class: "toolbar", role: "group", "aria-label": "Filters" },
      field("Currency", cur), field("Provider", prov), field("From", from), field("To", to),
      h("label", { class: "field" }, h("span", { id: "f-harness-l", text: "Other monthly AI costs" }), harness,
        h("small", { class: "muted", text: "Vector DB, embeddings, hosting. Adds to cost per request." }), h("small", { class: "err", id: "f-harness-err", "aria-live": "polite" })),
      h("label", { class: "check" }, mask, h("span", { text: "Mask customer IDs on screen and in exports" })),
      h("p", { class: "saved small", id: "saved", "aria-live": "polite" })),
    h("div", { class: "kpis", id: "kpis" }),
    h("section", { class: "card", "aria-labelledby": "trend-h" }, h("div", { class: "sec-head" }, h("h3", { id: "trend-h", text: "Daily cost" }), h("p", { class: "small muted", id: "trend-sub" })),
      h("figure", { class: "chart", id: "chart" }), h("p", { class: "small chart-read", id: "chart-read", "aria-live": "polite" })),
    h("section", { class: "card", "aria-labelledby": "anom-h" }, h("h3", { id: "anom-h", text: "Cost spikes" }), h("div", { id: "anom" })),
    h("div", { class: "grid2" },
      h("section", { class: "card", "aria-labelledby": "tm-h" }, h("h3", { id: "tm-h", text: "By model" }), h("div", { id: "t-model" })),
      h("section", { class: "card", "aria-labelledby": "tf-h" }, h("h3", { id: "tf-h", text: "By feature" }), h("div", { id: "t-feature" }))),
    h("section", { class: "card", "aria-labelledby": "tc-h" }, h("h3", { id: "tc-h", text: "By customer" }), h("div", { id: "t-customer" })),
    h("section", { class: "card", "aria-labelledby": "wi-h" }, h("h3", { id: "wi-h", text: "Savings what-ifs, from your rows and live prices" }), h("div", { id: "whatif" })),
    h("div", { class: "grid2" },
      h("section", { class: "card", "aria-labelledby": "pii-h" }, h("h3", { id: "pii-h", text: "Personal-data risk scan" }), h("div", { id: "pii" })),
      h("section", { class: "card", "aria-labelledby": "dq-h" }, h("h3", { id: "dq-h", text: "Data quality" }), h("div", { id: "dq" }))),
    h("section", { class: "card exports", "aria-labelledby": "ex-h" }, h("h3", { id: "ex-h", text: "Export" }),
      h("div", { class: "row" },
        h("button", { type: "button", class: "btn", on: { click: () => send({ type: "export", kind: "focus" }) }, text: "Usage CSV (FOCUS columns)" }),
        h("button", { type: "button", class: "btn", on: { click: () => send({ type: "export", kind: "summary" }) }, text: "Summary CSV" }),
        h("button", { type: "button", class: "btn primary", on: { click: () => window.print() }, text: "Save report as PDF" })),
      h("p", { class: "small muted", text: "The PDF uses your browser's print dialog: choose “Save as PDF”. Customer IDs follow the mask setting above." })));
  built = true;
}
function inUsd(v) { const fx = st.result && st.result.prices.fx; return st.settings.currency === "INR" && fx ? v / fx.inr_per_usd : v; }

export function draw() {
  syncShell();
  const r = st.result;
  if (!r || !r.summary) return;
  if (!built) buildDash();
  const s = r.summary, S = st.settings;
  // controls reflect settings (only when not being typed in)
  const fx = r.prices.fx, cur = $("#f-cur");
  cur.value = S.currency === "INR" && fx ? "INR" : "USD";
  cur.querySelector('option[value="INR"]').disabled = !fx;
  if (!fx && S.currency === "INR") st.settings.currency = "USD";
  const prov = $("#f-prov");
  const want = ["", ...r.providers];
  if (prov.options.length !== want.length || [...prov.options].some((o, i) => o.value !== want[i])) {
    prov.replaceChildren(...want.map((p) => h("option", { value: p, text: p ? (p === "?" ? "unknown" : p) : "All providers" })));
  }
  prov.value = S.provider;
  for (const [id, k] of [["#f-from", "from"], ["#f-to", "to"]]) {
    const el = $(id);
    if (r.range) { el.min = r.range[0]; el.max = r.range[1]; }
    if (document.activeElement !== el) el.value = S[k] || "";
  }
  const hz = $("#f-harness");
  if (document.activeElement !== hz) hz.value = S.harness ? String(Number((S.currency === "INR" && fx ? S.harness * fx.inr_per_usd : S.harness).toFixed(2))) : "";
  $("#f-harness-l").textContent = `Other monthly AI costs (${S.currency === "INR" && fx ? "₹" : "$"})`;
  $("#f-mask").checked = S.mask !== false;
  drawKpis(r); drawChart(r); drawAnomalies(r); drawTables(r); drawWhatif(r); drawPii(); drawQuality(r);
  if (st.packState === "open") drawPack();
}

function kpi(label, value, sub, tone) {
  return h("div", { class: `kpi${tone ? ` ${tone}` : ""}` }, h("span", { class: "kpi-l", text: label }), h("b", { class: "kpi-v", text: value }), sub ? h("small", { text: sub }) : null);
}
function drawKpis(r) {
  const s = r.summary, f = s.forecast, un = s.unattributed.customer;
  $("#kpis").replaceChildren(
    kpi("Total AI cost", $m(s.total), `${day(s.first)} – ${day(s.last)} · ${s.span} day${s.span === 1 ? "" : "s"}`),
    kpi("Cost per request", s.perReq === null ? "–" : $m(s.perReq), s.harness ? `${$m(s.perReqAll)} with other costs` : `${num(s.req)} requests`),
    kpi("Cost with no customer tag", pct(un), un > 0.2 ? "Over 20%: add a customer tag (user, end_user or metadata) to your calls" : "Share of cost you cannot tie to a customer", un > 0.2 ? "bad" : un > 0 ? "warn" : "ok"),
    f ? kpi(`Forecast, ${monthName(f.month)}`, $m(f.projected), f.lowConfidence ? `Low confidence: ${f.days} days of data (30+ needed)` : `Likely ${$m(f.low)} – ${$m(f.high)}`, f.lowConfidence ? "warn" : null)
      : kpi("Forecast", "–", "Needs at least 3 days of data"));
}
const monthName = (m) => (m ? new Date(`${m}-01T00:00:00Z`).toLocaleDateString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" }) : "");

function drawChart(r) {
  const s = r.summary, fig = $("#chart"), g = chartGeometry(s.series, { w: 640, h: 220 });
  $("#trend-sub").textContent = s.anomalies.flags.length ? `${s.anomalies.flags.length} spike day${s.anomalies.flags.length > 1 ? "s" : ""} marked` : "";
  if (!g) { fig.replaceChildren(h("p", { class: "muted", text: "No days in this filter." })); return; }
  const svg = sv("svg", { viewBox: `0 0 ${g.w} ${g.h}`, role: "img", tabindex: "0", "aria-label": `Daily AI cost from ${day(s.first)} to ${day(s.last)}, highest ${$m(Math.max(...s.series.map((d) => d.cost)))}. Use the arrow keys to read each day.` });
  for (const t of g.ticks) {
    svg.append(sv("line", { x1: g.left, x2: g.right, y1: t.y, y2: t.y, class: "grid" }));
    const lab = sv("text", { x: g.left - 6, y: t.y + 4, class: "tick", "text-anchor": "end" }); lab.textContent = $m(t.v, 0); svg.append(lab);
  }
  const first = sv("text", { x: g.left, y: g.h - 6, class: "tick" }); first.textContent = day(s.first);
  const last = sv("text", { x: g.right, y: g.h - 6, class: "tick", "text-anchor": "end" }); last.textContent = day(s.last);
  svg.append(first, last, sv("path", { d: g.area, class: "area" }), sv("path", { d: g.line, class: "line" }));
  const flagged = new Set(s.anomalies.flags.map((f) => f.day));
  s.series.forEach((d, i) => { if (flagged.has(d.day)) svg.append(sv("circle", { cx: g.pts[i][0], cy: g.pts[i][1], r: 5, class: "spike" })); });
  const cursor = sv("line", { class: "cursor", y1: 8, y2: g.base, x1: -10, x2: -10 }), dot = sv("circle", { class: "cur-dot", r: 4, cx: -10, cy: -10 });
  svg.append(cursor, dot);
  const sel = (i) => {
    i = Math.max(0, Math.min(s.series.length - 1, i)); st.chartSel = i;
    const [x, y] = g.pts[i];
    for (const [a, v] of [["x1", x], ["x2", x]]) cursor.setAttribute(a, v);
    dot.setAttribute("cx", x); dot.setAttribute("cy", y);
    const d = s.series[i];
    $("#chart-read").textContent = `${day(d.day)}: ${$m(d.cost)}${flagged.has(d.day) ? " · flagged as a spike" : ""}`;
  };
  const at = (ev) => { const b = svg.getBoundingClientRect(); const x = ((ev.clientX - b.left) / b.width) * g.w; let best = 0;
    g.pts.forEach((p, i) => { if (Math.abs(p[0] - x) < Math.abs(g.pts[best][0] - x)) best = i; }); sel(best); };
  svg.addEventListener("pointermove", at); svg.addEventListener("pointerdown", at);
  svg.addEventListener("keydown", (e) => {
    const k = { ArrowRight: 1, ArrowLeft: -1, Home: -1e9, End: 1e9 }[e.key];
    if (k === undefined) return;
    // Home/End jump to the ends; an arrow with no day picked yet starts at the end it points away from
    const n = s.series.length;
    e.preventDefault(); sel(e.key === "Home" ? 0 : e.key === "End" ? n - 1 : st.chartSel < 0 ? (k > 0 ? 0 : n - 1) : st.chartSel + k);
  });
  fig.replaceChildren(svg, h("figcaption", { class: "sr-only", text: `Highest day ${day(s.series.reduce((a, b) => (b.cost > a.cost ? b : a)).day)}. Total ${$m(s.total)}.` }));
  if (st.chartSel >= 0 && st.chartSel < s.series.length) sel(st.chartSel); else $("#chart-read").textContent = "Tap or hover the chart to read a day.";
}

function drawAnomalies(r) {
  const a = r.summary.anomalies, box = $("#anom"), M = st.settings.mask !== false;
  if (!a.flags.length) { box.replaceChildren(h("p", { class: "muted", text: a.note || "No day stands out: every day is within 3.5 robust deviations of the median day." })); return; }
  box.replaceChildren(h("ul", { class: "spikes" }, a.flags.slice(0, 10).map((f) => h("li", {},
    h("b", { text: `${day(f.day)}: ${$m(f.cost)}` }), h("span", { class: "muted", text: ` (median day ${$m(f.median)})` }),
    h("small", { class: "drivers", text: [f.model && `model ${splitKey(f.model.key).model} ${$m(f.model.cost)}`, f.feature && `feature ${f.feature.key}`,
      f.customer && `customer ${M ? f.customer.mask : f.customer.key}`].filter(Boolean).join(" · ") })))),
    h("p", { class: "small muted", text: "Flagged when a day's robust z-score (median and median absolute deviation) is above 3.5, so one spike cannot hide another." }));
}

function table(id, rows, { name, total, cap = "", sortable = true }) {
  const box = $(id);
  if (!rows.length) { box.replaceChildren(h("p", { class: "muted", text: `No ${cap || "rows"} tagged in these files.` })); return; }
  const key = st.sort[id] || "cost";
  const sorted = [...rows].sort((a, b) => (key === "name" ? String(name(a)).localeCompare(String(name(b))) : key === "req" ? b.req - a.req : b.cost - a.cost));
  const open = box.dataset.open === "1", shown = open ? sorted : sorted.slice(0, 8);
  const th = (k, label) => h("th", { scope: "col", "aria-sort": key === k ? (k === "name" ? "ascending" : "descending") : null },
    sortable ? h("button", { type: "button", class: "sort", text: label, on: { click: () => { st.sort[id] = k; drawTables(st.result); } } }) : label);
  const t = h("table", {}, h("thead", {}, h("tr", {}, th("name", "Name"), th("cost", "Cost"), h("th", { scope: "col", text: "Share" }), th("req", "Requests"), h("th", { scope: "col", text: "Per request" }))),
    h("tbody", {}, shown.map((g) => {
      const share = total ? g.cost / total : 0, bar = h("span", { class: "share" }, h("i"), h("em", { text: pct(share, share < 0.1 ? 1 : 0) }));
      bar.firstChild.style.width = `${Math.max(1, share * 100)}%`;
      return h("tr", {}, h("th", { scope: "row" }, h("span", { class: "nm", text: name(g) }), g.unpriced ? h("small", { class: "tag warn", text: "unpriced" }) : null, g.billed ? h("small", { class: "tag", text: "billed" }) : null),
        h("td", { class: "num", text: $m(g.cost) }), h("td", {}, bar), h("td", { class: "num", text: num(g.req) }), h("td", { class: "num", text: g.req ? $m(g.cost / g.req) : "–" }));
    })));
  const kids = [h("div", { class: "tscroll", tabindex: "0", role: "region", "aria-label": `${cap} table` }, t)];
  if (sorted.length > 8) kids.push(h("button", { type: "button", class: "btn ghost small", "aria-expanded": open ? "true" : "false", text: open ? "Show fewer" : `Show all ${sorted.length}`,
    on: { click: () => { box.dataset.open = open ? "0" : "1"; drawTables(st.result); } } }));
  box.replaceChildren(...kids);
}
export function drawTables(r) {
  const s = r.summary, M = st.settings.mask !== false;
  table("#t-model", s.byModel, { total: s.total, cap: "models", name: (g) => { const k = splitKey(g.key); return `${k.model}${k.provider && k.provider !== "?" ? ` · ${k.provider}` : ""}`; } });
  table("#t-feature", s.byFeature.filter((g) => g.key), { total: s.total, cap: "features", name: (g) => g.key });
  table("#t-customer", s.byCustomer, { total: s.total, cap: "customers", name: (g) => (M ? g.mask : g.key) });
  const tc = $("#tc-h");
  tc.textContent = s.byCustomer.length ? `By customer · top 10% of customers = ${pct(s.topCustomerShare)} of cost` : "By customer";
}
