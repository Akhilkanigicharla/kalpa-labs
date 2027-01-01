// Ledger Peaks page: the text-only DOM builder and the page chrome (alert, live region, toast with Undo, downloads).
// Rule: every value from a file reaches the page through textContent or an SVG attribute, never innerHTML.
export const UNDO_MS = 6000;
export const $ = (sel, root = document) => root.querySelector(sel);
const SVGNS = "http://www.w3.org/2000/svg";

export function h(tag, attrs = {}, ...kids) {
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
export function sv(tag, attrs = {}) {
  const el = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  return el;
}
export const read = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v && typeof v === "object" ? v : d; } catch { return d; } };
export const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
/** A time limit for fetch, or none on a browser that lacks it (Safari before 16): a price or a paid pack must still open there. */
export const within = (ms) => (AbortSignal.timeout ? AbortSignal.timeout(ms) : undefined);
export function xIcon() {
  const s = sv("svg", { viewBox: "0 0 24 24", "aria-hidden": "true", focusable: "false" });
  s.append(sv("path", { d: "M6 6l12 12M18 6 6 18", fill: "none", stroke: "currentColor", "stroke-width": "2", "stroke-linecap": "round" }));
  return s;
}

export function download(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = h("a", { href: url, download: name, class: "sr-only" });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
  toast(`Saved ${name}`);
}
export function showAlert(t) { const a = $("#alert"); if (a) { a.textContent = t; a.hidden = false; } }
export function hideAlert() { const a = $("#alert"); if (a) a.hidden = true; }
export function announce(t) { const a = $("#live"); if (a) { a.textContent = ""; setTimeout(() => { a.textContent = t; }, 30); } }
let tToast = null;
export function toast(text, action, fn) {
  const t = $("#toast");
  t.replaceChildren(...[h("span", { text }), action ? h("button", { type: "button", class: "linkish", text: action, on: { click: () => { fn(); hideToast(); } } }) : null].filter(Boolean));
  t.hidden = false; t.classList.add("show");
  clearTimeout(tToast); tToast = setTimeout(hideToast, action ? UNDO_MS : 2500);
}
export function hideToast() { const t = $("#toast"); t.classList.remove("show"); clearTimeout(tToast); tToast = setTimeout(() => { t.hidden = true; }, 200); }
