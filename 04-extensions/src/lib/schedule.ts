// v2.7: tab groups on a timetable, and a focus timer (research/v27-unique-features-2026-12-19.md, items 1 and 2).
// A schedule reopens a saved session at a set time on chosen days (say Work at 9:00 on weekdays) and can save and close
// that window later (18:00). A focus timer gives the current tab group (or window) N minutes, then saves it and closes it,
// so nothing is lost. Times are the computer's own local time. Free: 1 schedule; Pro: 20.
export interface Schedule { id: string; sessionId: string; name: string; days: number[]; at: string; closeAt?: string; on: boolean }
export const SCHEDULES = { free: 1, pro: 20 } as const;
export const TIME_RE = /^([01]\d|2[0-3]):[0-5]\d$/;
export const DAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
export const WEEKDAYS = [1, 2, 3, 4, 5];

/** A schedule from page input, or an English reason it can't be saved. */
export function checkSchedule(x: Partial<Schedule>): Schedule | string {
  const days = [...new Set((x.days ?? []).filter((d) => Number.isInteger(d) && d >= 0 && d <= 6))].sort();
  if (!x.id || !x.sessionId) return "Pick a saved session first.";
  if (!days.length) return "Pick at least one day.";
  if (!x.at || !TIME_RE.test(x.at)) return "Pick a time to open it.";
  if (x.closeAt && !TIME_RE.test(x.closeAt)) return "Pick a time to close it, or leave it empty.";
  if (x.closeAt && x.closeAt === x.at) return "The close time must be different from the open time.";
  return { id: x.id, sessionId: x.sessionId, name: (x.name ?? "").slice(0, 200), days, at: x.at, ...(x.closeAt ? { closeAt: x.closeAt } : {}), on: x.on !== false };
}

/** The next moment after `now` when `time` (HH:MM, local) falls on one of `days`. Handles clock changes by building the date. */
export function nextAt(days: number[], time: string, now = Date.now()): number | null {
  if (!days.length || !TIME_RE.test(time)) return null;
  const [h, m] = time.split(":").map(Number) as [number, number];
  for (let i = 0; i <= 7; i++) {
    const d = new Date(now); d.setDate(d.getDate() + i); d.setHours(h, m, 0, 0);
    if (d.getTime() > now && days.includes(d.getDay())) return d.getTime();
  }
  return null;
}
/** "Mon–Fri at 09:00, closes 18:00" */
export function describe(s: Pick<Schedule, "days" | "at" | "closeAt">): string {
  const d = [...s.days].sort();
  const days = d.length === 7 ? "Every day" : d.join() === WEEKDAYS.join() ? "Weekdays" : d.join() === "0,6" ? "Weekends" : d.map((x) => DAY_NAMES[x]).join(", ");
  return `${days} at ${s.at}${s.closeAt ? `, saves and closes at ${s.closeAt}` : ""}`;
}

export interface Focus { until: number; minutes: number; windowId: number; groupId: number | null; label: string }
export const FOCUS_MINUTES = [15, 25, 45, 60, 90];
export const focusLeft = (f: Pick<Focus, "until"> | null, now = Date.now()) => (f ? Math.max(0, Math.ceil((f.until - now) / 60000)) : 0);
