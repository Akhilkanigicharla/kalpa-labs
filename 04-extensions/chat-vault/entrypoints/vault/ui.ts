// Small shared helpers for the vault screens. Text is always set as text, never parsed as HTML.
import { SITE_NAMES, type SiteId } from "../../lib/model";
import { BRAND } from "../../lib/brand";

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

// ---------- toasts with Undo (UX pattern 19: destructive actions get 10 s to take back)
export function toast(text: string, opts: { undo?: () => void; bad?: boolean; ms?: number } = {}) {
  const host = document.getElementById("toasts") as HTMLElement;
  const t = h("div", { class: `toast${opts.bad ? " bad" : ""}` }, h("span", {}, text));
  if (opts.undo) t.append(h("button", { type: "button", onclick: () => { opts.undo?.(); t.remove(); } }, "Undo"));
  host.append(t);
  setTimeout(() => t.remove(), opts.ms ?? (opts.undo ? 10000 : 4000));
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


export function markTerms(el: HTMLElement, terms: string[]): HTMLElement {
  if (!terms.length) return el;
  const text = el.textContent ?? "";
  const re = new RegExp(`(${terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  el.replaceChildren(...text.split(re).map((part, i) => (i % 2 ? h("mark", {}, part) : part)));
  return el;
}

/** Today's date for file names, YYYY-MM-DD. */
export const today = () => new Date().toISOString().slice(0, 10);
export { BRAND };
