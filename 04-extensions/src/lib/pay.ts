// Tab Lifeboat payments, the parts that live in the extension (Akhil, 17 Dec 2026: "check every use case thrice … after
// payment it should throw notification payment completed … consider psychology and comfort").
// Kalpa payment standard: 00-hq/standards/payments.md. The provider (checkout, receipts, cancel, refunds) and the
// server that signs keys are not in the extension; the extension only checks a signed key, shows where Pro stands,
// and says thank you the moment a key arrives. Honest by rule: no false urgency, no nagging, no confirm-shaming
// (India's Guidelines for Prevention and Regulation of Dark Patterns, 2023).
import { graceFor, type Licence, type LicenceKind } from "./licence";

/** Where a licence stands. "soon" = a timed plan within its last days (shown once, as information, not pressure). */
export type Phase = "none" | "lifetime" | "active" | "soon" | "grace" | "ended";
export interface ProState { phase: Phase; kind: LicenceKind | null; endsAt: number | null; graceUntil: number | null }

/** Days before the end of a timed plan when the extension mentions it: 2 for a week, 3 for longer plans. */
export const soonFor = (kind: LicenceKind) => (kind === "week" ? 2 : 3) * 864e5;

/** The licence's phase at `now`. `expired` = the signature was good but exp + grace has passed (lib/licence.ts). */
export function proState(lic: Licence | null, now = Date.now()): ProState {
  if (!lic) return { phase: "none", kind: null, endsAt: null, graceUntil: null };
  if (lic.exp === null) return { phase: "lifetime", kind: lic.kind, endsAt: null, graceUntil: null };
  const graceUntil = lic.exp + graceFor(lic.kind);
  const phase: Phase = now > graceUntil ? "ended" : now > lic.exp ? "grace" : lic.exp - now <= soonFor(lic.kind) ? "soon" : "active";
  return { phase, kind: lic.kind, endsAt: lic.exp, graceUntil };
}

/** What Pro unlocks, in the order the Pro card lists it (the same English strings, so they are already translated).
 *  When Pro ends: nothing saved is deleted; these stop, and the free limits come back. */
export const UNLOCKS = [
  "90 days of snapshot history: go back to any day",
  "Backup to your own Google Drive every hour, and restore on any computer",
  "Every Drive backup is opened again and checked, so you know it will restore",
  "Lock your Drive backups with your own passphrase: even Google can't read them",
  "Your saved sessions on every computer you use, synced through your own Google Drive",
  "Up to 12 spaces (Free has 3)",
  "Auto-archive tabs you haven't used for a day, saved first so nothing is lost",
  "A backup file every day, saved by itself to Downloads/Tab Lifeboat",
  "Close duplicate tabs and tabs you haven't opened for a week, with an undo",
  "Share up to 100 tabs in one link (Free shares 20)",
  "Up to 20 tab groups that open on a schedule (Free has 1)",
  "Focus timer: give a tab group 25 minutes, then it's saved and closed",
  // v2.8 (research/tab-lifeboat-pro-research-2026-12-23.md)
  "A restore point every day at your time, and up to 30 kept (Free keeps 3)",
  "Locked backup files: only your passphrase opens them",
] as const;
/** v2.6: Drive lines only where Google Drive backup can actually be turned on (no OAuth client yet = not promised). */
export const unlocksFor = (driveReady: boolean): string[] => UNLOCKS.filter((u) => driveReady || !/Drive/.test(u));

/** The only site allowed to hand a key straight to the extension after checkout (manifest externally_connectable).
 *  Even from there, only a key the extension can verify is stored; anything else is refused. */
export const PAY_ORIGINS = ["https://kalpalabs.dpdns.org"];

/** An external message (from the thank-you page after checkout) is accepted only from PAY_ORIGINS, only as
 *  {type: "licence-set", key: "TLB1…"} and only under 1 KB. Returns the key, or null. */
export function externalKey(origin: string | undefined, m: unknown): string | null {
  if (!origin || !PAY_ORIGINS.includes(origin)) return null;
  if (!m || typeof m !== "object" || Array.isArray(m)) return null;
  const o = m as Record<string, unknown>;
  if (o.type !== "licence-set" || typeof o.key !== "string" || o.key.length > 1024 || !o.key.startsWith("TLB1.")) return null;
  return o.key.replace(/\s+/g, "");
}

/** The plan's name in a sentence ("weekly", "monthly", "yearly", "for life"). */
export const planWord = (k: LicenceKind | null) => (k === "week" ? "weekly" : k === "month" ? "monthly" : k === "year" ? "yearly" : "for life");

/** v2.6: a key handed over by our checkout page replaces the working key only if it gives more Pro (never lifetime -> weekly). */
export const replaces = (cur: Pick<Licence, "exp">, next: Pick<Licence, "exp">): boolean =>
  cur.exp !== null && (next.exp === null || next.exp > cur.exp);

/** v2.6: our licence server (00-hq/site/netlify/functions/tlb-refresh.mjs). It gets only the key, never tabs. */
export const LICENCE_API = "https://kalpalabs.dpdns.org/tlb/api/refresh";
/** The licence key Dodo Payments emails the buyer (not our TLB1 format); our server swaps it for a TLB1 key. */
export const DODO_KEY = /^[A-Za-z0-9][A-Za-z0-9_-]{7,99}$/;
const H = 36e5, D = 864e5;
/** When to ask the server for a newer key: a timed key from 2 days before its end until 30 days after (a renewal that
 *  came late still arrives); a lifetime key once a week (so a refund or lost dispute can end it). Never more than every 6 h. */
export function refreshDue(lic: Pick<Licence, "exp"> | null | undefined, lastCheck: number | null, now: number): boolean {
  if (!lic) return false;
  if (lastCheck !== null && now - lastCheck < 6 * H) return false;
  if (lic.exp === null) return lastCheck === null || now - lastCheck >= 7 * D;
  if (now > lic.exp + 30 * D) return false;
  return now >= lic.exp - 2 * D || lastCheck === null || now - lastCheck >= 7 * D;   // near renewal, or weekly so a refund ends a monthly plan too
}

/** v2.7: what the share and invite pages on our site may ask (manifest externally_connectable). Only from PAY_ORIGINS and
 *  only from pages under /tab-lifeboat/; a share link only as "v1." + base64url under 60,000 characters; a code only as
 *  8 letters and digits. Returns the checked request, or null (then the licence check below still runs). */
export function externalShare(origin: string | undefined, url: string | undefined, m: unknown): { type: "ping" | "share-open" | "invite"; value: string } | null {
  if (!origin || !PAY_ORIGINS.includes(origin)) return null;
  try { if (!url || !new URL(url).pathname.startsWith("/tab-lifeboat/")) return null; } catch { return null; }
  if (!m || typeof m !== "object" || Array.isArray(m)) return null;
  const o = m as Record<string, unknown>;
  if (o.type === "ping") return { type: "ping", value: "" };
  if (o.type === "share-open" && typeof o.link === "string" && o.link.length <= 60_003 && /^v1\.[A-Za-z0-9_-]+$/.test(o.link)) return { type: "share-open", value: o.link };
  if (o.type === "invite" && typeof o.code === "string" && /^[A-HJ-NP-Z2-9]{8}$/.test(o.code)) return { type: "invite", value: o.code };
  return null;
}
