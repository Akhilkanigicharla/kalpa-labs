// Ledger Peaks page controller. The X-ray runs in worker.js (a module Web Worker) on this device; this file only draws.
// Rules: every value from a file reaches the page through textContent or an SVG attribute, never innerHTML.
// Network: GET the dated price file and the live price table; POST the buyer's own unlock to /ledger-peaks/api/pack and
// a payment ID to /apps/api/restore. Usage files are never sent anywhere (tests/test_app_ui.py checks every request).
import { money, pct, num, day, splitKey, chartGeometry, evidence, fill, packValues, packMarkdown } from "./view.js";

const MAX_FILES = 20, MAX_MB = 50, UNDO_MS = 6000, SUPPORT = "hustlerlobo29@gmail.com";
const KEYS = { settings: "lp-settings", form: "lp-pack-form", theme: "lp-theme", unlock: "kalpa-unlock:ledgerpeaks" };
const PID = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/;
const $ = (sel, root = document) => root.querySelector(sel);
const SVGNS = "http://www.w3.org/2000/svg";

// ---------- tiny DOM builder (text only) ----------
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "text") el.textContent = String(v);
    else if (k === "class") el.className = v;
    else if (k === "on") for (const [ev, fn] of Object.entries(v)) el.addEventListener(ev, fn);
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  for (const c of kids.flat()) if (c !== null && c !== undefined && c !== false) el.append(c instanceof Node ? c : String(c));
  return el;
}
function sv(tag, attrs = {}) {
  const el = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  return el;
}
const read = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v && typeof v === "object" ? v : d; } catch { return d; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };

// ---------- state ----------
const inIndia = (() => { try { return /^Asia\/(Kolkata|Calcutta)$/.test(Intl.DateTimeFormat().resolvedOptions().timeZone); } catch { return false; } })();
const DEFAULTS = { currency: inIndia ? "INR" : "USD", harness: 0, mask: true, from: "", to: "", provider: "", switchFrom: "", switchTo: "", batchShare: 0.25, hitRate: 0.5 };
const st = {
  files: new Map(), seq: 0, result: null, table: null, live: false, settings: { ...DEFAULTS, ...read(KEYS.settings, {}) },
  hidden: new Set(), undo: null, form: read(KEYS.form, {}), pack: null, packState: "locked", chartSel: -1, sort: {},
};
const opts = () => ({ currency: st.settings.currency, fx: st.result && st.result.prices.fx });
const $m = (usd, d) => money(usd, { ...opts(), digits: d });

// ---------- worker ----------
let worker = null;
try {
  worker = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
  worker.onmessage = ({ data }) => onWorker(data);
  worker.onerror = () => showAlert("The X-ray engine could not start in this browser. Please use a current Chrome, Edge, Firefox or Safari.");
} catch {
  showAlert("The X-ray engine could not start in this browser. Please use a current Chrome, Edge, Firefox or Safari.");
}
const send = (m) => worker && worker.postMessage(m);

function onWorker(m) {
  if (!m || typeof m !== "object") return;
  const f = m.id !== undefined ? st.files.get(m.id) : null;
  if (m.type === "progress" && f) { f.pct = m.pct; f.phase = m.phase; drawFile(m.id); }
  else if (m.type === "file" && f) { Object.assign(f, { status: "done", pct: 100, info: m }); drawFile(m.id); announce(`${f.name}: ${m.label}, ${num(m.records)} usage rows read.`); }
  else if (m.type === "error") {
    if (f) { f.status = "error"; f.error = m.error; drawFile(m.id); }
    else showAlert(m.error);
  } else if (m.type === "result") { st.result = m; draw(); }
  else if (m.type === "download") download(m.name, m.text, "text/csv;charset=utf-8");
}

// ---------- prices: dated copy first, live table second ----------
const validTable = (t) => t && t.v === 1 && t.m && typeof t.m === "object" && typeof t.as_of === "string" && !Number.isNaN(Date.parse(t.as_of));
function usePrices(t, live) {
  st.table = t; st.live = live;
  send({ type: "prices", table: t });
  const when = new Date(t.as_of).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
  const n = Object.keys(t.m).filter((k) => !k.includes("|")).length;
  const asof = $("#asof");
  asof.replaceChildren(h("span", { class: `dot ${live ? "ok" : "dated"}`, "aria-hidden": "true" }),
    `${live ? "Live" : "Dated"} prices for ${num(n)} models, as of ${when} UTC · LiteLLM (MIT) + OpenRouter`);
  $("#asof-hero").textContent = `Prices as of ${day(t.as_of)}`;
  fillModelList();
}
async function loadPrices() {
  try {
    const r = await fetch("/ledger-peaks/data/prices.json", { headers: { accept: "application/json" } });
    const t = r.ok ? await r.json() : null;
    if (validTable(t)) usePrices(t, false);
  } catch { /* the live table below may still answer */ }
  try {
    const r = await fetch("/ledger-peaks/api/prices", { headers: { accept: "application/json" } });
    const t = r.ok ? await r.json() : null;
    if (validTable(t) && (!st.table || Date.parse(t.as_of) >= Date.parse(st.table.as_of))) usePrices(t, true);
  } catch { /* keep the dated copy */ }
  if (!st.table) {
    $("#asof").textContent = "Model prices could not load. Check your connection and reload; your files stay on this device.";
    $("#asof").classList.add("bad");
  }
}

// ---------- files ----------
const ACCEPT = /\.(csv|tsv|txt|json|jsonl|ndjson)$/i;
function addFiles(list) {
  hideAlert();
  const live = [...st.files.keys()].filter((id) => !st.hidden.has(id)).length;
  const arr = [...list];
  if (live + arr.length > MAX_FILES) { showAlert(`Up to ${MAX_FILES} files at a time. Remove some first, or combine exports.`); arr.length = Math.max(0, MAX_FILES - live); }
  for (const file of arr) {
    const id = ++st.seq;
    const f = { name: file.name.slice(0, 120), size: file.size, status: "reading", pct: 2, phase: "Queued", file };
    st.files.set(id, f);
    if (!ACCEPT.test(file.name)) { f.status = "error"; f.error = "Use a CSV, JSON or JSON Lines export."; }
    else if (file.size > MAX_MB * 1024 * 1024) { f.status = "error"; f.error = `Over ${MAX_MB} MB. Export a shorter date range and add each part.`; }
    else if (file.size === 0) { f.status = "error"; f.error = "This file is empty."; }
    else send({ type: "file", id, file });
    drawFile(id);
  }
  syncShell();
}
function drawFile(id) {
  const f = st.files.get(id), list = $("#file-list");
  let li = list.querySelector(`[data-id="${id}"]`);
  if (!f || st.hidden.has(id)) { if (li) li.remove(); syncShell(); return; }
  const info = f.info;
  const meta = f.status === "error" ? h("span", { class: "err", text: f.error })
    : f.status === "done" ? h("span", { class: "small muted", text: `${info.label} · ${num(info.rows)} row${info.rows === 1 ? "" : "s"} → ${num(info.records)} usage row${info.records === 1 ? "" : "s"}${info.skipped ? ` · ${num(info.skipped)} skipped` : ""}` })
    : h("span", { class: "small muted", text: `${f.phase}…` });
  const bar = h("span", { class: "bar", role: "progressbar", "aria-label": `Reading ${f.name}`, "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": String(f.pct) }, h("i"));
  bar.firstChild.style.transform = `translateX(${Math.min(100, f.pct) - 100}%)`;
  const node = h("li", { class: `file ${f.status}`, "data-id": String(id) },
    h("span", { class: "ficon", "aria-hidden": "true", text: f.status === "error" ? "!" : f.status === "done" ? "✓" : "" }),
    h("span", { class: "fbody" }, h("b", { class: "fname", text: f.name }), meta, f.status === "reading" ? bar : null),
    h("button", { type: "button", class: "icon-btn", "aria-label": `Remove ${f.name}`, on: { click: () => removeFile(id) } }, xIcon()));
  if (li) li.replaceWith(node); else list.append(node);
  syncShell();
}
function xIcon() {
  const s = sv("svg", { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" });
  s.append(sv("path", { d: "M6 6l12 12M18 6 6 18", fill: "none", stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round" }));
  return s;
}
// Remove and Clear wait 6 s with Undo before the worker forgets the file (destructive-action protection).
function removeFile(id) { stage([id], `Removed ${st.files.get(id)?.name || "file"}.`); }
function clearAll() { stage([...st.files.keys()].filter((id) => !st.hidden.has(id)), "Cleared all files."); }
function stage(ids, msg) {
  if (!ids.length) return;
  commitUndo();
  ids.forEach((id) => st.hidden.add(id));
  ids.forEach(drawFile);
  const t = setTimeout(commitUndo, UNDO_MS);
  st.undo = { ids, t };
  toast(msg, "Undo", () => { clearTimeout(t); ids.forEach((id) => { st.hidden.delete(id); drawFile(id); }); st.undo = null; });
}
function commitUndo() {
  if (!st.undo) return;
  clearTimeout(st.undo.t);
  for (const id of st.undo.ids) { st.files.delete(id); st.hidden.delete(id); send({ type: "remove", id }); }
  st.undo = null;
  hideToast();
}
function syncShell() {
  const any = [...st.files.keys()].some((id) => !st.hidden.has(id));
  const done = [...st.files.entries()].some(([id, f]) => !st.hidden.has(id) && f.status === "done");
  const busy = [...st.files.entries()].some(([id, f]) => !st.hidden.has(id) && f.status === "reading");
  $("#skeleton").hidden = !(busy && !done);
  $("#dash").hidden = !done || !st.result;
  $("#xray-empty").hidden = any;
  $("#clear").hidden = !any;
}

// ---------- drop zone ----------
function wireDrop() {
  const drop = $("#drop"), input = $("#files");
  input.addEventListener("change", () => { if (input.files.length) addFiles(input.files); input.value = ""; });
  ["dragenter", "dragover"].forEach((e) => drop.addEventListener(e, (ev) => { ev.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((e) => drop.addEventListener(e, (ev) => { ev.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (ev) => { if (ev.dataTransfer && ev.dataTransfer.files.length) addFiles(ev.dataTransfer.files); });
  // a file dropped anywhere else would make the browser open it and leave the page: catch it
  window.addEventListener("dragover", (e) => e.preventDefault());
  window.addEventListener("drop", (e) => { e.preventDefault(); if (drop.contains(e.target)) return; if (e.dataTransfer && e.dataTransfer.files.length) addFiles(e.dataTransfer.files); });
  $("#clear").addEventListener("click", clearAll);
  for (const b of document.querySelectorAll("[data-sample]")) b.addEventListener("click", loadSample);
}
async function loadSample(e) {
  const b = e.currentTarget;
  b.setAttribute("aria-busy", "true"); b.disabled = true;
  try {
    const r = await fetch("/ledger-peaks/data/sample.csv");
    if (!r.ok) throw new Error();
    const blob = await r.blob();
    addFiles([new File([blob], "sample-saas-usage.csv", { type: "text/csv" })]);
    $("#xray").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  } catch { showAlert("The sample file could not load. Check your connection and try again."); }
  finally { b.removeAttribute("aria-busy"); b.disabled = false; }
}

// ---------- settings (autosaved) ----------
let tSet = null;
function setSetting(patch, { now = false } = {}) {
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

function draw() {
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
    e.preventDefault(); sel(st.chartSel < 0 ? (k > 0 ? 0 : s.series.length - 1) : st.chartSel + k);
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
function drawTables(r) {
  const s = r.summary, M = st.settings.mask !== false;
  table("#t-model", s.byModel, { total: s.total, cap: "models", name: (g) => { const k = splitKey(g.key); return `${k.model}${k.provider && k.provider !== "?" ? ` · ${k.provider}` : ""}`; } });
  table("#t-feature", s.byFeature.filter((g) => g.key), { total: s.total, cap: "features", name: (g) => g.key });
  table("#t-customer", s.byCustomer, { total: s.total, cap: "customers", name: (g) => (M ? g.mask : g.key) });
  const tc = $("#tc-h");
  tc.textContent = s.byCustomer.length ? `By customer · top 10% of customers = ${pct(s.topCustomerShare)} of cost` : "By customer";
}

function fillModelList() {
  let dl = $("#lp-models");
  if (!dl) { dl = h("datalist", { id: "lp-models" }); document.body.append(dl); }
  if (!st.table) return;
  const keys = Object.keys(st.table.m).filter((k) => !k.includes("|")).sort();
  dl.replaceChildren(...keys.map((k) => h("option", { value: k })));
}
function drawWhatif(r) {
  const w = r.whatif, S = st.settings, box = $("#whatif");
  if (!w.topModel) { box.replaceChildren(h("p", { class: "muted", text: "What-ifs need at least one model with a list price. Your models are all unpriced or billed only." })); return; }
  let sec = box.querySelector(".wi-switch");
  if (!sec) {
    const from = h("select", { id: "wi-from", on: { change: (e) => setSetting({ switchFrom: e.target.value }, { now: true }) } });
    const to = h("input", { id: "wi-to", list: "lp-models", maxlength: "120", autocomplete: "off", spellcheck: "false", placeholder: "e.g. gpt-5-mini",
      on: { change: (e) => { const v = e.target.value.trim(); const ok = !v || (st.table && st.table.m[v]);
        $("#wi-to-err").textContent = ok ? "" : "That model is not in the price list. Pick one from the suggestions.";
        e.target.setAttribute("aria-invalid", ok ? "false" : "true"); if (ok) setSetting({ switchTo: v }, { now: true }); } } });
    const bs = h("input", { type: "range", id: "wi-batch", min: "0", max: "100", step: "5", on: { input: (e) => setSetting({ batchShare: Number(e.target.value) / 100 }) } });
    const hr = h("input", { type: "range", id: "wi-hit", min: "0", max: "95", step: "5", on: { input: (e) => setSetting({ hitRate: Number(e.target.value) / 100 }) } });
    box.replaceChildren(
      h("div", { class: "wi wi-switch" }, h("h4", { text: "Same tokens on another model" }),
        h("div", { class: "row wrap" }, h("label", { class: "field" }, h("span", { text: "Your model" }), from),
          h("label", { class: "field" }, h("span", { text: "Also compare" }), to, h("small", { class: "err", id: "wi-to-err", "aria-live": "polite" }))),
        h("div", { id: "wi-sw" }),
        h("p", { class: "small muted", text: "List prices only; quality is not checked here. Research on model routing (FrugalGPT, RouteLLM; preprints) finds cheaper models keep quality on some requests, not all: test on your own prompts before you switch." })),
      h("div", { class: "wi" }, h("h4", { text: "Batch the work that can wait 24 hours" }),
        h("label", { class: "field" }, h("span", { id: "wi-batch-l" }), bs), h("p", { id: "wi-b" })),
      h("div", { class: "wi" }, h("h4", { text: "Prompt caching on long prompts" }),
        h("label", { class: "field" }, h("span", { id: "wi-hit-l" }), hr), h("p", { id: "wi-c" }),
        h("p", { class: "small muted", text: "Only rows whose average prompt reaches the provider's minimum cacheable length (1,024 tokens; 4,096 for Google), on models with a published cache price. Shown before cache-write charges. Source: “Don't Break the Cache” (arXiv 2601.06007, preprint)." })));
  }
  const from = $("#wi-from"), want = w.fromChoices || [];
  if (from.options.length !== want.length || [...from.options].some((o, i) => o.value !== want[i])) from.replaceChildren(...want.map((k) => h("option", { value: k, text: splitKey(k).model })));
  from.value = w.topModel;
  const to = $("#wi-to"); if (document.activeElement !== to) to.value = S.switchTo || "";
  const rows = w.switch.slice(0, 8);
  $("#wi-sw").replaceChildren(rows.length ? h("ul", { class: "sw" }, rows.map((x) => {
    const save = x.diff, p = x.now ? save / x.now : 0;
    return h("li", { class: save > 0 ? "cheaper" : "dearer" }, h("span", { class: "nm", text: x.to }), h("b", { text: $m(x.then) }),
      h("small", { text: save > 0 ? `${$m(save)} less (−${pct(p)}) on ${num(x.rows)} rows` : `${$m(-save)} more` }));
  })) : h("p", { class: "muted", text: "None of the comparison models is in today's price list." }));
  $("#wi-batch").value = String(Math.round(S.batchShare * 100));
  $("#wi-batch-l").textContent = `Share of traffic that can wait: ${Math.round(S.batchShare * 100)}%`;
  const b = w.batch;
  $("#wi-b").textContent = b.rows ? `Batch prices on ${pct(b.share)} of ${$m(b.eligibleCost)} eligible spend: ${$m(b.saving)} less. (All eligible traffic: ${$m(b.fullSaving)} less.)`
    : "None of your models has a published batch price in today's list, or all your traffic is already batched.";
  $("#wi-hit").value = String(Math.round(S.hitRate * 100));
  $("#wi-hit-l").textContent = `Cache hit rate you expect: ${Math.round(S.hitRate * 100)}%`;
  const c = w.cache;
  $("#wi-c").textContent = c.models.length ? `At a ${pct(c.hitRate)} hit rate: ${$m(c.saving)} less, mostly on ${c.models.slice(0, 2).map((m) => splitKey(m.key).model).join(" and ")}.`
    : "No rows reach the minimum cacheable prompt length on a model with a cache price, so caching would not lower this bill.";
}

function drawPii() {
  const box = $("#pii"), all = {}; let cells = 0, files = 0;
  for (const [id, f] of st.files) {
    if (st.hidden.has(id) || f.status !== "done" || !f.info.pii) continue;
    files++; cells += f.info.pii.cells;
    for (const [k, v] of Object.entries(f.info.pii.hits)) {
      const a = (all[k] ||= { count: 0, cols: new Set() });
      a.count += v.count; Object.keys(v.columns || {}).forEach((c) => a.cols.add(`${f.name}: ${c}`));
    }
  }
  const ents = Object.entries(all).sort((a, b) => b[1].count - a[1].count);
  st.pii = { total: ents.reduce((s, [, v]) => s + v.count, 0), types: ents.map(([k]) => label(k)).join(", ") };
  if (!ents.length) { box.replaceChildren(h("p", { class: "ok-line", text: `No personal-data patterns in ${num(cells)} cells across ${files} file${files === 1 ? "" : "s"}.` }),
    h("p", { class: "small muted", text: "Checked: e-mail, phone, card (Luhn), Aadhaar (Verhoeff), PAN, GSTIN, UPI, IFSC, IBAN, US SSN." })); return; }
  box.replaceChildren(h("p", { class: "bad-line", text: `${num(st.pii.total)} possible personal-data values found. Prompts or logs with these need a retention and masking rule.` }),
    h("ul", { class: "pii" }, ents.map(([k, v]) => h("li", {}, h("b", { text: `${label(k)}: ${num(v.count)}` }), h("small", { class: "muted", text: [...v.cols].slice(0, 3).join(" · ") })))),
    h("p", { class: "small muted", text: "Only counts and column names are kept. The values never leave this page's memory and are never shown." }));
}
const label = (k) => ({ EMAIL: "E-mail", IN_MOBILE: "Indian mobile", PHONE_INTL: "Phone", CARD: "Card number", AADHAAR: "Aadhaar", PAN: "PAN", GSTIN: "GSTIN",
  UPI_ID: "UPI ID", IFSC: "IFSC", IBAN: "IBAN", US_SSN: "US SSN" }[k] || k);

function drawQuality(r) {
  const q = r.quality, box = $("#dq");
  const items = [h("li", { text: `${num(q.records)} usage rows: ${num(q.billed)} from your bill's own amounts, ${num(q.list)} at list prices, ${num(q.unpriced.length ? q.records - q.billed - q.list : 0)} unpriced.` })];
  if (q.recon && q.recon.list > 0) {
    const d = (q.recon.billed - q.recon.list) / q.recon.list;
    items.push(h("li", { text: `Your bill vs list prices on ${num(q.recon.rows)} rows: billed ${$m(q.recon.billed)}, list ${$m(q.recon.list)} (${d >= 0 ? "+" : "−"}${pct(Math.abs(d), 1)}). Gaps come from discounts or credits, long-prompt price tiers, reasoning tokens or price changes; the bill is what the X-ray uses.` }));
  }
  if (q.otherCur) items.push(h("li", { text: `${num(q.otherCur)} billed rows were not in US dollars, so list prices were used for them.` }));
  for (const [id, f] of st.files) {
    if (st.hidden.has(id) || f.status !== "done") continue;
    const i = f.info;
    const li = h("li", {}, h("b", { text: f.name }), ` · ${i.label}: ${num(i.rows)} row${i.rows === 1 ? "" : "s"} read`, i.merged ? `, ${num(i.merged)} merged` : "", i.dropped ? `, ${num(i.dropped)} over the row cap` : "");
    if (i.skipped) li.append(h("details", {}, h("summary", { text: `${num(i.skipped)} row${i.skipped === 1 ? "" : "s"} skipped, with reasons` }),
      h("ul", {}, i.skippedSample.map(([row, why]) => h("li", { class: "small", text: `Row ${row}: ${why}` })))));
    items.push(li);
  }
  if (q.unpriced.length) items.push(h("li", {}, h("b", { text: "Unpriced models (not guessed): " }), q.unpriced.map((k) => splitKey(k).model).join(", ")));
  box.replaceChildren(h("ul", { class: "dq" }, items));
}

// ---------- audit pack ----------
function getUnlock() { const u = read(KEYS.unlock, null); return u && typeof u.pid === "string" && u.item === "ledgerpeaks" ? u : null; }
async function checkPack() {
  const u = getUnlock();
  if (!u) { st.packState = "locked"; drawPackShell(); return; }
  st.packState = "checking"; drawPackShell();
  try {
    const r = await fetch("/ledger-peaks/api/pack", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ unlock: u }) });
    const j = await r.json().catch(() => ({}));
    if (r.ok && j.ok && j.pack) { st.pack = j.pack; st.packState = "open"; }
    else { st.packState = j.refunded ? "refunded" : r.status === 503 ? "paused" : r.status === 429 ? "busy" : "failed"; st.packError = typeof j.error === "string" ? j.error.slice(0, 240) : ""; }
  } catch { st.packState = "offline"; }
  drawPackShell();
}
function drawPackShell() {
  const buy = $("#pack-buy"), open = $("#pack-open");
  buy.hidden = st.packState === "open";
  open.hidden = st.packState === "locked";
  if (st.packState === "locked") return;
  if (st.packState === "checking") { open.replaceChildren(h("div", { class: "skeleton", "aria-hidden": "true" }, h("div"), h("div", { class: "wide" })), h("p", { class: "muted", role: "status", text: "Checking your payment…" })); return; }
  if (st.packState === "open") { drawPack(); return; }
  const msg = { refunded: "This payment was refunded, so the pack is closed.", paused: "The audit pack is paused for a moment. Your payment is safe.",
    busy: "Too many checks in a minute. Please wait and try again.", offline: "You seem to be offline. Your payment is safe: try again when you are back online.",
    failed: "We could not confirm this payment." }[st.packState];
  open.replaceChildren(h("div", { class: "alert", role: "alert" }, h("p", { text: msg }), st.packError ? h("p", { class: "small", text: st.packError }) : null,
    h("div", { class: "row" }, h("button", { type: "button", class: "btn", text: "Try again", on: { click: checkPack } }),
      h("a", { class: "btn ghost", href: `mailto:${SUPPORT}?subject=${encodeURIComponent("Ledger Peaks audit pack")}`, text: "Write to support" }))));
  buy.hidden = st.packState !== "refunded";
}
function packCtx() {
  const r = st.result;
  if (!r || !r.summary) return null;
  drawPii();
  return { summary: r.summary, providers: r.providers, period: `${day(r.summary.first)} to ${day(r.summary.last)}`, records: r.quality.records,
    files: [...st.files.entries()].filter(([id, f]) => !st.hidden.has(id) && f.status === "done").length, piiTotal: st.pii ? st.pii.total : 0, piiTypes: st.pii ? st.pii.types : "" };
}
function drawPack() {
  const p = st.pack, open = $("#pack-open"), x = packCtx(), vals = packValues(x, st.form, opts());
  const input = (k, label, extra = {}) => h("label", { class: "field" }, h("span", { text: label }),
    h("input", { ...extra, value: st.form[k] || "", maxlength: "80", on: { input: (e) => { st.form[k] = e.target.value; write(KEYS.form, st.form); clearTimeout(drawPack._t); drawPack._t = setTimeout(redrawPackBody, 250); } } }));
  if (!open.querySelector(".pack-form")) {
    const u = getUnlock();
    open.replaceChildren(...[
      h("div", { class: "pack-ok", role: "status" }, h("b", { text: "Your audit pack is open." }), h("span", { class: "small muted", text: ` Payment ${u ? u.pid : ""} · pack version ${p.version}` })),
      h("div", { class: "pack-form row wrap" }, input("company", "Company name", { autocomplete: "organization" }), input("owner", "Owner (name or role)", { autocomplete: "off" }),
        input("budget", `Monthly AI budget (${st.settings.currency === "INR" && opts().fx ? "₹" : "$"})`, { type: "number", min: "0", inputmode: "decimal" })),
      h("div", { class: "row" },
        h("button", { type: "button", class: "btn primary", text: "Download pack (Markdown)", on: { click: () => download(`ledger-peaks-audit-pack-${new Date().toISOString().slice(0, 10)}.md`, packMarkdown(p, packValues(packCtx(), st.form, opts()), packCtx()), "text/markdown;charset=utf-8") } }),
        h("button", { type: "button", class: "btn", text: "Save pack as PDF", on: { click: () => window.print() } }),
        h("a", { class: "btn ghost", href: `mailto:${SUPPORT}?subject=${encodeURIComponent(`Ledger Peaks review call (${u ? u.pid : "audit pack"})`)}`, text: "Book the review call by e-mail" })),
      x ? null : h("p", { class: "alert", id: "pack-need", text: "Add your usage files in the X-ray above: the pack fills in with your numbers." }),
      h("article", { class: "pack-doc", id: "pack-doc" })].filter(Boolean));
  }
  const need = $("#pack-need"); if (need) need.hidden = !!x;
  redrawPackBody(vals, x);
}
function redrawPackBody(vals, x) {
  const p = st.pack; x = x || packCtx(); vals = vals || packValues(x, st.form, opts());
  const doc = $("#pack-doc"); if (!doc || !p) return;
  doc.replaceChildren(...[
    h("p", { class: "notice", text: p.notice }),
    h("h3", { text: "1. Controls and evidence" }),
    h("div", { class: "tscroll", tabindex: "0", role: "region", "aria-label": "Controls table" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Framework", "Ref", "Control", "Evidence from your X-ray"].map((t) => h("th", { scope: "col", text: t })))),
      h("tbody", {}, p.controls.map((c) => h("tr", { class: c.evidence === "you" ? "you" : "" }, h("td", { text: c.framework }), h("td", { text: c.ref }), h("td", { text: c.title }), h("td", { text: evidence(c.evidence, x) })))))),
    h("h3", { text: "2. Guardrails policy set" }),
    p.policies.map((pol) => h("section", { class: "policy" }, h("h4", { text: fill(pol.title, vals) }), (pol.paras || []).map((t) => h("p", { text: fill(t, vals) })),
      pol.list && pol.list.length ? h("ul", {}, pol.list.map((t) => h("li", { text: fill(t, vals) }))) : null)),
    h("h3", { text: "3. EU AI Act dates" }),
    h("div", { class: "tscroll", tabindex: "0", role: "region", "aria-label": "EU AI Act dates" }, h("table", {}, h("thead", {}, h("tr", {}, h("th", { scope: "col", text: "Date" }), h("th", { scope: "col", text: "What applies" }))),
      h("tbody", {}, p.ai_act.map((a) => h("tr", {}, h("td", { class: "nowrap", text: a.date }), h("td", { text: a.what })))))),
    h("h3", { text: "4. 30-day monitoring setup (free, self-hosted)" }),
    h("ol", {}, p.monitoring.map((t) => h("li", { text: fill(t, vals) }))),
    h("h4", { text: "Sources" }), h("ul", { class: "small" }, p.sources.map((t) => h("li", { text: t }))),
    h("p", { class: "notice", text: p.notice })].flat());
}
function wireRestore() {
  const form = $("#restore"), pid = $("#pid"), err = $("#pid-err");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const v = pid.value.trim();
    if (!PID.test(v)) { err.textContent = "A payment ID starts with pay_ (Razorpay e-mail), pp_ (PayPal) or dd_ (Dodo)."; pid.setAttribute("aria-invalid", "true"); pid.focus(); return; }
    pid.setAttribute("aria-invalid", "false"); err.textContent = "Checking…";
    const btn = form.querySelector("button"); btn.disabled = true; btn.setAttribute("aria-busy", "true");
    try {
      const r = await fetch("/apps/api/restore", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ payment_id: v, unlocks: "ledgerpeaks" }) });
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.unlock) { write(KEYS.unlock, j.unlock); err.textContent = ""; await checkPack(); }
      else err.textContent = (typeof j.error === "string" && j.error.slice(0, 240)) || (typeof j.message === "string" && j.message.slice(0, 240)) || "We could not restore that payment. Please try again.";
    } catch { err.textContent = "You seem to be offline. Try again when you are back online."; }
    finally { btn.disabled = false; btn.removeAttribute("aria-busy"); }
  });
  pid.addEventListener("input", () => { if (pid.getAttribute("aria-invalid") === "true" && PID.test(pid.value.trim())) { pid.setAttribute("aria-invalid", "false"); err.textContent = ""; } });
  window.addEventListener("storage", (e) => { if (e.key === KEYS.unlock) checkPack(); });
}

// ---------- page chrome ----------
function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = h("a", { href: url, download: name, class: "sr-only" });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
  toast(`Saved ${name}`);
}
function showAlert(t) { const a = $("#alert"); if (a) { a.textContent = t; a.hidden = false; } }
function hideAlert() { const a = $("#alert"); if (a) a.hidden = true; }
function announce(t) { const a = $("#live"); if (a) { a.textContent = ""; setTimeout(() => { a.textContent = t; }, 30); } }
let tToast = null;
function toast(text, action, fn) {
  const t = $("#toast");
  t.replaceChildren(...[h("span", { text }), action ? h("button", { type: "button", class: "linkish", text: action, on: { click: () => { fn(); hideToast(); } } }) : null].filter(Boolean));
  t.hidden = false; t.classList.add("show");
  clearTimeout(tToast); tToast = setTimeout(hideToast, action ? UNDO_MS : 2500);
}
function hideToast() { const t = $("#toast"); t.classList.remove("show"); clearTimeout(tToast); tToast = setTimeout(() => { t.hidden = true; }, 200); }
function wireTheme() {
  const b = $("#theme"), root = document.documentElement;
  const set = (dark) => { root.dataset.theme = dark ? "dark" : "light"; b.setAttribute("aria-pressed", dark ? "true" : "false"); b.setAttribute("aria-label", dark ? "Light theme" : "Dark theme"); };
  set(localStorage.getItem(KEYS.theme) === "dark");
  b.addEventListener("click", () => { const dark = root.dataset.theme !== "dark"; set(dark); try { localStorage.setItem(KEYS.theme, dark ? "dark" : "light"); } catch { /* private mode */ } });
}
function wireNet() {
  const bar = $("#offline");
  const upd = () => { bar.hidden = navigator.onLine; };
  window.addEventListener("online", () => { upd(); if (!st.live) loadPrices(); if (["offline", "busy"].includes(st.packState)) checkPack(); });
  window.addEventListener("offline", upd); upd();
  // closing the tab drops the files from memory: ask first while an X-ray is on screen
  window.addEventListener("beforeunload", (e) => { if ([...st.files.values()].some((f) => f.status === "done")) { e.preventDefault(); e.returnValue = ""; } });
}

wireTheme(); wireDrop(); wireRestore(); wireNet(); syncShell();
loadPrices();
checkPack();
if (location.hash === "#pack") $("#pack").scrollIntoView();
