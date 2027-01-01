// The X-ray engine, run in a module Web Worker so a 50 MB export never freezes the page and never leaves the device.
// Messages in:  prices {table} · file {id, file} · settings {s} · remove {id} · clear · export {kind}
// Messages out: progress {id, pct, phase} · file {id, ...stats} · error {id, error} · result {...} · download {kind, name, text}
import { parseCsv, parseJson } from "./csv.js";
import { toRecords } from "./formats.js";
import { Prices, costRecords } from "./price.js";
import { analyze } from "./analyze.js";
import { switchTable, batch, cache } from "./whatif.js";
import { scanRows } from "./pii.js";
import { csv, FOCUS_COLS, focusRows, summaryRows } from "./report.js";

export const MAX_FILE = 50 * 1024 * 1024;
export const MAX_FILES = 20;
const files = new Map();
let prices = null, settings = {}, maskKey = null, masks = new Map(), lastRecords = [], lastSummary = null;

const post = (m) => self.postMessage(m);

async function mask(id) {
  if (!id) return id;
  if (masks.has(id)) return masks.get(id);
  maskKey ||= await crypto.subtle.generateKey({ name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = new Uint8Array(await crypto.subtle.sign("HMAC", maskKey, new TextEncoder().encode(id)));
  const m = "c_" + [...sig.slice(0, 5)].map((b) => b.toString(16).padStart(2, "0")).join("");
  masks.set(id, m);
  return m;
}

async function addFile(id, file) {
  if (files.size >= MAX_FILES) throw new Error(`Up to ${MAX_FILES} files at a time. Remove one first.`);
  if (!file || typeof file.text !== "function") throw new Error("That is not a file.");
  if (file.size > MAX_FILE) throw new Error("This file is over 50 MB. Export a shorter date range and add each part.");
  if (file.size === 0) throw new Error("This file is empty.");
  post({ type: "progress", id, pct: 5, phase: "Reading" });
  const text = await file.text();
  const isCsv = /\.(csv|tsv|txt)$/i.test(file.name) || (!/^\s*[[{]/.test(text.slice(0, 200)));
  post({ type: "progress", id, pct: 15, phase: "Parsing" });
  let parsed;
  try {
    parsed = isCsv ? parseCsv(text, { onProgress: (p) => post({ type: "progress", id, pct: 15 + Math.round(p * 45), phase: "Parsing" }) }) : parseJson(text);
  } catch (e) {
    throw new Error(`Could not read this file as ${isCsv ? "CSV" : "JSON"}: ${String(e.message).slice(0, 120)}`);
  }
  post({ type: "progress", id, pct: 65, phase: "Recognising columns" });
  const r = toRecords(parsed.rows);
  post({ type: "progress", id, pct: 80, phase: "Scanning for personal data" });
  const pii = scanRows(parsed.rows);
  files.set(id, { name: file.name, records: r.records });
  post({ type: "file", id, name: file.name, format: r.format, label: r.label, rows: parsed.rows.length, dropped: parsed.dropped || 0,
    records: r.records.length, skipped: r.skipped.length, skippedSample: r.skipped.slice(0, 20), merged: r.merged, pii });
}

function filtered() {
  const all = [...files.values()].flatMap((f) => f.records);
  const { from, to, provider } = settings;
  return all.filter((r) => (!from || r.day >= from) && (!to || r.day <= to) && (!provider || r.provider === provider));
}

async function compute() {
  if (!prices) return;
  const all = [...files.values()].flatMap((f) => f.records);
  const quality = costRecords(all, prices);
  const recs = filtered();
  const s = analyze(recs, { harnessMonthly: Number(settings.harness) || 0 });
  const priced = s.byModel.filter((g) => recs.some((r) => `${r.provider || "?"}|${r.model}` === g.key && r.list !== null && r.list !== undefined));
  const top = priced.find((g) => g.key === settings.switchFrom) || priced[0];
  const sw = top ? switchTable(recs, prices, top.key, settings.switchTo ? [String(settings.switchTo).slice(0, 120)] : []) : [];
  for (const c of s.byCustomer) c.mask = await mask(c.key);
  // What drove each flagged day: the top model, feature and customer by cost on that day.
  for (const f of s.anomalies.flags.slice(0, 10)) {
    const rows = recs.filter((r) => r.day === f.day);
    const top = (fn) => { const m = new Map(); for (const r of rows) { const k = fn(r); if (k) m.set(k, (m.get(k) || 0) + r.cost); }
      const best = [...m].sort((a, b) => b[1] - a[1])[0]; return best ? { key: best[0], cost: best[1] } : null; };
    f.model = top((r) => `${r.provider || "?"}|${r.model}`);
    f.feature = top((r) => r.feature);
    f.customer = top((r) => r.customer);
    if (f.customer) f.customer.mask = await mask(f.customer.key);
  }
  const unpriced = [...new Set(all.filter((r) => r.costSrc === "unpriced").map((r) => `${r.provider || "?"}|${r.model}`))].slice(0, 30);
  // Bill vs list: rows that carry both the charged amount and a list price (users report tools never match the bill).
  const both = all.filter((r) => r.costSrc === "billed" && r.list !== null && r.list !== undefined);
  const recon = both.length ? { rows: both.length, billed: both.reduce((a, r) => a + r.cost, 0), list: both.reduce((a, r) => a + r.list, 0) } : null;
  const providers = [...new Set(all.map((r) => r.provider || "?"))].sort();
  const days = all.map((r) => r.day).sort();
  lastRecords = recs; lastSummary = s;
  post({ type: "result", summary: s, quality: { ...quality, unpriced, recon, records: all.length, shown: recs.length }, providers,
    range: days.length ? [days[0], days[days.length - 1]] : null,
    whatif: { topModel: top ? top.key : null, fromChoices: priced.map((g) => g.key), switch: sw, batch: batch(recs, prices, Number(settings.batchShare ?? 0.25)),
      cache: cache(recs, prices, Number(settings.hitRate ?? 0.5)) },
    prices: { asOf: prices.asOf, sources: prices.t.sources, fx: prices.fx, models: Object.keys(prices.m).filter((k) => !k.includes("|")).length } });
}

async function exportFile(kind) {
  const on = settings.mask !== false;
  for (const r of lastRecords) if (r.customer) await mask(r.customer);
  const m = (c) => (on ? masks.get(c) || c : c);
  const stamp = new Date().toLocaleDateString("en-CA");
  if (kind === "focus") post({ type: "download", kind, name: `ledger-peaks-usage-${stamp}.csv`, text: csv(FOCUS_COLS, focusRows(lastRecords, m)) });
  else if (kind === "summary" && lastSummary) {
    const [h, ...rows] = summaryRows(lastSummary, m);
    post({ type: "download", kind, name: `ledger-peaks-summary-${stamp}.csv`, text: csv(h, rows) });
  }
}

self.onmessage = async ({ data: m }) => {
  try {
    if (!m || typeof m !== "object") return;
    if (m.type === "prices") { prices = new Prices(m.table); await compute(); }
    else if (m.type === "settings") { settings = { ...m.s }; await compute(); }
    else if (m.type === "file") {
      try { await addFile(m.id, m.file); } catch (e) { post({ type: "error", id: m.id, error: String(e.message || e) }); return; }
      await compute();
    } else if (m.type === "remove") { files.delete(m.id); await compute(); }
    else if (m.type === "clear") { files.clear(); await compute(); }
    else if (m.type === "export") await exportFile(m.kind);
  } catch (e) {
    post({ type: "error", id: m && m.id, error: `Something went wrong: ${String(e.message || e).slice(0, 160)}` });
  }
};
