// Keyboard rules for result lists (the vault's search results and the side panel's): which row is picked after a key,
// what Enter does, and the Alt+1..7 site filters. Pure functions, so the rules are tested without a page
// (tests/keys.test.ts); the screens only draw what these return.
import { dropChip, parseQuery } from "./search";
import { SITE_IDS, SITE_NAMES, type SiteId } from "./model";

/** The row picked after a key: Down from nothing picks the first, Up from nothing the last; both wrap around. Home and
 *  End jump. -1 means nothing picked (and stays so for an empty list). Any other key leaves the pick alone. */
export function nextIndex(key: string, cur: number, n: number): number {
  if (n <= 0) return -1;
  switch (key) {
    case "ArrowDown": return cur < 0 || cur >= n - 1 ? 0 : cur + 1;
    case "ArrowUp": return cur <= 0 ? n - 1 : cur - 1;
    case "Home": return 0;
    case "End": return n - 1;
    default: return Math.min(cur, n - 1);
  }
}

/** After the list is redrawn, keep the same chat picked when it is still there, otherwise nothing. */
export function keepPick(prevId: string | null, ids: string[]): number {
  return prevId === null ? -1 : ids.indexOf(prevId);
}

export type EnterAction = "open-saved" | "open-original" | "none";
/** Enter opens the picked chat at its matching message; Ctrl or Cmd + Enter opens the chat on its own AI site (when the
 *  chat has a link). With nothing picked, Enter only commits the search. */
export function enterAction(e: { ctrlKey?: boolean; metaKey?: boolean; shiftKey?: boolean; altKey?: boolean }, picked: number, hasLink: boolean): EnterAction {
  if (picked < 0 || e.altKey || e.shiftKey) return "none";
  if (e.ctrlKey || e.metaKey) return hasLink ? "open-original" : "none";
  return "open-saved";
}

/** Escape: first clears the words, a second Escape leaves the search box. */
export const escapeAction = (value: string): "clear" | "blur" => (value.trim() ? "clear" : "blur");

/** Alt+1..7 (read from the physical key, so it works with any keyboard layout and on a Mac): the site in that slot. */
export function siteForKey(e: { altKey?: boolean; ctrlKey?: boolean; metaKey?: boolean; code?: string }): SiteId | null {
  if (!e.altKey || e.ctrlKey || e.metaKey) return null;
  const m = /^(?:Digit|Numpad)([1-9])$/.exec(e.code ?? "");
  return m ? (SITE_IDS[Number(m[1]) - 1] ?? null) : null;
}

/** Turns a site filter on or off in the query text itself, so the box always shows what is searched:
 *  "python" -> "python from claude" -> "python". */
export function toggleSite(q: string, site: SiteId): string {
  const chip = parseQuery(q).chips.find((c) => c.kind === "site" && c.label === SITE_NAMES[site]);
  if (chip) return dropChip(q, chip);
  return `${q.trim()} from ${site}`.trim();
}

/** The sites filtered on in a query, in the order of the filter bar. */
export const sitesIn = (q: string): SiteId[] => parseQuery(q).filters.sites;
