// Small shared helpers for the vault screens. Text is always set as text, never parsed as HTML.
import { SITE_NAMES, type SiteId } from "../../lib/model";
import { BRAND } from "../../lib/brand";
import { markParts } from "../../lib/highlight";

export type Kid = Node | string | null | undefined | false;
export function h<K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, unknown> = {}, ...kids: Kid[]): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === undefined || v === null || v === false) continue;
    if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v as EventListener);
    else if (k === "class") el.className = String(v);
    else if (k === "style") el.style.cssText = String(v);   // CSSOM, allowed by the strict CSP (a style attribute is not)
    else el.setAttribute(k, v === true ? "" : String(v));
  }
  for (const c of kids) if (c !== null && c !== undefined && c !== false) el.append(c);
  return el;
}
export const icon = (path: string) => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"); s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true"); s.innerHTML = path; return s; };
export const STAR = '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>';
export const main = document.getElementById("main") as HTMLElement;
export const put = (...kids: Kid[]) => { for (const k of kids) if (k) main.append(k); };
export const qInput = document.getElementById("q") as HTMLInputElement;
export const day = (t: number) => new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
export const siteBadge = (s: SiteId) => h("span", { class: "site", "data-s": s }, SITE_NAMES[s]);
export const plural = (n: number, w: string) => `${n.toLocaleString()} ${w}${n === 1 ? "" : "s"}`;

// ---------- toasts (UX pattern 19: destructive actions get 10 s of Undo). They sit in the bottom corner, away from the
// page's own buttons, are read out politely (aria-live on #toasts), and leave when the person moves to another place.
const MAX_TOASTS = 3;
export function toast(text: string, opts: { undo?: () => void; action?: { label: string; run: () => void }; bad?: boolean; ms?: number } = {}) {
  const host = document.getElementById("toasts") as HTMLElement;
  const t = h("div", { class: `toast${opts.bad ? " bad" : ""}`, "data-born": String(Date.now()) }, h("span", {}, text));
  const act = opts.undo ? { label: "Undo", run: opts.undo } : opts.action;
  if (act) t.append(h("button", { type: "button", class: "toast-act", onclick: () => { act.run(); t.remove(); } }, act.label));
  t.append(h("button", { type: "button", class: "toast-x", "aria-label": "Dismiss", onclick: () => t.remove() }, "×"));
  host.append(t);
  while (host.children.length > MAX_TOASTS) host.firstElementChild?.remove();
  setTimeout(() => t.remove(), opts.ms ?? (act ? 10000 : 4000));
}
/** On a move to another place: drop toasts, except one just made by the action that caused the move (its Undo). */
export function clearToasts(keepMs = 600) {
  for (const t of document.querySelectorAll<HTMLElement>("#toasts .toast")) if (Date.now() - Number(t.dataset.born) > keepMs) t.remove();
}
/** Every action that can fail says what happened and that nothing was lost (UX pattern 20). */
export async function safely<T>(what: string, fn: () => Promise<T>): Promise<T | undefined> {
  try { return await fn(); } catch (e) {
    console.error(e);
    toast(`Couldn't ${what}. Your vault is safe; nothing was lost. Try again.`, { bad: true, ms: 7000 });
    return undefined;
  }
}
export function download(name: string, data: BlobPart, type: string) {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const a = h("a", { href: url, download: name });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}


/** Marks every search word in an element's text (all of them, longest first: lib/highlight.ts). Text stays text. */
export function markTerms(el: HTMLElement, terms: string[]): HTMLElement {
  if (!terms.length) return el;
  el.replaceChildren(...markParts(el.textContent ?? "", terms).map((p) => (p.mark ? h("mark", {}, p.text) : p.text)));
  return el;
}

/** Today's date for file names, YYYY-MM-DD. */
export const today = () => new Date().toISOString().slice(0, 10);
export { BRAND };
