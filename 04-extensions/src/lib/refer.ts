// v2.7: refer a friend (Akhil, 19 Dec 2026: "add refer a frnd kind of stuff"). Research: research/v27-share-referral-2026-12-19.md §5.
// Give and get, the Dropbox pattern: the friend gets 7 extra days of Pro once; the person who invited gets 1 month of Pro
// for each friend who buys Pro (credited 14 days after the payment, so a refund can't be gamed; at most 12 a year).
// Never for an install, a rating or a review: the Chrome Web Store bans "incentivized downloads, reviews and ratings".
// The invite code is derived from a random secret kept only here, so knowing a code is not enough to collect its reward.
import { INVITE_BASE, REF_RE } from "./share";

export const INVITE_DAYS = 7;
export const REWARD_DAYS = 30;
export const REWARD_CAP = 12;
export const REF_API = "https://kalpalabs.dpdns.org/tlb/api/ref";
const B32 = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

export function newSecret(): string {
  const b = crypto.getRandomValues(new Uint8Array(32));
  return btoa(String.fromCharCode(...b)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
export const SECRET_RE = /^[A-Za-z0-9_-]{43}$/;

/** Same rule as the server (00-hq/site/netlify/functions/_tlb/core.mjs refCode): SHA-256 of the secret's UTF-8 bytes,
 *  first 40 bits as 8 base32 characters, most significant bit first. */
export async function refCode(secret: string): Promise<string> {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(secret)));
  let out = "";
  for (let i = 0; i < 8; i++) { const bit = i * 5, byte = bit >> 3, off = bit & 7; out += B32[((((d[byte] ?? 0) << 8) | (d[byte + 1] ?? 0)) >> (11 - off)) & 31]; }
  return out;
}
/** A code someone typed: spaces and dashes out, upper case. Null if it can't be a code. */
export function cleanCode(s: unknown): string | null {
  const c = typeof s === "string" ? s.replace(/[\s-]/g, "").toUpperCase() : "";
  return REF_RE.test(c) ? c : null;
}
export const inviteUrl = (code: string) => `${INVITE_BASE}#${code}`;
export const inviteText = (code: string) =>
  `I use Tab Lifeboat to save all my tabs and tab groups in one click, and share them on WhatsApp. It's free. With my code ${code} you get ${INVITE_DAYS} extra days of Pro:`;

export type InviteResult = { ok: true; days: number; trialEnds: number } | { ok: false; error: "bad" | "own" | "used" | "pro" };
/** The friend's side, decided from what this browser knows: one invite per install, never your own code, not on paid Pro. */
export function applyInvite(code: unknown, st: { own: string | null; invitedBy: unknown; trialEnds: number | null; paid: boolean }, now = Date.now()): InviteResult {
  const c = cleanCode(code); if (!c) return { ok: false, error: "bad" };
  if (st.own && c === st.own) return { ok: false, error: "own" };
  if (typeof st.invitedBy === "string") return { ok: false, error: "used" };
  if (st.paid) return { ok: false, error: "pro" };
  return { ok: true, days: INVITE_DAYS, trialEnds: Math.max(now, st.trialEnds ?? now) + INVITE_DAYS * 864e5 };
}
export const INVITE_ERRORS: Record<string, string> = {
  bad: "That doesn't look like an invite code. It has 8 letters and numbers, like K7M2Q9XA.",
  own: "That's your own code. Send it to a friend instead.",
  used: "This browser has already used an invite code.",
  pro: "You already have Pro, so the invite isn't needed. Thank you!",
};
