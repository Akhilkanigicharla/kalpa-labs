// v0.5 (4 Dec 2026): anonymous usage insights, OFF until the user says yes (Akhil: "get more insights about how
// people are using so that we can build better"). What is sent is a short allow-list of event names with small
// fixed properties (counts are bucketed, choices are enums). Never a URL, page title, session name, search text or
// anything typed. The id is a random number made on this computer, not linked to any account.
// Destination: Kalpa Labs' PostHog project (EU cloud, IP addresses anonymised in the project settings).
// The project key below is PostHog's public write-only "project API key": it can add events, not read them.

export const POSTHOG = { host: "https://eu.i.posthog.com", key: "phc_maGH3EQuPJgNo9Zb3Zw94QL9BaSERKEURVs7qVcbs35j" };
export const QUEUE_MAX = 200;        // events kept while offline; oldest dropped first
export const FLUSH_AT = 20;          // send as soon as this many are waiting
export const MAX_AGE_MS = 3 * 864e5; // events older than 3 days are dropped, never sent late
export const TIMEOUT_MS = 10_000;

/** Every event Tab Lifeboat may send, with the only properties each may carry and their allowed values. */
const ENUMS = {
  scope: ["all", "window", "selected", "here", "new"],
  where: ["popup", "options", "menu", "shortcut", "banner", "toast"],
  format: ["onetab", "sessionbuddy", "toby", "pocket", "edge", "bookmarks", "urls", "tablifeboat", "csv", "markdown", "unknown"],
  kind: ["md", "txt", "csv", "json", "html"],
  feature: ["history", "daily_file", "drive", "cleanup", "timeline", "lock", "verify"],
  plan: ["free", "trial", "pro"],
  bill: ["week", "month", "year", "lifetime"],
  topic: ["bug", "idea", "pro", "praise", "other"],
  section: ["sessions", "trash", "find", "import", "file", "auto", "pro", "priv", "tidy", "diff"],
  reason: ["restart", "update", "chrome-update"],
  // v2.6 error counts (opt-in like everything here): which part failed and a fixed reason word, never the error text
  area: ["snapshot", "drive_backup", "drive_sync", "daily_file"],
  fail: ["signed-out", "offline", "quota", "busy", "server", "bad", "disk_full", "too_big", "unknown"],
} as const;
type EnumKey = keyof typeof ENUMS;
const NUMS = ["tabs", "groups", "windows", "sessions", "starred", "closed", "days", "rating", "hits", "trial_left"] as const;
type NumKey = (typeof NUMS)[number];
export const EVENTS: Record<string, readonly (EnumKey | NumKey | "ok")[]> = {
  installed: [], updated: [], active_day: ["sessions", "tabs", "starred", "days", "plan", "trial_left"],
  popup_opened: [], options_opened: ["section"],
  saved: ["scope", "where", "tabs", "groups", "windows"], saved_closed: ["scope", "tabs", "closed"],
  restored: ["scope", "where", "tabs", "ok"], tab_opened: ["where"], session_opened: ["where", "tabs"],
  searched: ["where", "hits"], starred: ["ok"], copied_links: ["tabs"], renamed: [], note_saved: [], pro_activated: [], deleted: ["where"], undo: [],
  imported: ["format", "tabs", "sessions"], exported: ["kind"], backup_restored: ["sessions"],
  edited: [], pro_feature: ["feature"], trial_started: ["days"], trial_ended: [],
  upgrade_viewed: ["plan", "trial_left"], upgrade_clicked: ["bill", "plan"],
  banner_shown: ["reason"], rate_asked: [], rate_answered: ["ok"], feedback_opened: ["where"],
  insights_answered: ["ok"],
  error: ["area", "fail"],
};

export type Props = Record<string, string | number | boolean>;
export type Queued = { event: string; at: number; props: Props };

/** Bucket a count so a single number can't fingerprint anyone: 0, 1, 2-5, 6-10, 11-25, 26-50, 51-100, 101-500, 500+. */
export function bucket(n: number): number {
  const steps = [0, 1, 2, 6, 11, 26, 51, 101, 501];
  let b = 0; for (const s of steps) if (n >= s) b = s; return b;
}

/** Keeps only allowed properties with allowed values; counts are bucketed. Unknown event names return null. */
export function clean(event: string, raw: Record<string, unknown> = {}): Props | null {
  const allowed = EVENTS[event]; if (!allowed) return null;
  const out: Props = {};
  for (const k of allowed) {
    const v = raw[k]; if (v === undefined) continue;
    if (k === "ok") { if (typeof v === "boolean") out.ok = v; continue; }
    if ((NUMS as readonly string[]).includes(k)) {
      if (typeof v === "number" && Number.isFinite(v) && v >= 0) out[k] = k === "rating" || k === "days" || k === "trial_left" ? Math.min(Math.round(v), 400) : bucket(v);
      continue;
    }
    const list = ENUMS[k as EnumKey] as readonly string[];
    if (typeof v === "string" && list.includes(v)) out[k] = v;
  }
  return out;
}

export function enqueue(q: Queued[], item: Queued, now = Date.now()): Queued[] {
  return [...q.filter((x) => now - x.at < MAX_AGE_MS), item].slice(-QUEUE_MAX);
}

/** The PostHog /batch/ body. Context added to every event: version, browser family, extension (not page) origin. */
export function batchBody(q: Queued[], id: string, ctx: { v: string; browser: string }) {
  return {
    api_key: POSTHOG.key,
    batch: q.map((x) => ({
      event: `tl_${x.event}`, timestamp: new Date(x.at).toISOString(),
      properties: { distinct_id: id, ...x.props, app_version: ctx.v, browser_family: ctx.browser, $lib: "tab-lifeboat" },
    })),
  };
}

/** One HTTPS POST with a timeout. True only on a 2xx answer; the caller keeps the queue otherwise. */
export async function post(body: unknown, f: typeof fetch = fetch, url = `${POSTHOG.host}/batch/`): Promise<boolean> {
  const ctl = new AbortController(); const t = setTimeout(() => ctl.abort(), TIMEOUT_MS);
  try {
    const r = await f(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), signal: ctl.signal, credentials: "omit", referrerPolicy: "no-referrer" });
    return r.ok;
  } catch { return false; } finally { clearTimeout(t); }
}

/** Exponential backoff after failed sends: 5, 10, 20 … minutes, at most 6 hours. */
export const backoffMs = (fails: number) => Math.min(6 * 3600e3, 5 * 60e3 * 2 ** Math.max(0, fails - 1));

/** Feedback form (explicit, always sent when the user presses Send). Checked here as well as in the page. */
export const FEEDBACK_MAX = 2000;
export function cleanFeedback(f: { rating?: unknown; topic?: unknown; text?: unknown; email?: unknown; tech?: unknown }):
  { ok: true; value: { rating: number | null; topic: string; text: string; email: string | null } } | { ok: false; error: string } {
  const text = typeof f.text === "string" ? f.text.split(String.fromCharCode(0)).join("").trim().slice(0, FEEDBACK_MAX) : "";
  if (text.length < 3) return { ok: false, error: "Please write a few words first." };
  const rating = Number.isInteger(f.rating) && (f.rating as number) >= 1 && (f.rating as number) <= 5 ? (f.rating as number) : null;
  const topic = typeof f.topic === "string" && (ENUMS.topic as readonly string[]).includes(f.topic) ? f.topic : "other";
  let email: string | null = null;
  if (typeof f.email === "string" && f.email.trim()) {
    const e = f.email.trim().slice(0, 254);
    if (!/^[^\s@<>"]+@[^\s@<>"]+\.[^\s@<>"]{2,}$/.test(e)) return { ok: false, error: "That email address doesn't look right. Leave it empty if you don't want a reply." };
    email = e;
  }
  return { ok: true, value: { rating, topic, text, email } };
}

/** v2.6: the fixed reason word for a failure (the error's own text never leaves the computer). */
export function failWord(e: unknown): (typeof ENUMS)["fail"][number] {
  const kind = (e as { kind?: unknown; name?: unknown })?.kind;
  if ((e as { name?: unknown })?.name === "DriveError" && typeof kind === "string" && (ENUMS.fail as readonly string[]).includes(kind)) return kind as (typeof ENUMS)["fail"][number];
  const name = (e as { name?: unknown })?.name; const msg = e instanceof Error ? e.message : "";
  if (name === "QuotaExceededError" || /quota/i.test(msg)) return "disk_full";
  if (/more than [\d,]+ (tabs|sessions)|too (big|large)/i.test(msg)) return "too_big";
  return "unknown";
}
