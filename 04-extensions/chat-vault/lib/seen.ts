// Feature 2: "hide chats I've already opened". The vault remembers when each chat was last opened, on this computer only.
// (ReFind, arXiv 2608.12888: skipping sessions already looked at helps people re-find the right one faster.)
import { kvGet, kvSet } from "./db";

export const SEEN_KEY = "reading.seen";
export type SeenMap = Record<string, number>;
/** Most chats any one person opens; the oldest are forgotten first so the list never grows without end. */
export const SEEN_MAX = 5000;

export const getSeen = async (): Promise<SeenMap> => (await kvGet<SeenMap>(SEEN_KEY)) ?? {};

/** Pure: the map with this chat marked as opened now, trimmed to `max` entries (newest kept). */
export function withSeen(map: SeenMap, chatId: string, now: number, max = SEEN_MAX): SeenMap {
  const next: SeenMap = { ...map, [chatId]: now };
  const ids = Object.keys(next);
  if (ids.length <= max) return next;
  const keep = ids.sort((a, b) => next[b]! - next[a]!).slice(0, max);
  return Object.fromEntries(keep.map((id) => [id, next[id]!]));
}

export async function markSeen(chatId: string, now = Date.now()) {
  await kvSet(SEEN_KEY, withSeen(await getSeen(), chatId, now));
}
export const forgetSeen = () => kvSet(SEEN_KEY, {});

/** Plain words for when a chat was last opened: "today", "yesterday", "3 days ago", "on 4 Dec 2026". */
export function seenWords(ts: number, now = Date.now()): string {
  const d0 = new Date(now); d0.setHours(0, 0, 0, 0);
  const days = Math.floor((d0.getTime() - new Date(ts).setHours(0, 0, 0, 0)) / 864e5);
  if (days <= 0) return "today";
  if (days === 1) return "yesterday";
  if (days < 14) return `${days} days ago`;
  return `on ${new Date(ts).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" })}`;
}
