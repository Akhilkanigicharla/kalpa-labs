// Signed Pro licence, checked on this computer with no server (PLAN.md §1, DEPTH.md "Pro licence key check").
// Hacker checklist (12 Dec 2026, "redeem it 100 times"): before this, Pro was a plain "plan: pro" flag in local storage
// that anyone could set. Now Pro needs a key signed by Kalpa Labs' private key; the extension holds only the PUBLIC key.
//
// Key format:  TLB1.<payload>.<signature>   (both base64url)
//   payload   = JSON {v:1, id, kind:"week"|"month"|"year"|"lifetime", iat, exp}   (exp = null for lifetime; times in ms UTC)
//   signature = ECDSA P-256 / SHA-256 over the bytes "TLB1.<payload>", raw r||s (64 bytes), as WebCrypto makes it.
// ECDSA P-256 rather than Ed25519: every Chromium and Firefox version we support has it in WebCrypto.
// Keys are made and signed with tools/licence.mjs; the private key never enters this repo or the extension.

// v2.0 (Akhil, 12 Dec 2026): Pro is sold weekly, monthly or lifetime. "year" keys stay valid (none sold yet, kept so
// a yearly plan can come back without a new extension).
export type LicenceKind = "week" | "month" | "year" | "lifetime";
export const KINDS: LicenceKind[] = ["week", "month", "year", "lifetime"];
export interface Licence { v: 1; id: string; kind: LicenceKind; iat: number; exp: number | null }
export type LicenceCheck = { ok: true; licence: Licence } | { ok: false; reason: "format" | "signature" | "expired" | "not-ready" };

export const PREFIX = "TLB1";
export const MAX_KEY = 1024;
/** A renewal comes a little late sometimes: Pro keeps working for 3 days after exp, on every plan. Dodo's India docs
 *  (read 17 Dec 2026, docs.dodopayments.com/features/payment-methods/india) say an Indian card or UPI renewal is debited
 *  48-51 hours after the renewal date, so the 2 days a weekly key had before v2.6 could lock out a paying buyer. */
export const GRACE_MS = 3 * 864e5;
export const graceFor = (_kind: LicenceKind) => GRACE_MS;

const b64urlToBytes = (s: string): Uint8Array | null => {
  if (!/^[A-Za-z0-9_-]+$/.test(s)) return null;
  try {
    const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4));
    return Uint8Array.from(bin, (c) => c.charCodeAt(0));
  } catch { return null; }
};

/** The public key as "<x>.<y>" (base64url P-256 coordinates), set at build time; null = licences not switched on yet. */
export function publicJwk(raw: string | undefined | null): JsonWebKey | null {
  const m = /^([A-Za-z0-9_-]{43})\.([A-Za-z0-9_-]{43})$/.exec((raw ?? "").trim());
  return m ? { kty: "EC", crv: "P-256", x: m[1], y: m[2], ext: true } : null;
}

/** Reads a key without trusting it (shape only). Spaces and line breaks from copy-paste are removed first. */
export function parseLicence(key: string): { signed: string; payload: Licence; sig: Uint8Array } | null {
  const k = String(key ?? "").replace(/\s+/g, "");
  if (k.length > MAX_KEY) return null;
  const parts = k.split(".");
  const [pre, body64, sig64] = parts;
  if (parts.length !== 3 || pre !== PREFIX || !body64 || !sig64) return null;
  const body = b64urlToBytes(body64), sig = b64urlToBytes(sig64);
  if (!body || !sig || sig.length !== 64) return null;
  let p: unknown;
  try { p = JSON.parse(new TextDecoder().decode(body)); } catch { return null; }
  const o = p as Record<string, unknown>;
  if (!o || typeof o !== "object" || o.v !== 1 || typeof o.id !== "string" || !/^[A-Za-z0-9_-]{4,64}$/.test(o.id)) return null;
  if (!KINDS.includes(o.kind as LicenceKind) || !Number.isSafeInteger(o.iat)) return null;
  if (o.kind === "lifetime" ? o.exp !== null : !Number.isSafeInteger(o.exp) || (o.exp as number) <= (o.iat as number)) return null;
  return { signed: `${pre}.${body64}`, payload: { v: 1, id: o.id as string, kind: o.kind as LicenceKind, iat: o.iat as number, exp: o.exp as number | null }, sig };
}

/** True Pro check: the signature must match the built-in public key, and a timed licence must not be past exp + grace. */
export async function verifyLicence(key: string, pub: JsonWebKey | null, now = Date.now(), subtle: SubtleCrypto = crypto.subtle): Promise<LicenceCheck> {
  if (!pub) return { ok: false, reason: "not-ready" };
  const p = parseLicence(key);
  if (!p) return { ok: false, reason: "format" };
  let good = false;
  try {
    const k = await subtle.importKey("jwk", pub, { name: "ECDSA", namedCurve: "P-256" }, false, ["verify"]);
    good = await subtle.verify({ name: "ECDSA", hash: "SHA-256" }, k, p.sig as BufferSource, new TextEncoder().encode(p.signed) as BufferSource);
  } catch { good = false; }
  if (!good) return { ok: false, reason: "signature" };
  if (p.payload.exp !== null && now > p.payload.exp + graceFor(p.payload.kind)) return { ok: false, reason: "expired" };
  return { ok: true, licence: p.payload };
}

export const LICENCE_TEXT: Record<Exclude<LicenceCheck, { ok: true }>["reason"], string> = {
  "not-ready": "Licence keys open when Pro goes on sale.",
  format: "That doesn't look like a Tab Lifeboat key. Paste the whole key from your receipt email (it starts with TLB1.).",
  signature: "This key isn't valid. Check you pasted all of it, or reply to your receipt email and we'll help.",
  expired: "This key has run out. Renew Pro to keep it going; everything you saved stays here.",
};
