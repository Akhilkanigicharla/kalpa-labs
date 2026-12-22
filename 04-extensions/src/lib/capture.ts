// Capture and restore through the browser APIs (chrome.tabs / chrome.tabGroups / chrome.windows).
import { CAPS, clip, type GroupColor, type SavedWindow, type Session, newId, restorable, sameKey } from "./model";

import type { browser } from "wxt/browser";

export type Br = typeof browser;

/** v0.3: `only` limits the capture to one window, and `selected` to its highlighted tabs (Ctrl/Shift-click in the tab strip). */
/** `stored` (optional) receives the browser id of every tab that went into the session, so "Save & close" closes exactly
 *  those and nothing that opened or finished loading in between. */
export async function captureAll(br: Br, kind: Session["kind"] = "manual", name?: string, only?: { windowId: number; selected?: boolean }, stored?: { id: number; url: string; pinned: boolean; windowId: number }[], winIds?: number[]): Promise<Session> {
  const wins = await br.windows.getAll({ populate: true, windowTypes: ["normal"] });
  const windows: SavedWindow[] = [];
  for (const w of wins) {
    if (w.incognito) continue; // never store private browsing
    if (only && w.id !== only.windowId) continue;
    const wt = (w.tabs ?? []).filter((t) => !only?.selected || t.highlighted);
    const groupIds = [...new Set(wt.map((t) => t.groupId).filter((g): g is number => g !== undefined && g >= 0))];
    // v2.7 review: a group that closes while we read must not fail the whole save (allSettled; its tabs stay, ungrouped)
    const groups = br.tabGroups ? (await Promise.allSettled(groupIds.map((id) => br.tabGroups.get(id)))).flatMap((r) => (r.status === "fulfilled" && r.value ? [r.value] : [])) : [];
    const known = new Set(groups.map((g: { id: number }) => String(g.id)));
    if (winIds && w.id !== undefined) winIds.push(w.id);
    windows.push({
      focused: w.focused,
      groups: groups.map((g: { id: number; title?: string; color: string; collapsed?: boolean }) => ({ key: String(g.id), title: g.title ?? "", color: g.color as GroupColor, collapsed: !!g.collapsed })),
      tabs: wt.filter((t) => t.url).map((t) => {
        if (stored && t.id !== undefined && w.id !== undefined) stored.push({ id: t.id, url: t.url!, pinned: !!t.pinned, windowId: w.id });
        return { url: t.url!, title: t.title ?? t.url!, pinned: !!t.pinned, groupKey: t.groupId !== undefined && t.groupId >= 0 && known.has(String(t.groupId)) ? String(t.groupId) : null };
      }),
    });
  }
  const d = new Date();
  return { id: newId(), kind, createdAt: d.getTime(), windows, name: clip(name, CAPS.name) || `${kind === "auto" ? "Auto snapshot" : "Saved"} ${stamp(d)}` };
}

/** Reopens every window of a session with pinned tabs and tab groups (title, colour, collapsed). Never closes anything.
 *  Big sessions (more than LAZY_AT tabs) open "asleep": at most LOADING tabs load at once, and each one is put to sleep
 *  (chrome.tabs.discard) after it finishes loading, so it keeps its address and title but frees memory until clicked.
 *  Reopening hundreds of tabs at once freezes or crashes the browser (a common complaint in tab-saver reviews).
 *  Tested in real Chrome: discarding a tab that is still loading crashed the browser, and discarding gives the tab a new id. */
export async function restore(br: Br, s: Session, wait = 250, canSleep = chromeMajor() >= SLEEP_FROM, openUrls?: Iterable<string>, onlyOpen = false, intoWindow?: number, lazyAt = LAZY_AT): Promise<{ windows: number; tabs: number; skipped: number; asleep: number; alreadyOpen: number }> {
  let tabs = 0, skipped = 0, asleep = 0, alreadyOpen = 0;
  // v0.3: pages already open (exact address, only a trailing slash ignored) are not opened twice
  const open = new Set([...(openUrls ?? [])].map(sameKey));
  const wanted = s.windows.map((w) => {
    const ok = w.tabs.filter((t) => restorable(t.url)); skipped += w.tabs.length - ok.length;
    // onlyOpen ("Open them anyway"): the reverse, only pages that are open now are opened again
    const fresh = ok.filter((t) => open.has(sameKey(t.url)) === onlyOpen); alreadyOpen += ok.length - fresh.length;
    return { w, ok: fresh };
  });
  const lazy = wanted.reduce((n, x) => n + x.ok.length, 0) > lazyAt;   // v2.2: the person can choose always / big sessions (default) / never
  for (const { w, ok } of wanted) {
    const head = ok[0];
    if (!head) continue;
    // v0.4 "Open here": the first window's tabs go into the window the user is in, the rest open as new windows
    let win: { id?: number; tabs?: { id?: number }[] } | undefined;
    if (intoWindow !== undefined) { const t = await br.tabs.create({ windowId: intoWindow, url: head.url, active: true }); win = { id: intoWindow, tabs: [t] }; intoWindow = undefined; }
    else win = await br.windows.create({ url: head.url, focused: !!w.focused });
    const first = win?.tabs?.[0];
    const created: { id: number; groupKey?: string | null }[] = [];
    if (first?.id !== undefined) { created.push({ id: first.id, groupKey: head.groupKey }); if (head.pinned) await br.tabs.update(first.id, { pinned: true }); }
    const loading = new Set<Promise<void>>();
    for (const t of ok.slice(1)) {
      while (lazy && loading.size >= LOADING) await Promise.race(loading);
      const nt = await br.tabs.create({ windowId: win?.id, url: t.url, pinned: !!t.pinned, active: false });
      if (nt.id === undefined) continue;
      const c = { id: nt.id, groupKey: t.groupKey }; created.push(c);
      if (!lazy) continue;
      const job: Promise<void> = (canSleep ? sleepWhenLoaded(br, c.id, wait) : waitLoaded(br, c.id, wait)).then((newId) => { if (newId !== null) { c.id = newId; asleep++; } }).finally(() => loading.delete(job));
      loading.add(job);
    }
    await Promise.all(loading);
    tabs += created.length;
    if (br.tabGroups) for (const g of w.groups) {
      const ids = created.filter((c) => c.groupKey === g.key).map((c) => c.id);
      if (!ids.length) continue;
      // v2.7 review: a tab the person closed during a long restore made tabs.group throw, so that window lost every
      // group and the windows after it never opened. Now: group only the tabs still there, and one failed group is skipped.
      try {
        const alive = (await Promise.all(ids.map((id) => br.tabs.get(id).then(() => id, () => null)))).filter((id): id is number => id !== null);
        if (!alive.length) continue;
        const gid = await br.tabs.group({ tabIds: alive as [number, ...number[]], createProperties: { windowId: win?.id } });
        await br.tabGroups.update(gid, { title: g.title, color: g.color, collapsed: g.collapsed });
      } catch { /* the tabs stay open, just not grouped */ }
    }
  }
  return { windows: s.windows.length, tabs, skipped, asleep, alreadyOpen };
}

/** Tested 12 Nov 2026: discarding a second tab crashed Chrome 153 (SIGSEGV, same machine) and worked on Chrome 156
 *  (here and on GitHub Actions). Older Chrome still gets the gentle restore (6 loading at a time), just without sleep. */
export const SLEEP_FROM = 156;
export function chromeMajor(ua = globalThis.navigator?.userAgent ?? ""): number {
  const m = /Chrom(?:e|ium)\/(\d+)/.exec(ua);
  return m ? Number(m[1]) : 0;
}

export const LAZY_AT = 15;   // sessions with more tabs than this open asleep
/** v2.2 setting "Restored tabs": asleep only for big sessions (default), always asleep, or always loaded. */
export type RestoreMode = "big" | "always" | "never";
export const lazyAtFor = (m: unknown) => (m === "always" ? 0 : m === "never" ? Number.POSITIVE_INFINITY : LAZY_AT);
export const LOADING = 6;    // tabs loading at the same time during a big restore

/** Gentle restore without sleep: wait until the tab has loaded (up to ~15 s) so only a few load at once. Always null. */
async function waitLoaded(br: Br, id: number, wait: number): Promise<null> {
  try { for (let i = 0; i < 60; i++) { if ((await br.tabs.get(id)).status === "complete") break; await new Promise((r) => setTimeout(r, wait)); } } catch { /* closed */ }
  return null;
}

/** Wait until the tab has finished loading (up to ~15 s), then discard it. Returns its new id, or null if it stays awake
 *  (still loading, closed or clicked by the user, or the browser refused). Never discards a loading tab: that crashed Chrome. */
async function sleepWhenLoaded(br: Br, id: number, wait: number): Promise<number | null> {
  try {
    for (let i = 0; i < 60; i++) {
      const t = await br.tabs.get(id);
      if (t.active) return null;
      if (t.status === "complete") { const d = await br.tabs.discard(id); return d?.id ?? null; }
      await new Promise((r) => setTimeout(r, wait));
    }
  } catch { /* tab closed by the user or discard refused: it simply stays loaded */ }
  return null;
}

/** "17 Oct, 8:46 pm": short, unambiguous for Indian and UK/US readers alike (no 10/17 vs 17/10 confusion). */
export function stamp(d: Date) {
  return `${d.getDate()} ${d.toLocaleString("en-GB", { month: "short" })}, ${d.toLocaleString("en-US", { hour: "numeric", minute: "2-digit", hour12: true }).toLowerCase().replace(/\s+/g, " ")}`;
}
