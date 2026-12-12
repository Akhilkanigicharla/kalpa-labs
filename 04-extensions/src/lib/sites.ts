// v2.1: "Group by site" and quick switch. Both run on this computer only: no AI service, no network.
// Group by site is the private, works-everywhere answer to AI tab grouping (research #9: Chrome's own Tab Organizer
// needs Google sign-in and launched in the US first; fact check 12 Dec 2026: Google now says it may run on-device).

/** "www.youtube.com" -> "youtube.com"; null for anything that isn't a web page. */
export function siteOf(url: string): string | null {
  if (!/^https?:\/\//i.test(url)) return null;
  try { return new URL(url).hostname.replace(/^www\d?\./, "").toLowerCase() || null; } catch { return null; }
}

export interface GroupPlan { windowId: number; site: string; tabIds: number[] }
/** Per window: every site with at least 2 loose tabs (not pinned, not already in a group) becomes one group.
 *  Biggest groups first, at most 20 groups per window so the tab strip stays readable. */
export function groupBySite(tabs: { id: number; windowId: number; url: string; pinned: boolean; groupId?: number }[]): GroupPlan[] {
  const by = new Map<string, GroupPlan>();
  for (const t of tabs) {
    if (t.pinned || (t.groupId ?? -1) >= 0) continue;
    const site = siteOf(t.url); if (!site) continue;
    const k = `${t.windowId}\n${site}`;
    let g = by.get(k); if (!g) { g = { windowId: t.windowId, site, tabIds: [] }; by.set(k, g); }
    g.tabIds.push(t.id);
  }
  const out: GroupPlan[] = []; const perWin = new Map<number, number>();
  for (const g of [...by.values()].filter((x) => x.tabIds.length >= 2).sort((a, b) => b.tabIds.length - a.tabIds.length)) {
    const n = perWin.get(g.windowId) ?? 0; if (n >= 20) continue;
    perWin.set(g.windowId, n + 1); out.push(g);
  }
  return out;
}
/** Group title: the site without its last part ("youtube.com" -> "youtube"), max 30 characters. */
/** "github.com" → "github", "uidai.gov.in" → "uidai", "bbc.co.uk" → "bbc"; an IP address or "localhost" stays whole. */
export function groupTitle(site: string): string {
  if (/^[\d.]+$|^\[|:/.test(site)) return site.slice(0, 30);
  const p = site.split("."); if (p.length < 2) return site.slice(0, 30);
  const two = p.length > 2 && /^[a-z]{2}$/.test(p[p.length - 1] as string) && /^(co|com|org|net|gov|ac|edu|nic|res|ltd|plc|gen|firm|ind|ne|or|go)$/.test(p[p.length - 2] as string);
  return p.slice(0, two ? -2 : -1).join(".").slice(0, 30);
}

export interface OpenHit { id: number; windowId: number; title: string; url: string; score: number }
/** Quick switch: open tabs matching every word typed (title or address), best first: a title that starts with the
 *  words beats a match in the middle, which beats an address-only match. */
export function findOpen(tabs: { id: number; windowId: number; title: string; url: string }[], q: string, limit = 8): OpenHit[] {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean).slice(0, 8);
  if (!words.length) return [];
  const out: OpenHit[] = [];
  for (const t of tabs) {
    const title = (t.title || "").toLowerCase(), url = (t.url || "").toLowerCase();
    if (!words.every((w) => title.includes(w) || url.includes(w))) continue;
    const score = (title.startsWith(words[0]!) ? 3 : 0) + words.filter((w) => title.includes(w)).length * 2 + (siteOf(t.url)?.startsWith(words[0]!) ? 1 : 0);
    out.push({ id: t.id, windowId: t.windowId, title: t.title || t.url, url: t.url, score });
  }
  return out.sort((a, b) => b.score - a.score).slice(0, limit);
}
