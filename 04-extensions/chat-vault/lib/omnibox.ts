// Search from Chrome's address bar: type "ai", a space, then words. Up to 5 chats from the vault are suggested (title
// with the searched words marked, the AI's name and the date); Enter opens the vault at that chat's matching message, or
// at the search itself. The same short results serve the side panel. Pure functions here; the background runs them
// against its cached index (lib/bg-index.ts).
// Chrome's omnibox descriptions are XML: only <match>, <dim> and <url> are allowed and &, <, > must be escaped
// (developer.chrome.com/docs/extensions/reference/api/omnibox, read 23 Dec 2026), or the whole suggestion is dropped.
import { highlightTerms, markParts } from "./highlight";
import { SITE_NAMES, type SiteId } from "./model";
import { groupHits, parseQuery, snippet, type VaultIndex } from "./search";

export interface QuickHit { chatId: string; i: number; title: string; site: SiteId; at: number; snippet: string; url: string; terms: string[] }

/** Escapes text for an omnibox description. Characters XML 1.0 does not allow at all (most control characters) are dropped. */
export function escapeXml(s: string): string {
  return s.replace(/[^\t\n\r\u0020-\uD7FF\uE000-\uFFFD\u{10000}-\u{10FFFF}]/gu, "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&apos;");
}

/** Text with every searched word wrapped in <match>, everything else escaped. */
export function matchXml(text: string, terms: string[]): string {
  return markParts(text, terms).map((p) => (p.mark ? `<match>${escapeXml(p.text)}</match>` : escapeXml(p.text))).join("");
}

const oneLine = (s: string, n: number) => { const t = s.replace(/\s+/g, " ").trim(); return t.length > n ? `${t.slice(0, n - 1).trimEnd()}…` : t; };
const shortDate = (t: number) => new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

/** The best chats for a query, one row each, at most `limit` (the side panel and the address bar). */
export function quickSearch(index: VaultIndex, text: string, limit = 5): QuickHit[] {
  const p = parseQuery(text);
  if (!p.text.trim() && !p.chips.length) return [];
  const found = index.find(p.text, p.filters, 60);
  return groupHits(found.hits, 1).slice(0, limit).map((g) => {
    const hit = g.hits[0]!;
    const terms = highlightTerms(hit.terms, p.text);
    const m = hit.chat.messages[hit.i];
    return { chatId: hit.chat.id, i: hit.i, title: hit.chat.title || "Untitled chat", site: hit.chat.site, at: hit.chat.updatedAt, url: hit.chat.url,
      snippet: snippet(m?.text ?? hit.answer, terms, 110, hit.chat.title), terms };
  });
}

/** One address-bar row: "<match>Sourdough</match> timing <dim>· ChatGPT · 3 Dec 2026 · …the passage…</dim>". */
export function describe(h: QuickHit): string {
  return `${matchXml(oneLine(h.title, 80), h.terms)} <dim>· ${escapeXml(SITE_NAMES[h.site])} · ${escapeXml(shortDate(h.at))}</dim>${h.snippet ? ` <dim>–</dim> ${matchXml(oneLine(h.snippet, 90), h.terms)}` : ""}`;
}

export interface Suggestion { content: string; description: string }
/** Suggestions for Chrome. `content` is what Chrome puts in the bar when the row is picked and hands back on Enter; it
 *  must be unique and differ from what was typed (Chrome drops a row whose content equals the input), so it is the
 *  chat's title and site, numbered when two read the same. `targets` maps each content back to its chat. */
export function suggestions(hits: QuickHit[], typed: string): { list: Suggestion[]; targets: Map<string, QuickHit> } {
  const targets = new Map<string, QuickHit>();
  const list = hits.map((h) => {
    const base = `${oneLine(h.title, 80)} — ${SITE_NAMES[h.site]}`;
    let content = base;
    for (let n = 2; targets.has(content) || content.trim() === typed.trim(); n++) content = `${base} (${n})`;
    targets.set(content, h);
    return { content, description: describe(h) };
  });
  return { list, targets };
}

/** The default row (always first): what pressing Enter on the typed words does. */
export const defaultDescription = (typed: string) =>
  typed.trim() ? `Search your saved AI chats for <match>${escapeXml(oneLine(typed, 100))}</match>` : "Search your saved AI chats: type a few words";

/** Where Enter goes: a picked chat opens at its matching message (the words are kept so they are marked there);
 *  anything else is searched in the vault. Paths are relative to the extension. */
export function target(text: string, targets: Map<string, QuickHit>, typed: string): string {
  const h = targets.get(text);
  const q = encodeURIComponent((h ? typed : text).trim());
  if (h) return `/vault.html?q=${q}#chat/${encodeURIComponent(h.chatId)}/${Math.max(0, h.i)}`;
  return `/vault.html${q ? `?q=${q}` : ""}#search`;
}
