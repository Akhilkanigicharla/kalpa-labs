// Account sync policy: which AI sites "Sync from your account" may run on, and how slowly. Owner's decision and the legal
// read of each site's terms (sync-terms-2026-12-23): the export file stays the default; account sync is a separate opt-in
// per site. The list that turns a site on ships inside the extension (BUNDLED): ChatGPT, Claude and Gemini at launch;
// DeepSeek and Grok later, as a beta; Perplexity and Copilot never (their terms ban third-party software outright).
// A small remote list (a kill switch) can only turn a site OFF or slow it down, never turn one on or speed it up. It is
// pure data, read field by field, never code (Chrome Web Store rule on remote code). It is fetched at most every 12 hours,
// only when the person turns sync on or presses "Sync now". A failed fetch keeps the last good list (fail closed); once a
// list was fetched, a site it doesn't name is off; and if no list could be fetched for 7 days, every site pauses.
import { SITE_IDS, type SiteId } from "./model";

/** Why a site is off in the bundled list: "later" (a beta we may add) or "never". */
export type Availability = "now" | "later" | "never";
export interface SitePolicy { allowed: boolean; minIntervalMs: number; availability: Availability; note?: string }
export interface SyncPolicy { version: number; sites: Record<SiteId, SitePolicy> }
/** What the remote list may say about a site: on/off, a slower pace, a short note. Nothing else. */
export interface RemoteSite { allowed: boolean; minIntervalMs?: number; note?: string }
export interface RemotePolicy { version: number; sites: Partial<Record<SiteId, RemoteSite>> }
export interface PolicyCache { fetchedAt: number; remote: RemotePolicy | null; goodAt?: number; lastError?: string }

export const POLICY_URL = "https://kalpalabs.dpdns.org/chat-vault/sync-policy.json";
export const POLICY_TTL = 12 * 3600_000;
/** No good list for this long (after one was fetched once): every site pauses until the list can be read again. */
export const POLICY_STALE = 7 * 24 * 3600_000;
export const MAX_POLICY_BYTES = 16 * 1024;
/** About one request every 2.5 s (Claude every 4 s, its terms are the strictest of the three). */
export const DEFAULT_GAP_MS = 2500;
const MAX_GAP_MS = 10 * 60_000;
const MAX_NOTE = 200;

const on = (minIntervalMs: number): SitePolicy => ({ allowed: true, minIntervalMs, availability: "now" });
const off = (availability: Availability): SitePolicy => ({ allowed: false, minIntervalMs: DEFAULT_GAP_MS, availability });
export const BUNDLED: SyncPolicy = {
  version: 1,
  sites: { chatgpt: on(2500), claude: on(4000), gemini: on(2500), deepseek: off("later"), grok: off("later"), perplexity: off("never"), copilot: off("never") },
};

const isPlain = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v) && Object.getPrototypeOf(v) === Object.prototype;
const onlyKeys = (o: Record<string, unknown>, keys: string[]) => Object.keys(o).every((k) => keys.includes(k));

/** One site's entry, or null if anything about it is off-shape. */
function parseSite(v: unknown): RemoteSite | null {
  if (!isPlain(v) || !onlyKeys(v, ["allowed", "minIntervalMs", "note"]) || typeof v.allowed !== "boolean") return null;
  const out: RemoteSite = { allowed: v.allowed };
  if (v.minIntervalMs !== undefined) {
    if (!Number.isInteger(v.minIntervalMs) || (v.minIntervalMs as number) < 0 || (v.minIntervalMs as number) > MAX_GAP_MS) return null;
    out.minIntervalMs = v.minIntervalMs as number;
  }
  if (v.note !== undefined) {
    // plain words only: no markup, no links, no control characters, short
    if (typeof v.note !== "string" || v.note.length > MAX_NOTE || /[<>\p{Cc}]|https?:|www\./iu.test(v.note)) return null;
    out.note = v.note;
  }
  return out;
}

/** Strict reader for the remote list: size limit, exact keys, known sites only. Any fault rejects the whole list. */
export function parsePolicy(text: string): RemotePolicy | null {
  if (typeof text !== "string" || new TextEncoder().encode(text).length > MAX_POLICY_BYTES) return null;
  let data: unknown;
  try { data = JSON.parse(text); } catch { return null; }
  return checkRemote(data);
}
export function checkRemote(data: unknown): RemotePolicy | null {
  if (!isPlain(data) || !onlyKeys(data, ["version", "sites"])) return null;
  if (!Number.isInteger(data.version) || (data.version as number) < 1 || (data.version as number) > 1e9) return null;
  if (!isPlain(data.sites)) return null;
  const sites: RemotePolicy["sites"] = {};
  for (const [k, v] of Object.entries(data.sites)) {
    if (!SITE_IDS.includes(k as SiteId)) return null;
    const p = parseSite(v);
    if (!p) return null;
    sites[k as SiteId] = p;
  }
  return { version: data.version as number, sites };
}

/** The policy in force: a site is allowed only if the bundled list allows it AND the remote list (when there is one)
 *  names it as allowed. The remote can slow a site down, never speed it up. */
export function mergePolicy(bundled: SyncPolicy, remote: RemotePolicy | null): SyncPolicy {
  const sites = {} as Record<SiteId, SitePolicy>;
  for (const s of SITE_IDS) {
    const b = bundled.sites[s] ?? off("never");
    const r = remote ? remote.sites[s] : undefined;
    const allowed = b.allowed && (remote ? r?.allowed === true : true);
    const note = b.allowed && !allowed ? r?.note : undefined;
    sites[s] = { allowed, availability: b.availability, minIntervalMs: Math.max(b.minIntervalMs, r?.minIntervalMs ?? 0), ...(note ? { note } : {}) };
  }
  return { version: Math.max(bundled.version, remote?.version ?? 0), sites };
}

const ALL_OFF: RemotePolicy = { version: 1, sites: {} };
/** The policy in force from what is stored, without any network (content scripts and first paint use this). */
export function policyFrom(cache: PolicyCache | undefined, now = Date.now()): SyncPolicy {
  if (!cache?.remote) return mergePolicy(BUNDLED, null);
  const remote = checkRemote(cache.remote);
  // a stored list that no longer reads cleanly can't be trusted, and a list not refreshed for a week may be out of date
  if (!remote || now - (cache.goodAt ?? 0) > POLICY_STALE) return mergePolicy(BUNDLED, ALL_OFF);
  return mergePolicy(BUNDLED, remote);
}

export const siteAllowed = (p: SyncPolicy, s: SiteId) => p.sites[s]?.allowed === true;
export const gapMs = (p: SyncPolicy, s: SiteId) => Math.min(MAX_GAP_MS, Math.max(DEFAULT_GAP_MS, p.sites[s]?.minIntervalMs ?? DEFAULT_GAP_MS));

export interface PolicyDeps {
  now: () => number;
  /** GET the list. The vault page passes netFetch, so the trust log shows it. */
  get: (url: string) => Promise<{ ok: boolean; status: number; text: () => Promise<string>; size?: number | null }>;
  load: () => Promise<PolicyCache | undefined>;
  save: (c: PolicyCache) => Promise<void>;
}

/** Fetches the remote list at most once per 12 hours (unless forced) and keeps the last good one when a fetch fails. */
export async function refreshPolicy(d: PolicyDeps, force = false): Promise<{ policy: SyncPolicy; cache: PolicyCache; fetched: boolean }> {
  const old = (await d.load().catch(() => undefined)) ?? { fetchedAt: 0, remote: null };
  const now = d.now();
  if (!force && now - old.fetchedAt < POLICY_TTL && now >= old.fetchedAt) return { policy: policyFrom(old, now), cache: old, fetched: false };
  let cache: PolicyCache;
  try {
    const r = await d.get(POLICY_URL);
    if (!r.ok) throw new Error(`status ${r.status}`);
    if (r.size != null && r.size > MAX_POLICY_BYTES) throw new Error("too big");
    const parsed = parsePolicy(await r.text());
    if (!parsed) throw new Error("bad list");
    // an older list never replaces a newer one (no roll-back to a list that allowed more)
    const keep = old.remote && old.remote.version > parsed.version ? old.remote : parsed;
    cache = { fetchedAt: now, goodAt: now, remote: keep };
  } catch (e) {
    cache = { ...old, fetchedAt: now, lastError: (e as Error).message.slice(0, 80) };
  }
  await d.save(cache).catch(() => {});
  return { policy: policyFrom(cache, now), cache, fetched: true };
}
