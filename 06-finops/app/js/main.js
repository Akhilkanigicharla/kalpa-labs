// Ledger Peaks page controller. The X-ray runs in worker.js (a module Web Worker) on this device; these modules only draw:
// dom.js (builder, toast, downloads), state.js (state, worker), dash.js (filters, KPIs, chart, tables), panels.js (what-ifs,
// PII, data quality), pack.js (audit pack, restore). Rule: every value from a file reaches the page through textContent or
// an SVG attribute, never innerHTML.
// Network: GET the dated price file and the live price table; POST the buyer's own unlock to /ledger-peaks/api/pack and
// a payment ID to /apps/api/restore. Usage files are never sent anywhere (tests/test_app_ui.py checks every request).
import { $, h, xIcon, download, showAlert, hideAlert, announce, toast, hideToast, UNDO_MS } from "./dom.js";
import { st, KEYS, startWorker, send } from "./state.js";
import { num, day } from "./view.js";
import { draw, syncShell } from "./dash.js";
import { fillModelList } from "./panels.js";
import { checkPack, wireRestore } from "./pack.js";

const MAX_FILES = 20, MAX_MB = 50;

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
startWorker(onWorker);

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
    const r = await fetch("/ledger-peaks/data/prices.json", { signal: AbortSignal.timeout(12000), headers: { accept: "application/json" } });
    const t = r.ok ? await r.json() : null;
    if (validTable(t)) usePrices(t, false);
  } catch { /* the live table below may still answer */ }
  try {
    const r = await fetch("/ledger-peaks/api/prices", { signal: AbortSignal.timeout(12000), headers: { accept: "application/json" } });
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

// ---------- page chrome ----------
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
