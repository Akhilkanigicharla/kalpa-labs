// One account-sync run for one site: list the person's chats (newest first), keep only those new or changed since they
// were last read or imported (incremental, and no second read of a chat an export file already brought in), read each,
// save them in small batches (the vault merges by site and chat id, lib/db.ts saveChat, so a chat is never doubled),
// and report progress as "n of N". At most `budget` chats are read per run (a calm first sync over a few days).
// Pause and cancel work between requests; a sign-in page, a check page or a busy site stops the run, keeping what was read.
import type { Imported } from "../import-base";
import { SignInNeeded, SiteBusy, SiteChallenge, SyncCancelled } from "./rate";
import type { Connector, Ctx, ListItem } from "./types";

export type Phase = "listing" | "reading" | "paused" | "waiting" | "done" | "partial" | "cancelled" | "sign-in" | "challenge" | "busy" | "error";
export interface Progress { phase: Phase; done: number; total: number; saved: number; found: number; waitMs?: number }
export type EndStatus = "ok" | "partial" | "cancelled" | "sign-in" | "challenge" | "busy" | "error";
export interface RunResult { status: EndStatus; read: number; total: number; saved: number; skipped: number; seen: Record<string, number>; complete: boolean }

/** Up to date already? Read in an earlier run, or in the vault with messages (from an export file or a saved page), and
 *  not changed on the site since. A chat whose site gives no change time is read once. */
export function upToDate(it: ListItem, seen: Record<string, number>, known: Record<string, number>): boolean {
  const at = Math.max(seen[it.id] ?? -1, known[it.id] ?? -1);
  return at >= 0 && (it.updatedAt === 0 || at >= it.updatedAt);
}
/** After this many chats in a row that are already up to date, a newest-first list has nothing newer further down. */
export const STOP_AFTER_KNOWN = 25;
/** Chats read in one run at most (the legal read suggests 300-500 a day for a first sync). */
export const RUN_BUDGET = 300;

export interface RunDeps {
  connector: Connector;
  ctx: Ctx;
  /** id -> updatedAt of chats read in earlier syncs (copied, not changed in place). */
  seen: Record<string, number>;
  /** id -> updatedAt of this site's chats already in the vault with their messages (imports, saved pages). */
  known?: Record<string, number>;
  /** The last run read everything, so a newest-first list may stop early. */
  earlyStop?: boolean;
  budget?: number;
  /** Saves a batch; resolves once it's in the vault. */
  save: (chats: Imported[]) => Promise<void>;
  progress?: (p: Progress) => void;
  isPaused?: () => boolean;
  batch?: number;
}

export async function runSync(d: RunDeps): Promise<RunResult> {
  const seen = { ...d.seen };
  const known = d.known ?? {};
  const todo: ListItem[] = [];
  const ids = new Set<string>();
  const budget = Math.max(0, d.budget ?? RUN_BUDGET);
  let read = 0, saved = 0, skipped = 0, total = 0, stoppedEarly = false;
  const tell = (phase: Phase) => d.progress?.({ phase: d.isPaused?.() && (phase === "reading" || phase === "listing") ? "paused" : phase, done: read, total, saved, found: ids.size });
  const finish = (status: EndStatus, complete = false): RunResult => ({ status, read, total, saved, skipped, seen, complete });
  let pending: { chat: Imported; at: number }[] = [];
  const flush = async () => {
    if (!pending.length) return;
    const batch = pending; pending = [];
    await d.save(batch.map((b) => b.chat));
    saved += batch.length;
    for (const b of batch) seen[b.chat.siteChatId] = b.at;
  };
  try {
    tell("listing");
    let streak = 0;
    outer: for await (const page of d.connector.list(d.ctx)) {
      for (const it of page) {
        if (!it.id || ids.has(it.id)) continue;   // the same chat on two pages (lists move while we read them)
        ids.add(it.id);
        if (upToDate(it, seen, known)) {
          skipped++;
          if (d.earlyStop && d.connector.newestFirst && ++streak >= STOP_AFTER_KNOWN) { stoppedEarly = true; break outer; }
          continue;
        }
        streak = 0;
        todo.push(it);
      }
      tell("listing");
    }
    const now = todo.slice(0, budget);
    total = now.length;
    for (const it of now) {
      tell("reading");
      const chat = await d.connector.read(d.ctx, it);
      read++;
      // remember the list's change time, so the next run compares like with like
      if (chat) pending.push({ chat: { ...chat, siteChatId: it.id }, at: it.updatedAt || chat.updatedAt });
      else seen[it.id] = it.updatedAt;   // an empty chat: don't ask again until it changes
      if (pending.length >= (d.batch ?? 10)) await flush();
    }
    await flush();
    const left = todo.length > now.length;
    tell(left ? "partial" : "done");
    // complete: everything the site lists is now read (an early stop counts when the run before was complete too)
    return finish(left ? "partial" : "ok", !left && (stoppedEarly ? !!d.earlyStop : true));
  } catch (e) {
    await flush().catch(() => {});   // what was read before the stop is kept
    const status: EndStatus = e instanceof SyncCancelled ? "cancelled" : e instanceof SignInNeeded ? "sign-in"
      : e instanceof SiteChallenge ? "challenge" : e instanceof SiteBusy ? "busy" : "error";
    tell(status);
    return finish(status);
  }
}
