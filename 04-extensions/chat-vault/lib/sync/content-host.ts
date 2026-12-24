// Account sync inside the content script, on the AI site's own page. Only the extension's own vault page can start,
// pause, resume or cancel it, and only when the person pressed "Sync now" there. Before a single request it checks the
// gate (lib/sync/store.ts); then it runs the site's connector with the page's own session, hands each batch of chats to
// the extension's background to save, and reports progress back to the vault. One run at a time per page. Tokens live
// only inside the run's memory and are dropped when it ends.
import type { SiteId } from "../model";
import { connectorFor } from "./index";
import { type Clock, Control, realClock } from "./rate";
import { type Progress, runSync } from "./run";
import { type Area, gate, local, readSeen, readStore, saveRun, writeSeen } from "./store";
import { type Fetcher, makeCtx } from "./types";

export type SyncMsg = { type: "sync:start"; site: SiteId; known?: unknown } | { type: "sync:pause" | "sync:resume" | "sync:cancel" | "sync:status" };
export interface HostDeps { fetch: Fetcher; clock: Clock; area: Area; send: (m: unknown) => Promise<unknown>; origin: string; doc: Document | null; local: Pick<Storage, "getItem"> | null }
const realDeps = (): HostDeps => ({
  fetch: (u, i) => fetch(u, i), clock: realClock, area: local(), send: (m) => browser.runtime.sendMessage(m).catch(() => null),
  origin: location.origin, doc: document, local: window.localStorage,
});

let running: { site: SiteId; control: Control; last: Progress; done: Promise<void> } | null = null;

const ACTIVE_PHASES = new Set<Progress["phase"]>(["listing", "reading", "paused", "waiting"]);
const MAX_KNOWN = 100_000;
/** The vault's own list of this site's saved chats (id -> last change), checked field by field. */
export function readKnown(v: unknown): Record<string, number> {
  const out: Record<string, number> = {};
  if (!v || typeof v !== "object" || Array.isArray(v)) return out;
  let n = 0;
  for (const [k, t] of Object.entries(v)) {
    if (++n > MAX_KNOWN) break;
    if (k.length <= 200 && typeof t === "number" && Number.isFinite(t) && t >= 0) out[k] = t;
  }
  return out;
}

export async function startSync(site: SiteId, known: Record<string, number> = {}, d: HostDeps = realDeps()): Promise<{ started: boolean; why?: string; done?: Promise<void> }> {
  if (running) return { started: false, why: "running" };
  const connector = connectorFor(site);
  const now = d.clock.now();
  const st = await readStore(d.area);
  const g = gate(site, st, now);
  if (!g.ok) return { started: false, why: g.why };
  if (!connector) return { started: false, why: "off-by-us" };
  const control = new Control();
  let final: Progress | null = null;
  // the run's last word waits until the run is recorded, so the vault redraws with the new totals
  const tell = (p: Progress) => {
    if (running) running.last = p;
    if (ACTIVE_PHASES.has(p.phase)) void d.send({ type: "sync:progress", site, ...p }); else final = p;
  };
  const ctx = makeCtx({
    origin: d.origin, fetch: d.fetch, clock: d.clock, control, gapMs: g.gapMs, doc: d.doc, local: d.local,
    onWait: (ms) => { if (running) tell({ ...running.last, phase: "waiting", waitMs: ms }); },
  });
  running = { site, control, last: { phase: "listing", done: 0, total: 0, saved: 0, found: 0 }, done: Promise.resolve() };
  const done = (async () => {
    try {
      const r = await runSync({
        connector, ctx, seen: await readSeen(site, d.area), known, budget: g.budget, earlyStop: st["sync.runs"]?.[site]?.complete === true,
        progress: tell, isPaused: () => control.isPaused,
        save: async (chats) => {
          const res = (await d.send({ type: "sync:save", chats })) as { ok?: boolean } | null;
          if (!res?.ok) throw new Error("save");
        },
      });
      await writeSeen(site, r.seen, d.area);
      await saveRun(site, { status: r.status, read: r.read, saved: r.saved, count: Object.keys(r.seen).length, complete: r.complete }, d.clock.now(), d.area);
      // one line for the trust log: how many requests went to this site, and how many bytes they carried
      void d.send({ type: "sync:done", site, status: r.status, requests: ctx.stats.requests, bytesOut: ctx.stats.bytesOut, saved: r.saved });
    } finally {
      ctx.memo.clear();
      running = null;
      if (final) void d.send({ type: "sync:progress", site, ...(final as Progress) });
    }
  })();
  running.done = done;
  return { started: true, done };
}

/** Messages from the extension's own vault page only (the caller checks the sender). pageSite is this page's AI site:
 *  a start for any other site is refused. Returns true when it will answer later. */
export function onSyncMessage(m: SyncMsg, pageSite: SiteId, reply: (x: unknown) => void): boolean {
  if (m.type === "sync:start") {
    if (m.site !== pageSite) { reply({ started: false, why: "wrong-site" }); return false; }
    void startSync(m.site, readKnown(m.known)).then(({ started, why }) => reply({ started, why }), () => reply({ started: false, why: "error" }));
    return true;
  }
  if (m.type === "sync:status") { reply(running ? { site: running.site, paused: running.control.isPaused, ...running.last } : null); return false; }
  if (!running) { reply({ ok: false }); return false; }
  const r = running;
  if (m.type === "sync:pause") { r.control.pause(); void browser.runtime.sendMessage({ type: "sync:progress", site: r.site, ...r.last, phase: "paused" }).catch(() => {}); }
  if (m.type === "sync:resume") { r.control.resume(); void browser.runtime.sendMessage({ type: "sync:progress", site: r.site, ...r.last, phase: r.last.phase === "paused" ? "reading" : r.last.phase }).catch(() => {}); }
  if (m.type === "sync:cancel") r.control.cancel();
  reply({ ok: true });
  return false;
}

/** For tests: the run in progress, if any. */
export const current = () => running;
