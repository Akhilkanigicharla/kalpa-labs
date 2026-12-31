// Puts the pages into the chosen language: every piece of visible text, placeholders, tooltips and screen-reader
// labels, now and whenever the page changes. User content (session names, page titles, addresses, anything typed)
// is never touched: it sits in elements matched by SKIP or marked translate="no".
import { known, supported, translate } from "./i18n";

const SKIP = '[translate="no"], .grp-title, .meta > strong, .tab-title, .tab-host, #edit-tabs .meta, #hits .meta, .hits .meta, option, textarea, script, style, input, .rename, kbd';
const ATTRS = ["placeholder", "title", "aria-label"];
export let LANG = "en";
/** Text seen with no translation (for tests/e2e/i18n.e2e.mjs, which fails when the list isn't empty). */
export const misses = new Set<string>();

export async function startI18n(): Promise<string> {
  let pick: unknown; try { pick = (await browser.storage.local.get("lang")).lang; } catch { /* storage not ready: follow the browser */ }
  LANG = supported(typeof pick === "string" && pick !== "auto" ? pick : browser.i18n?.getUILanguage?.() ?? navigator.language);
  document.documentElement.lang = LANG;
  // v2.9: on Firefox, say Firefox. A few paragraphs carry their own Firefox wording (data-firefox); other text swaps the
  // browser's name after translation, except where Firefox is already named (lists of browsers stay as written).
  const fx = import.meta.env.BROWSER === "firefox";
  if (fx) for (const el of document.querySelectorAll<HTMLElement>("[data-firefox]")) el.textContent = el.dataset.firefox ?? el.textContent;
  if (LANG === "en" && !fx) return LANG;
  const done = new WeakMap<Node, string>();
  const tr = (s: string) => { const t = LANG === "en" ? s : translate(s, LANG); if (LANG !== "en" && t === s && /[A-Za-z]{3}/.test(s) && !known(s, LANG) && misses.size < 2000) misses.add(s.trim());
    return fx && !t.includes("Firefox") ? t.replace(/\bChrome\b/g, "Firefox") : t; };
  const text = (n: Node) => {
    const v = n.nodeValue; if (!v?.trim() || done.get(n) === v) return;
    if (n.parentElement?.closest(SKIP)) return;
    const out = tr(v); done.set(n, out); if (out !== v) n.nodeValue = out;
  };
  const attrs = (el: Element) => {
    if (el.closest('[translate="no"], .grp-title, .meta > strong, .tab-title, .tab-host, .tab')) return;   // names and addresses in tooltips stay as they are
    for (const a of ATTRS) { const v = el.getAttribute(a); if (!v || el.getAttribute(`data-tr-${a}`) === v) continue; const out = translate(v, LANG); el.setAttribute(`data-tr-${a}`, out); if (out !== v) el.setAttribute(a, out); }
  };
  const walk = (root: Node) => {
    if (root.nodeType === Node.TEXT_NODE) { text(root); return; }
    if (root.nodeType !== Node.ELEMENT_NODE) return;
    attrs(root as Element);
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let n = w.nextNode(); n; n = w.nextNode()) { if (n.nodeType === Node.TEXT_NODE) text(n); else attrs(n as Element); }
  };
  document.title = translate(document.title, LANG);
  walk(document.body);
  new MutationObserver((ms) => { for (const m of ms) { if (m.type === "characterData") text(m.target); else if (m.type === "attributes") attrs(m.target as Element); else for (const n of m.addedNodes) walk(n); } })
    .observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  (globalThis as { __i18nMisses?: () => string[] }).__i18nMisses = () => [...misses];
  return LANG;
}
