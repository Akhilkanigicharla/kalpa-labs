// v2.1 (12 Dec 2026): "Tab rest" and "auto-archive", Tab Lifeboat's answer to too many open tabs, done so that no tab
// is ever lost (research: /mnt/project-files/tab-lifeboat-2/research/advanced-features-2026-12-12.md #2 and #3).
// - Rest: a tab nobody has looked at for a while is unloaded with tabs.discard. It stays in the tab strip and reloads
//   when clicked, so nothing is closed. Same API as Chrome's Memory Saver and Auto Tab Discard; no new permission.
// - Archive (Pro): a tab untouched for many hours is first SAVED as part of an "Archived tabs" session, then closed.
//   Arc did this after 12 hours by default; restoring the session brings every tab back.
// Pure functions: the background passes in what browser.tabs.query returned.

export interface LiveTab {
  id: number; windowId: number; url: string; title: string;
  active: boolean; pinned: boolean; audible: boolean; discarded: boolean;
  autoDiscardable?: boolean; lastAccessed?: number; groupId?: number; incognito?: boolean;
}

/** Minutes before an idle tab rests (0 = off, the default: an update never changes how tabs behave until the person picks a time). */
export const REST_CHOICES = [0, 15, 30, 60, 120] as const;
/** Hours before an idle tab is archived (0 = off, the default). */
export const ARCHIVE_CHOICES = [0, 12, 24, 72] as const;
export const MAX_PER_RUN = 200;   // one run never touches more than this, so a 5,000-tab browser stays responsive

const web = (u: string) => /^https?:\/\//i.test(u);
/** Tabs that are never touched: the one you're on, pinned, playing sound, private, a site that asked not to be
 *  unloaded (autoDiscardable false), anything that isn't a web page, or a tab whose last use the browser didn't report. */
const keep = (t: LiveTab) => t.active || t.pinned || t.audible || t.incognito === true || t.autoDiscardable === false || !web(t.url) || !Number.isFinite(t.lastAccessed);

export function toRest(tabs: LiveTab[], now: number, minutes: number): number[] {
  if (!(minutes > 0)) return [];
  const cut = now - minutes * 60_000;
  return tabs.filter((t) => !keep(t) && !t.discarded && (t.lastAccessed as number) <= cut)
    .sort((a, b) => (a.lastAccessed as number) - (b.lastAccessed as number)).slice(0, MAX_PER_RUN).map((t) => t.id);
}

/** Tabs to archive. Tabs inside a tab group are left alone (you organised them on purpose), and so is any window where
 *  archiving would leave nothing but the active tab's window empty (the active tab is always kept, so a window never closes). */
export function toArchive(tabs: LiveTab[], now: number, hours: number): LiveTab[] {
  if (!(hours > 0)) return [];
  const cut = now - hours * 3_600_000;
  return tabs.filter((t) => !keep(t) && (t.groupId ?? -1) < 0 && (t.lastAccessed as number) <= cut)
    .sort((a, b) => (a.lastAccessed as number) - (b.lastAccessed as number)).slice(0, MAX_PER_RUN);
}

/** "Archived tabs · 12 Dec": the session name, in the person's own date format. */
export const archiveName = (now: number, locale = "en-GB") =>
  `Archived tabs · ${new Date(now).toLocaleDateString(locale, { day: "numeric", month: "short" })}`;

export const restLabel = (m: number) => (m === 0 ? "Off" : m < 60 ? `After ${m} minutes` : `After ${m / 60} hour${m === 60 ? "" : "s"}`);
