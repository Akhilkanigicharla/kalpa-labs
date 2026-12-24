import { netFetch } from "./net";
// Pro: what it unlocks, what it costs, and how a payment becomes Pro in this browser.
// Payments (Akhil, 18 Dec 2026): Razorpay for buyers in India, PayPal for buyers abroad, through Kalpa's existing app checkout
// (00-hq/site/netlify/functions/_apps: /apps/pay/<item>/, /apps/api/restore, /apps/api/unlock). The server signs an unlock
// with a secret only it holds; the extension keeps the unlock and asks the server to confirm it. The server only ever sees
// a payment id and that unlock: never a chat.
// SWITCHED OFF: PAYMENTS_ON is false until Akhil says "go" (root CLAUDE.md rule 9). While off, Pro buttons say when it opens
// and take no money; every free feature works fully.

export const PAYMENTS_ON = false;
export const SITE = "https://kalpalabs.dpdns.org";
export const UNLOCKS = "chatvault";

export interface Offer { item: string; label: string; price: string; per: string; region: "in" | "intl"; note: string }
/** Prices: India ₹199 a month or ₹1,499 a year; abroad $9.99 once (Akhil said yes 22 Dec 2026). Must match 00-hq/site/netlify/functions/_apps/catalog.json. */
export const OFFERS: Offer[] = [
  { item: "chatvault-month-in", label: "Monthly", price: "₹199", per: "a month", region: "in", note: "UPI, cards and netbanking (Razorpay)" },
  { item: "chatvault-year-in", label: "Yearly", price: "₹1,499", per: "a year", region: "in", note: "About 2 months free" },
  { item: "chatvault-life-intl", label: "For life", price: "$9.99", per: "once", region: "intl", note: "One payment, Pro never ends. Cards and PayPal (PayPal)" },
];
export const payUrl = (item: string) => `${SITE}/apps/pay/${encodeURIComponent(item)}/`;

/** Free limits. Saving, searching and single-chat exports are never limited. */
export const FREE = { folders: 5, prompts: 10, snippets: 10 } as const;
export const PRO_LINES = [
  "Unlimited folders and prompts",
  "Code snippet library: every code block from every chat",
  "Smart tags suggested from your own chats",
  "Export everything for Obsidian or Notion as one zip",
  "Backups locked with your own passphrase",
] as const;

export interface Unlock { item: string; pid: string; exp: number; sig: string }
export interface ProRecord { unlock: Unlock; checkedAt: number; ok: boolean }
export type ProState = { pro: boolean; endsAt: number | null; reason: "none" | "active" | "ended" | "check-due" };

const DAY = 864e5;
/** Offline grace: a confirmed unlock keeps working for 7 days without reaching the server (travel, bad network). */
export const OFFLINE_DAYS = 7;
export const RECHECK_MS = DAY;

export function validUnlockShape(u: unknown): u is Unlock {
  const o = u as Record<string, unknown>;
  return !!o && typeof o === "object" && o.item === UNLOCKS && typeof o.pid === "string" && /^(pay|pp)_[A-Za-z0-9_-]{6,64}$/.test(o.pid)
    && Number.isSafeInteger(o.exp) && (o.exp as number) >= 0 && typeof o.sig === "string" && /^[a-f0-9]{64}$/.test(o.sig);
}

/** Where Pro stands now, from the stored record alone (no network). */
export function proState(r: ProRecord | null | undefined, now = Date.now()): ProState {
  if (!r || !validUnlockShape(r.unlock) || !r.ok) return { pro: false, endsAt: null, reason: "none" };
  const endsAt = r.unlock.exp === 0 ? null : r.unlock.exp;   // exp 0: a one-time payment, Pro never ends
  if (endsAt !== null && now >= endsAt) return { pro: false, endsAt, reason: "ended" };
  if (now - r.checkedAt > OFFLINE_DAYS * DAY) return { pro: false, endsAt, reason: "check-due" };
  return { pro: true, endsAt, reason: "active" };
}
export const needsCheck = (r: ProRecord | null | undefined, now = Date.now()) => !!r && validUnlockShape(r.unlock) && now - r.checkedAt > RECHECK_MS;

type Fetch = typeof fetch;
/** Licence checks go through netFetch so they show on the Privacy proof screen. */
const licenceFetch: Fetch = (u, i) => netFetch(String(u), { ...(i ?? {}), purpose: "Check your Pro licence (sends the payment ID only)" });
const post = (f: Fetch, path: string, body: unknown) => f(`${SITE}${path}`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), signal: AbortSignal.timeout(10000) });

/** "I paid": swaps a payment id (pay_… from the Razorpay email, pp_… shown after PayPal) for the signed unlock. */
export async function restoreFromPayment(paymentId: string, f: Fetch = licenceFetch, now = Date.now()): Promise<{ ok: true; record: ProRecord } | { ok: false; message: string }> {
  const pid = paymentId.trim();
  if (!/^(pay|pp)_[A-Za-z0-9_-]{6,64}$/.test(pid)) return { ok: false, message: "A payment ID starts with pay_ (in your Razorpay email) or pp_ (shown after a PayPal payment)." };
  if (!PAYMENTS_ON) return { ok: false, message: "Pro isn't on sale yet. Everything free keeps working." };
  let r: Response;
  try { r = await post(f, "/apps/api/restore", { payment_id: pid, unlocks: UNLOCKS }); } catch { return { ok: false, message: "Couldn't reach Kalpa Labs just now. Your vault is safe. Try again in a minute." }; }
  const j = await r.json().catch(() => ({})) as { unlock?: unknown; error?: string; message?: string };
  if (!r.ok || !validUnlockShape(j.unlock)) return { ok: false, message: j.error || j.message || "That payment couldn't be confirmed. Write to hustlerlobo29@gmail.com with your payment ID." };
  return { ok: true, record: { unlock: j.unlock, checkedAt: now, ok: true } };
}

/** Daily: asks the server whether the stored unlock is still good (refunds end it). Unreachable server = keep it (grace). */
export async function recheck(rec: ProRecord, f: Fetch = licenceFetch, now = Date.now()): Promise<ProRecord> {
  if (!PAYMENTS_ON) return rec;
  try {
    const r = await post(f, "/apps/api/unlock", { unlock: rec.unlock });
    if (r.status >= 500 || r.status === 429) return rec;
    const j = await r.json().catch(() => ({})) as { ok?: boolean };
    return { ...rec, ok: j.ok === true, checkedAt: now };
  } catch { return rec; }
}
