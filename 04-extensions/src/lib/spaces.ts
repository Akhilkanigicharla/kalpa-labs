// v2.2 (12 Dec 2026): Spaces, one click to switch a window between "Work", "Study", "Client A"… (research #4: Workona's
// core feature; Arc, Zen, Edge, Vivaldi and Opera have it built in, Chrome does not). A space is an ordinary saved
// session marked source "space", so it is backed up, exported and restored like every other session.
// Switching never loses a tab: the window's tabs are saved into the space you leave (or into a "Before switching"
// session when you were in no space), the target space's tabs open, and only then are the old tabs closed.
// Pinned tabs stay put in every space, like Arc's favourites.
import { CAPS, clip, restorable, type SavedGroup, type SavedWindow, type Session } from "./model";

export const SPACE_SOURCE = "space";
export const MAX_SPACES = 12;
/** Akhil, 12 Dec 2026: "Yes, 3 free spaces". Free makes up to 3 spaces, Pro up to 12. A free user who already has more
 *  (made during the trial or under Pro) keeps every one and can still switch to all of them; only new ones wait. */
export const FREE_SPACES = 3;
export const isSpace = (s: Pick<Session, "source">) => s.source === SPACE_SOURCE;

export function spaceNameIssue(name: string, existing: string[], pro = true): string | null {
  const n = clip(name, CAPS.name);
  if (!n) return "Give the space a name, for example Work or Study.";
  if (existing.some((e) => e.toLowerCase() === n.toLowerCase())) return `You already have a space called "${n}".`;
  if (existing.length >= MAX_SPACES) return `You can have up to ${MAX_SPACES} spaces. Delete one first.`;
  if (!pro && existing.length >= FREE_SPACES) return `Free includes ${FREE_SPACES} spaces. Pro gives you up to ${MAX_SPACES}; your spaces stay as they are.`;
  return null;
}

const BLANK = /^(chrome|edge|brave|opera|vivaldi):\/\/(newtab|new-tab-page)\/?$|^about:(blank|newtab|home)$|^$/i;
export interface WinTab { id: number; url: string; title: string; pinned: boolean; groupId?: number }
/** What switching away from a window keeps (pinned tabs), what it stores (every other web tab, with its groups) and
 *  which tabs it closes once the target space is open. */
export function planLeave(tabs: WinTab[], groups: { id: number; title?: string; color: string; collapsed?: boolean }[]): { store: SavedWindow; close: number[] } {
  const loose = tabs.filter((t) => !t.pinned);
  const web = loose.filter((t) => restorable(t.url));
  const used = new Set(web.map((t) => t.groupId).filter((g): g is number => g !== undefined && g >= 0));
  const gs: SavedGroup[] = groups.filter((g) => used.has(g.id)).map((g) => ({ key: String(g.id), title: clip(g.title, CAPS.group), color: g.color as SavedGroup["color"], collapsed: !!g.collapsed }));
  return {
    store: { tabs: web.map((t) => ({ url: t.url, title: clip(t.title, CAPS.title) || t.url, groupKey: t.groupId !== undefined && t.groupId >= 0 ? String(t.groupId) : null })), groups: gs },
    // Only what was saved closes, plus empty new-tab pages. A tab that can't be saved (a local file, a settings page,
    // another extension's page) stays open in the window, so switching never loses anything (triple check, 12 Dec 2026).
    close: loose.filter((t) => restorable(t.url) || BLANK.test(t.url)).map((t) => t.id),
  };
}

/** A space opens without its pinned tabs (pinned ones never left the window). */
export const openPart = (s: Session): Session => ({ ...s, windows: s.windows.map((w) => ({ ...w, tabs: w.tabs.filter((t) => !t.pinned), focused: true })).filter((w) => w.tabs.length) });

/** v2.8.1 (second check): what leaving a space writes. A window with nothing to keep never overwrites the space (it
 *  used to be saved with 0 tabs). When the tabs changed, the space's old copy goes to Recently deleted first, under
 *  its own id, so a switch can be undone for 7 days. */
export function leaveWrites(from: Session, store: SavedWindow, now: number, oldId: string): { put: Session | null; old: Session | null } {
  if (!store.tabs.length) return { put: null, old: null };
  const urls = (ws: SavedWindow[]) => JSON.stringify(ws.map((w) => w.tabs.map((t) => [t.url, t.groupKey ?? null])));
  const old = urls(from.windows) === urls([store]) ? null : { ...from, id: oldId, name: clip(`${from.name} (before switching)`, CAPS.name), source: undefined, createdAt: now };
  return { put: { ...from, windows: [store], updatedAt: now }, old };
}
