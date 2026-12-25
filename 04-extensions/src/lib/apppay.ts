// v2.9 (24 Dec 2026): Tab Lifeboat Pro through Kalpa's own app checkout (Akhil, 18 Dec: Razorpay for India, PayPal
// abroad; 24 Dec: "tablifeboat has no payment gateway"). Same server as SearchMyAIChats and Kalpa QR:
// 00-hq/site/netlify/functions/_apps (/apps/pay/<item>/, /apps/api/restore, /apps/api/unlock). The server signs an unlock
// with a secret only it holds; the extension keeps it and asks the server to confirm it once a day (refunds end Pro).
// Only the payment ID and that unlock are ever sent: never a tab, a title or an address.
import type { LicenceKind } from "./licence";
import type { ProState } from "./pay";

export const SITE = "https://kalpalabs.dpdns.org";
/** Timed plans and lifetime use two unlock names: the server checks that a timed unlock has an end date. */
export const UNLOCK_TIMED = "tab-lifeboat", UNLOCK_LIFE = "tab-lifeboat-life";
export type Bill = "month" | "year" | "lifetime";
/** Catalog items (00-hq/site/netlify/functions/_apps/catalog.json): rupees by Razorpay; dollars by PayPal; euros by PayPal,
 *  or Dodo from the EU/UK (VAT). The currency the Pro card shows is the currency charged. */
export type Cur = "inr" | "eur" | "usd";
export const itemFor = (bill: Bill, cur: Cur) => `tlb-${bill}-${cur === "inr" ? "in" : cur === "eur" ? "eu" : "intl"}`;
export const payUrl = (bill: Bill, cur: Cur) => `${SITE}/apps/pay/${itemFor(bill, cur)}/`;

export interface Unlock { item: string; pid: string; exp: number; sig: string }
export interface AppPro { unlock: Unlock; checkedAt: number; ok: boolean; kind: LicenceKind }
const DAY = 864e5;
/** A confirmed unlock keeps working for 7 days without reaching the server (travel, bad network). */
export const OFFLINE_DAYS = 7;
export const PID_RE = /^(pay|pp|dd)_[A-Za-z0-9_-]{6,64}$/;

export function validUnlock(u: unknown): u is Unlock {
  const o = u as Record<string, unknown>;
  return !!o && typeof o === "object" && (o.item === UNLOCK_TIMED || o.item === UNLOCK_LIFE) && typeof o.pid === "string" && PID_RE.test(o.pid)
    && Number.isSafeInteger(o.exp) && (o.exp as number) >= 0 && (o.item === UNLOCK_LIFE ? o.exp === 0 : (o.exp as number) > 0)
    && typeof o.sig === "string" && /^[a-f0-9]{64}$/.test(o.sig);
}
/** Which plan an unlock is: lifetime, or a year/month by how long it runs from the check that stored it. */
export function kindOf(u: Unlock, now = Date.now()): LicenceKind { return u.item === UNLOCK_LIFE ? "lifetime" : u.exp - now > 40 * DAY ? "year" : "month"; }

/** True while the stored app-checkout Pro is good: signed, not ended, checked within OFFLINE_DAYS. */
export function appOk(r: AppPro | null | undefined, now = Date.now()): boolean {
  if (!r || !r.ok || !validUnlock(r.unlock)) return false;
  if (r.unlock.exp && now >= r.unlock.exp) return false;
  return now - r.checkedAt <= OFFLINE_DAYS * DAY;
}
/** Where app-checkout Pro stands, in the shape the settings page already draws (lib/pay.ts ProState). Null = none stored. */
export function appState(r: AppPro | null | undefined, now = Date.now()): (ProState & { app: true }) | null {
  if (!r || !validUnlock(r.unlock)) return null;
  if (r.unlock.item === UNLOCK_LIFE) return r.ok ? { phase: "lifetime", kind: "lifetime", endsAt: null, graceUntil: null, app: true } : null;
  const ends = r.unlock.exp;
  const phase = !r.ok || now >= ends ? "ended" : ends - now <= 3 * DAY ? "soon" : "active";
  return { phase, kind: r.kind, endsAt: ends, graceUntil: null, app: true };
}

type Fetch = typeof fetch;
const post = (f: Fetch, path: string, body: unknown) => f(`${SITE}${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), credentials: "omit", cache: "no-store", signal: AbortSignal.timeout(10000) });

/** "I paid": swaps a payment ID (pay_… in the Razorpay email, pp_… or dd_… shown after paying abroad) for the signed unlock. */
export async function restore(paymentId: string, f: Fetch = fetch, now = Date.now()): Promise<{ ok: true; record: AppPro } | { ok: false; message: string }> {
  const pid = paymentId.trim();
  if (!PID_RE.test(pid)) return { ok: false, message: "A payment ID starts with pay_, pp_ or dd_. You'll find it in your payment receipt." };
  for (const unlocks of [UNLOCK_TIMED, UNLOCK_LIFE]) {
    let r: Response;
    try { r = await post(f, "/apps/api/restore", { payment_id: pid, unlocks }); } catch { return { ok: false, message: "Couldn't reach Kalpa Labs just now. Nothing you saved is affected. Try again in a minute." }; }
    const j = (await r.json().catch(() => ({}))) as { unlock?: unknown; error?: string };
    if (r.ok && validUnlock(j.unlock)) return { ok: true, record: { unlock: j.unlock, checkedAt: now, ok: true, kind: kindOf(j.unlock, now) } };
    if (r.status !== 409) return { ok: false, message: j.error || "Couldn't check that payment just now. Try again in a minute." };   // 409: paid for the other plan type, try it
  }
  return { ok: false, message: "That payment isn't a Tab Lifeboat Pro payment we can find. Write to hustlerlobo29@gmail.com with your payment ID." };
}

/** Daily: is the stored unlock still good (a refund ends it)? An unreachable server keeps the record as it is. */
export async function recheck(r: AppPro, f: Fetch = fetch, now = Date.now()): Promise<AppPro> {
  try {
    const res = await post(f, "/apps/api/unlock", { unlock: r.unlock });
    if (res.status >= 500 || res.status === 429) return r;
    const j = (await res.json().catch(() => ({}))) as { ok?: boolean };
    return { ...r, ok: j.ok === true, checkedAt: now };
  } catch { return r; }
}
