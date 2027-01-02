// v2.1: snooze a tab. It closes now and comes back by itself at the time picked (research #6: Tab Snooze is rated 4.9;
// the CMU "When the Tab Comes Due" study found people keep tabs open as reminders). Uses only the alarms permission we
// already have, and no notifications permission (that would add an install warning): a woken tab opens in the
// background and the toolbar badge shows how many came back.

export type SnoozeChoice = "hour" | "later" | "tonight" | "tomorrow" | "weekend" | "nextweek";
export const SNOOZE_CHOICES: { id: SnoozeChoice; label: string }[] = [
  { id: "hour", label: "In 1 hour" }, { id: "later", label: "Later today (3 hours)" }, { id: "tonight", label: "This evening (8 PM)" },
  { id: "tomorrow", label: "Tomorrow morning (9 AM)" }, { id: "weekend", label: "This weekend (Saturday 9 AM)" }, { id: "nextweek", label: "Next week (Monday 9 AM)" },
];
export const MAX_SNOOZED = 500;

export interface Snoozed { id: string; url: string; title: string; wakeAt: number; at: number }

/** When a snoozed tab wakes, in the person's local time. */
export function wakeTime(choice: SnoozeChoice, now: number): number {
  const d = new Date(now); const at = (days: number, h: number) => { const x = new Date(d); x.setDate(x.getDate() + days); x.setHours(h, 0, 0, 0); return x.getTime(); };
  switch (choice) {
    case "hour": return now + 3_600_000;
    case "later": return now + 3 * 3_600_000;
    case "tonight": { const t = at(0, 20); return t > now + 30 * 60_000 ? t : at(1, 20); }   // after 7:30 PM: tomorrow evening
    case "tomorrow": return at(1, 9);
    case "weekend": { const day = d.getDay(); const add = day === 6 ? 7 : (6 - day + 7) % 7 || 7; return at(add, 9); }   // next Saturday
    case "nextweek": { const day = d.getDay(); const add = (8 - day) % 7 || 7; return at(add, 9); }   // next Monday
  }
}

/** Adds one snoozed tab (http/https only), newest wake last; refuses past the cap so storage can't grow forever. */
export function addSnooze(list: Snoozed[], s: Snoozed): Snoozed[] {
  if (!/^https?:\/\//i.test(s.url) || s.url.length > 8192) throw new Error("Only web pages can be snoozed.");
  if (list.length >= MAX_SNOOZED) throw new Error(`You already have ${MAX_SNOOZED} snoozed tabs. Open or cancel some first.`);
  return [...list, { ...s, title: s.title.slice(0, 1000) }].sort((a, b) => a.wakeAt - b.wakeAt);
}
export const dueNow = (list: Snoozed[], now: number) => list.filter((s) => s.wakeAt <= now);
export const notDue = (list: Snoozed[], now: number) => list.filter((s) => s.wakeAt > now);
export const nextWake = (list: Snoozed[]) => (list.length ? Math.min(...list.map((s) => s.wakeAt)) : null);
/** Storage is untrusted: keep only well-formed entries. */
export function cleanSnoozed(x: unknown): Snoozed[] {
  if (!Array.isArray(x)) return [];
  return x.filter((s): s is Snoozed => !!s && typeof s === "object" && typeof s.id === "string" && typeof s.url === "string" && /^https?:\/\//i.test(s.url)
    && typeof s.title === "string" && Number.isFinite(s.wakeAt) && Number.isFinite(s.at)).slice(0, MAX_SNOOZED);
}

type OpenBr = { windows: { getLastFocused(o: object): Promise<{ id?: number }>; create(o: object): Promise<{ id?: number } | undefined> }; tabs: { create(o: object): Promise<unknown> } };
/** v2.8.1 (third check): opens each snoozed tab and returns the ids that really opened. With no window open (a Mac
 *  with every window closed) it makes one. A tab that couldn't open stays snoozed for the next try. */
export async function openDue(br: OpenBr, items: Snoozed[], active = false): Promise<Set<string>> {
  let windowId: number | undefined; try { windowId = (await br.windows.getLastFocused({ windowTypes: ["normal"] })).id; } catch { /* none open */ }
  const opened = new Set<string>();
  for (const s of items) {
    try {
      if (windowId === undefined) windowId = (await br.windows.create({ url: s.url, focused: active }))?.id;
      else await br.tabs.create({ url: s.url, active, windowId });
      opened.add(s.id);
    } catch { /* stays snoozed */ }
  }
  return opened;
}
