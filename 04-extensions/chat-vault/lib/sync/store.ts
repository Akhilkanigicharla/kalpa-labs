// What account sync keeps on this device (browser.storage.local, readable by the extension and its own content scripts):
// which sites the person turned on, when they accepted the notice for each, each site's last run, the chats already
// read (id -> when the site last changed it) and the cached remote policy. Nothing here holds a token or a cookie.
// The gate below is the one place that decides whether a sync may start.
import type { SiteId } from "../model";
import { gapMs, type PolicyCache, policyFrom, siteAllowed, type SyncPolicy } from "../sync-policy";
import type { EndStatus } from "./run";

/** Bump when the notice's words change in a way the person should read again. */
export const NOTICE_VERSION = 1;

export interface Acceptance { at: number; v: number }
export interface SiteRun {
  lastAt?: number; count?: number; added?: number; status?: EndStatus;
  /** Everything the site listed has been read (so the next run may stop early). */ complete?: boolean;
  /** The day (UTC, yyyy-mm-dd) and how many chats were read that day, for the daily cap. */ day?: string; readToday?: number;
}
export interface SyncStore {
  consent?: boolean;
  "sync.policy"?: PolicyCache;
  "sync.accept"?: Partial<Record<SiteId, Acceptance>>;
  "sync.on"?: SiteId[];
  "sync.runs"?: Partial<Record<SiteId, SiteRun>>;
}
export const KEYS = ["sync.policy", "sync.accept", "sync.on", "sync.runs", "consent"] as const;
export const seenKey = (s: SiteId) => `sync.seen.${s}`;
/** Chats read per site per day at most (a first sync of a big history takes a few days, calmly). */
export const DAILY_CAP = 300;

export interface Area { get(keys: string | string[]): Promise<Record<string, unknown>>; set(items: Record<string, unknown>): Promise<void> }
export const local = (): Area => browser.storage.local as unknown as Area;

export async function readStore(a: Area = local()): Promise<SyncStore> {
  return (await a.get([...KEYS])) as SyncStore;
}

export type GateWhy = "no-consent" | "off-by-us" | "not-accepted" | "switched-off" | "daily-cap";
export type Gate = { ok: true; gapMs: number; budget: number } | { ok: false; why: GateWhy };
export const utcDay = (t: number) => new Date(t).toISOString().slice(0, 10);

/** May a sync for this site start? Every condition must hold: the person said yes to the vault at all, the policy in
 *  force allows the site, they accepted this site's notice (current wording), the site's switch is on, and today's
 *  reading cap isn't used up. */
export function gate(site: SiteId, st: SyncStore, now = Date.now(), policy: SyncPolicy = policyFrom(st["sync.policy"], now)): Gate {
  if (!st.consent) return { ok: false, why: "no-consent" };
  if (!siteAllowed(policy, site)) return { ok: false, why: "off-by-us" };
  const acc = st["sync.accept"]?.[site];
  if (!acc || acc.v !== NOTICE_VERSION || !(acc.at > 0)) return { ok: false, why: "not-accepted" };
  if (!(st["sync.on"] ?? []).includes(site)) return { ok: false, why: "switched-off" };
  const run = st["sync.runs"]?.[site];
  const budget = DAILY_CAP - (run?.day === utcDay(now) ? run.readToday ?? 0 : 0);
  if (budget <= 0) return { ok: false, why: "daily-cap" };
  return { ok: true, gapMs: gapMs(policy, site), budget };
}

/** Turning a site on: refused unless the policy allows it and the notice was accepted now (the UI shows it first) or
 *  before, in its current wording. The acceptance and its date are kept on this device. */
export async function turnOn(site: SiteId, acceptedNow: boolean, policy: SyncPolicy, now: number, a: Area = local()): Promise<boolean> {
  if (!siteAllowed(policy, site)) return false;
  const st = await readStore(a);
  const acc = { ...(st["sync.accept"] ?? {}) };
  if (acceptedNow) acc[site] = { at: now, v: NOTICE_VERSION };
  if (acc[site]?.v !== NOTICE_VERSION) return false;
  await a.set({ "sync.accept": acc, "sync.on": [...new Set([...(st["sync.on"] ?? []), site])] });
  return true;
}
export async function turnOff(site: SiteId, a: Area = local()) {
  const st = await readStore(a);
  await a.set({ "sync.on": (st["sync.on"] ?? []).filter((s) => s !== site) });
}
export const accepted = (st: SyncStore, site: SiteId) => st["sync.accept"]?.[site]?.v === NOTICE_VERSION ? st["sync.accept"]?.[site] : undefined;

/** Records a finished run: its end, the chats read today, and whether everything is now read. */
export async function saveRun(site: SiteId, r: { status: EndStatus; read: number; saved: number; count: number; complete: boolean }, now: number, a: Area = local()) {
  const st = await readStore(a);
  const old = st["sync.runs"]?.[site] ?? {};
  const day = utcDay(now);
  // a run that stopped part way leaves chats unread, so the next run reads the whole list again (complete: false)
  const run: SiteRun = { lastAt: now, count: r.count, added: r.saved, status: r.status, complete: r.complete, day, readToday: (old.day === day ? old.readToday ?? 0 : 0) + r.read };
  await a.set({ "sync.runs": { ...(st["sync.runs"] ?? {}), [site]: run } });
}
export async function readSeen(site: SiteId, a: Area = local()): Promise<Record<string, number>> {
  const v = (await a.get(seenKey(site)))[seenKey(site)];
  return v && typeof v === "object" && !Array.isArray(v) ? (v as Record<string, number>) : {};
}
export const writeSeen = (site: SiteId, seen: Record<string, number>, a: Area = local()) => a.set({ [seenKey(site)]: seen });

export type SiteStatus = "allowed" | "off-by-us" | "unverified" | "needs-sign-in";
export const STATUS_WORDS: Record<SiteStatus, string> = { allowed: "Available", "off-by-us": "Turned off by us", unverified: "Unverified", "needs-sign-in": "Needs sign-in" };
/** The one status a site's row shows: turned off by us wins, then a sign-in the last run asked for, then unverified. */
export function statusOf(allowed: boolean, verified: boolean, run?: SiteRun): SiteStatus {
  if (!allowed) return "off-by-us";
  if (run?.status === "sign-in") return "needs-sign-in";
  return verified ? "allowed" : "unverified";
}
