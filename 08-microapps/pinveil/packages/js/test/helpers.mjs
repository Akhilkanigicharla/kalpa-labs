// Test helpers: a jsdom page with the built IIFE, and readers that look inside the pad's shadow root.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
export const PKG = path.resolve(here, "..");
// jsdom is the devDependency of the PinVeil app one level up (08-microapps/pinveil/package.json); reuse it.
const req = createRequire(path.resolve(PKG, "../../package.json"));
export const { JSDOM, VirtualConsole } = req("jsdom");
export function tryRequire(name) { try { return req(name); } catch { return null; } }

export const API = "https://api.test/pinveil/api/v1";
export const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));
export async function waitFor(fn, ms = 2000, what = "condition") {
  const end = Date.now() + ms;
  for (;;) { const v = fn(); if (v) return v; if (Date.now() > end) throw new Error("timed out waiting for " + what); await tick(5); }
}

export function browser({ url = "https://shop.test/checkout", file = "dist/pinveil.min.js", reducedMotion = false } = {}) {
  // jsdom has no canvas: drop its "Not implemented" notices, keep every other page error visible
  const virtualConsole = new VirtualConsole();
  virtualConsole.on("jsdomError", (e) => { if (!/Not implemented/.test(e.message)) console.error(e); });
  const dom = new JSDOM('<!doctype html><html><body><div id="pad"></div></body></html>', { url, runScripts: "outside-only", pretendToBeVisual: true, virtualConsole });
  const w = dom.window;
  const spoken = [], vibrations = [];
  w.speechSynthesis = { cancel() {}, speak(u) { spoken.push(u.text); } };
  w.SpeechSynthesisUtterance = function (t) { this.text = t; };
  w.matchMedia = (q) => ({ matches: reducedMotion && /reduce/.test(q), addEventListener() {}, removeEventListener() {} });
  Object.defineProperty(w.navigator, "vibrate", { value: (ms) => { vibrations.push(ms); return true; }, configurable: true });
  w.eval(readFileSync(path.join(PKG, file), "utf8"));
  return { w, d: w.document, spoken, vibrations, close: () => w.close() };
}

export const shadow = (d) => { const h = d.querySelector(".pinveil-host"); return h && h.shadowRoot; };
export const buttons = (root) => [...root.querySelectorAll(".pv-grid button")];
// grid positions: slots 0-8 fill the first three rows, slot 9 is bottom middle
export const slotButton = (root, slot) => buttons(root)[slot < 9 ? slot : 10];
export const text = (root, sel) => { const e = root.querySelector(sel); return e ? e.textContent : null; };

// Every text node (except CSS) and every aria/title/alt attribute, in light and shadow DOM.
export function digitLeaks(node) {
  const bad = [];
  const walk = (n) => {
    for (const c of n.childNodes) {
      if (c.nodeType === 3) { if (/[0-9]/.test(c.textContent) && c.parentNode.nodeName !== "STYLE") bad.push("text: " + c.textContent); continue; }
      if (c.nodeType !== 1) continue;
      for (const a of c.attributes) if (/^(aria-|title$|alt$|placeholder$|label$)/.test(a.name) && /[0-9]/.test(a.value)) bad.push(a.name + "=" + a.value);
      if (c.shadowRoot) walk(c.shadowRoot);
      walk(c);
    }
  };
  walk(node);
  return bad;
}
