// Tab Lifeboat Pro licence server (v2.6). Built and tested in test mode before any real sale (Akhil, 17 Dec 2026:
// "Prepare it for production … did you check that payment gateway integration double check everything").
// Payment provider: Dodo Payments (Merchant of Record). Facts used here, each read on Dodo's docs on 17 Dec 2026
// (04-extensions/research/v26-payments-2026-12-17.md): Standard Webhooks signatures; checkout sessions with metadata
// and a return_url that gets status, payment_id / subscription_id and email; weekly billing; Indian renewals debited
// 48-51 hours after the renewal date. Anything the docs did not show (for example where the buyer's email sits in a
// payload) is read defensively and listed in RELEASE-CHECKLIST.md as "confirm with the first test webhook".
//
// What it does:
//   GET  /tlb/buy?bill=month|year|lifetime   makes a Dodo checkout session and sends the buyer to it
//   POST /tlb/api/webhook                     checks Dodo's signature, records the purchase, signs a TLB1 licence key
//   GET  /tlb/api/key?payment_id|subscription_id&email   the thank-you page fetches the key (email must match)
//   POST /tlb/api/refresh {key}               the extension swaps a key for the newest one (renewals), or learns it was refunded;
//                                             {dodoKey} swaps the licence key Dodo emailed for our signed key
// The extension checks every key offline with the public key; this server only signs. No card data ever reaches it.

import { createHash } from "node:crypto";

export const DAY = 864e5;
export const KINDS = ["month", "year", "lifetime"];   // 22 Dec 2026: weekly dropped, yearly added ($4 a month / $19 a year / $36 lifetime)
export const CURS = ["usd", "eur", "inr"];
const ID_RE = /^[A-Za-z0-9_-]{4,64}$/;
const enc = new TextEncoder();
const b64u = (b) => Buffer.from(b).toString("base64url");

/** Settings come only from the host's environment (set by Akhil). Missing ones are named, never guessed. */
export function settings(env) {
  const live = env.DODO_ENV === "live";
  const s = {
    live, api: live ? "https://live.dodopayments.com" : "https://test.dodopayments.com",
    apiKey: env.DODO_API_KEY || "", webhookSecret: env.DODO_WEBHOOK_SECRET || "",
    // One Dodo product per plan and currency, so the price the extension shows (₹99, €1.99, $1.99) is the price charged.
    products: Object.fromEntries(KINDS.map((k) => [k, Object.fromEntries(CURS.map((c) => [c, env[`TLB_PRODUCT_${k.toUpperCase()}${c === "usd" ? "" : `_${c.toUpperCase()}`}`] || ""]))])),
    extIds: (env.TLB_EXTENSION_IDS || "kkdmhgljkdoclnifiegbiaklgjmnbfcc").split(",").map((x) => x.trim()).filter((x) => /^[a-p]{32}$/.test(x)),
    privJwk: env.TLB_LICENCE_PRIVATE_JWK || "", pubLine: env.TLB_LICENCE_PUBLIC_KEY || "",
    site: (env.TLB_SITE || "https://kalpalabs.dpdns.org").replace(/\/+$/, ""),
  };
  const need = { DODO_API_KEY: s.apiKey, DODO_WEBHOOK_SECRET: s.webhookSecret, TLB_LICENCE_PRIVATE_JWK: s.privJwk, TLB_LICENCE_PUBLIC_KEY: s.pubLine };
  for (const k of KINDS) for (const c of CURS) need[`TLB_PRODUCT_${k.toUpperCase()}${c === "usd" ? "" : `_${c.toUpperCase()}`}`] = s.products[k][c];
  s.missing = Object.entries(need).filter(([, v]) => !v).map(([k]) => k);
  // A setting that is there but broken is named too, so the functions answer 503 and never crash mid-payment.
  if (s.privJwk) { try { const j = JSON.parse(s.privJwk); if (j.kty !== "EC" || j.crv !== "P-256" || !j.d || j.x !== s.pubLine.split(".")[0]) throw 0; } catch { s.missing.push("TLB_LICENCE_PRIVATE_JWK (not a P-256 key matching TLB_LICENCE_PUBLIC_KEY)"); } }
  return s;
}

// ---- Standard Webhooks (standardwebhooks.com; Dodo docs developer-resources/webhooks)
export const TOLERANCE_S = 300;
export async function verifyWebhook(secret, headers, body, now = Date.now()) {
  const id = headers.get("webhook-id"), ts = headers.get("webhook-timestamp"), sigs = headers.get("webhook-signature");
  if (!secret || !id || !ts || !sigs || !/^\d{1,12}$/.test(ts)) return false;
  if (Math.abs(now / 1000 - Number(ts)) > TOLERANCE_S) return false;   // replayed or badly delayed
  let raw;
  try { raw = Buffer.from(secret.replace(/^whsec_/, ""), "base64"); } catch { return false; }
  if (!raw.length) return false;
  const key = await crypto.subtle.importKey("raw", raw, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const want = Buffer.from(await crypto.subtle.sign("HMAC", key, enc.encode(`${id}.${ts}.${body}`)));
  for (const part of sigs.split(" ")) {
    const [v, sig] = part.split(",");
    if (v !== "v1" || !sig) continue;
    const got = Buffer.from(sig, "base64");
    if (got.length === want.length && (await import("node:crypto")).timingSafeEqual(got, want)) return true;
  }
  return false;
}

// ---- TLB1 keys: the same format the extension checks (04-extensions/src/lib/licence.ts, tools/licence.mjs)
export async function signKey(privJwk, { id, kind, exp, now = Date.now() }) {
  if (!ID_RE.test(id ?? "")) throw new Error("bad licence id");
  if (!KINDS.includes(kind)) throw new Error("bad kind");
  const payload = { v: 1, id, kind, iat: now, exp: kind === "lifetime" ? null : exp };
  if (payload.exp !== null && !Number.isFinite(payload.exp)) throw new Error("timed key needs exp");
  const signed = `TLB1.${b64u(JSON.stringify(payload))}`;
  const k = await crypto.subtle.importKey("jwk", typeof privJwk === "string" ? JSON.parse(privJwk) : privJwk, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  return `${signed}.${b64u(await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, k, enc.encode(signed)))}`;
}
/** The payload of a key this server signed, or null (bad format or signature). Expiry is not checked here. */
export async function readKey(pubLine, key) {
  if (typeof key !== "string" || key.length > 1024) return null;
  const m = /^TLB1\.([A-Za-z0-9_-]+)\.([A-Za-z0-9_-]+)$/.exec(key.trim()); if (!m) return null;
  const [x, y] = String(pubLine).split("."); if (!x || !y) return null;
  let p; try { p = JSON.parse(Buffer.from(m[1], "base64url").toString("utf8")); } catch { return null; }
  if (!p || p.v !== 1 || !ID_RE.test(p.id ?? "")) return null;
  const k = await crypto.subtle.importKey("jwk", { kty: "EC", crv: "P-256", x, y, ext: true }, { name: "ECDSA", namedCurve: "P-256" }, false, ["verify"]);
  const ok = await crypto.subtle.verify({ name: "ECDSA", hash: "SHA-256" }, k, Buffer.from(m[2], "base64url"), enc.encode(`TLB1.${m[1]}`));
  return ok ? p : null;
}

// ---- reading Dodo payloads defensively (field names from the docs and the SDK models; confirmed by test webhooks)
const str = (v) => (typeof v === "string" && v.length <= 200 ? v : "");
export const emailOf = (d) => str(d?.customer?.email || d?.email || d?.customer_email).toLowerCase();
const productOf = (d) => str(d?.product_id || d?.product_cart?.[0]?.product_id);
/** Which plan a payload is for, by our own product ids only (metadata can be set by a buyer, so it never decides). */
export function kindOf(s, d) {
  const p = productOf(d); if (!p) return null;
  for (const k of KINDS) if (CURS.some((c) => s.products[k][c] === p)) return k;
  return null;
}
const when = (v) => { const t = typeof v === "number" ? (v < 1e12 ? v * 1000 : v) : Date.parse(v ?? ""); return Number.isFinite(t) ? t : null; };

/** One webhook event -> the records it changes. store: { get(k) -> object|null, set(k, object) }. */
export async function handleEvent(s, store, ev, now = Date.now(), dodo = null) {
  const type = str(ev?.type), d = ev?.data ?? {};
  const kind = kindOf(s, d);
  let email = emailOf(d);
  if (!email && dodo && (d.payment_id || d.subscription_id) && /^(payment\.succeeded|subscription\.(active|renewed))$/.test(type)) email = await dodo.email(d).catch(() => "");   // payload had no email: ask Dodo
  const payId = str(d.payment_id), subId = str(d.subscription_id);
  const save = async (rec) => { rec.updatedAt = now; await store.set(`lic:${rec.id}`, rec); return rec; };
  const mint = async (rec) => { rec.key = await signKey(s.privJwk, { id: rec.id, kind: rec.kind, exp: rec.exp, now }); return rec; };
  const byPay = async (id) => { const ix = id && (await store.get(`pay:${id}`)); return ix?.lic ? store.get(`lic:${ix.lic}`) : null; };
  const refunded = async (id) => !!(id && (await store.get(`rev:${id}`)));   // a refund or lost dispute that arrived first
  const remember = async (rec) => { if (!rec.email) return; const k = `em:${await sha256(rec.email)}`; const l = (await store.get(k))?.lics ?? []; if (!l.includes(rec.id)) await store.set(k, { lics: [...l, rec.id].slice(-20) }); };

  switch (type) {
    case "payment.processing": case "payment.failed": case "payment.cancelled": {
      if (!payId || !(kind || subId || d?.metadata?.app === "tab-lifeboat")) return { ignored: true };   // only shows a state, never unlocks
      const prev = await store.get(`pay:${payId}`);
      if (prev?.lic) return { ok: true };   // already paid: a late failure for a retried attempt changes nothing
      await store.set(`pay:${payId}`, { state: type.slice(8), email, at: now }); return { ok: true, state: type.slice(8) };
    }
    case "payment.succeeded": {
      if (!payId) return { ignored: true };
      if (subId) {   // a subscription's payment (its payload may carry no product id): the key comes with subscription.active / renewed
        await store.set(`pay:${payId}`, { lic: subId, state: "paid", email, at: now }); await store.set(`sub:${subId}`, { lic: subId });
        const rec = await store.get(`lic:${subId}`);
        if (rec && (await refunded(payId))) { rec.status = "revoked"; await save(rec); }
        return { ok: true };
      }
      if (kind !== "lifetime") return { ignored: true };
      const old = await store.get(`lic:${payId}`);
      if (old?.status === "revoked") return { ok: true, note: "refunded before" };
      const rec = old?.key ? old : await mint({ id: payId, kind: "lifetime", exp: null, status: "active", email, pay: payId, createdAt: now });
      if (await refunded(payId)) rec.status = "revoked";
      await save(rec); await store.set(`pay:${payId}`, { lic: payId, state: "paid", email, at: now }); await remember(rec);
      if (!old?.key && rec.status === "active") await creditRef(store, d?.metadata?.ref, payId, now);   // first time this licence is minted
      // Upgrade (case 12): a lifetime buyer's weekly or monthly plan stops renewing. Asked of Dodo; the result is logged.
      const stopped = [];
      if (dodo && rec.status === "active" && rec.email) for (const id of (await store.get(`em:${await sha256(rec.email)}`))?.lics ?? []) {
        const other = await store.get(`lic:${id}`);
        if (other?.sub && other.status === "active" && (await dodo.stopRenewal(other.sub).catch(() => false))) { other.status = "cancelled"; other.upgradedTo = payId; await save(other); stopped.push(id); }
      }
      return { ok: true, licence: payId, stopped };
    }
    case "subscription.active": case "subscription.renewed": case "subscription.plan_changed": case "subscription.updated": {
      if (!subId || !kind || kind === "lifetime") return { ignored: true };
      if (type === "subscription.updated" && d.status && d.status !== "active") return { ok: true };
      const exp = when(d.next_billing_date) ?? when(d.expires_at);
      if (!exp) return { error: "no next_billing_date" };
      const old = await store.get(`lic:${subId}`);
      if (old?.status === "revoked") return { ok: true, note: "refunded before" };
      if (old?.key && old.exp >= exp && old.kind === kind && old.status === "active") return { ok: true, note: "already current" };   // out of order or repeated
      const rec = await mint({ ...(old ?? { createdAt: now }), id: subId, kind, exp: Math.max(exp, old?.exp ?? 0), status: "active", email: email || old?.email || "", sub: subId });
      if (payId && (await refunded(payId))) rec.status = "revoked";
      await save(rec); await store.set(`sub:${subId}`, { lic: subId }); await remember(rec);
      if (payId) await store.set(`pay:${payId}`, { lic: subId, state: "paid", email: rec.email, at: now });
      if (!old && rec.status === "active" && (type === "subscription.active" || type === "subscription.renewed")) await creditRef(store, d?.metadata?.ref, subId, now);   // first paid period only
      return { ok: true, licence: subId, exp: rec.exp };
    }
    case "subscription.on_hold": case "subscription.failed": case "subscription.past_due": case "subscription.cancelled": case "subscription.expired": {
      const old = subId && (await store.get(`lic:${subId}`)); if (!old) return { ignored: true };
      if (old.status !== "revoked") old.status = { "subscription.cancelled": "cancelled", "subscription.expired": "ended" }[type] ?? "on_hold";
      await save(old); return { ok: true, status: old.status };   // no new key; the current one runs to its end plus 3 days
    }
    case "license_key.created": case "entitlement_grant.created": case "entitlement_grant.delivered": {
      // Dodo emails the buyer its own licence key (and its portal shows it again later). We link that key to the
      // purchase, so pasting it into Tab Lifeboat gets our signed key even if the thank-you page never opened (case 2, 17).
      const k = dodoKeyOf(d); if (!k || (!payId && !subId)) return { ignored: true };
      await store.set(`dk:${await sha256(k)}`, { pay: payId || null, sub: subId || null, at: now }); return { ok: true };
    }
    case "refund.succeeded": case "dispute.lost": {
      if (!payId) return { ignored: true };
      await store.set(`rev:${payId}`, { type, at: now });   // kept even if the payment event comes later (events can arrive out of order)
      const rec = await byPay(payId); if (!rec) return { ok: true, note: "refund recorded before its payment" };
      rec.status = "revoked"; rec.revokedFor = type; await save(rec); return { ok: true, revoked: rec.id };
    }
    default: return { ignored: true };
  }
}

const DODO_KEY_RE = /^[A-Za-z0-9][A-Za-z0-9_-]{7,99}$/;
export const dodoKeyOf = (d) => { const k = [d?.key, d?.license_key?.key, d?.license_key, d?.license_key_value].find((v) => typeof v === "string"); return k && DODO_KEY_RE.test(k.trim()) ? k.trim() : ""; };
export const sha256 = async (t) => Buffer.from(await crypto.subtle.digest("SHA-256", enc.encode(t))).toString("hex");
/** A buyer pastes the licence key Dodo emailed them into Tab Lifeboat: give back our signed key for that purchase. */
export async function redeem(store, dodoKey) {
  const k = typeof dodoKey === "string" ? dodoKey.trim() : "";
  if (!DODO_KEY_RE.test(k)) return { state: "bad-key" };
  const ix = await store.get(`dk:${await sha256(k)}`); if (!ix) return { state: "waiting" };
  const lic = ix.sub || (ix.pay && (await store.get(`pay:${ix.pay}`))?.lic); if (!lic) return { state: "waiting" };
  const rec = await store.get(`lic:${lic}`); if (!rec) return { state: "waiting" };
  if (rec.status === "revoked") return { state: "refunded" };
  return { state: "ready", key: rec.key, kind: rec.kind, exp: rec.exp };
}
/** The thank-you page asks for its key with what Dodo put on the return_url. */
export async function lookup(store, { paymentId, subscriptionId, email }, now = Date.now()) {
  void now;
  const want = String(email || "").toLowerCase().trim();
  // Nothing is said about a purchase (not even that it exists) unless the buyer's email matches it; until the webhook
  // has arrived the answer is "waiting" for every id, so ids can't be probed.
  const ix = (subscriptionId && ID_RE.test(subscriptionId) && (await store.get(`sub:${subscriptionId}`))) || (paymentId && ID_RE.test(paymentId) && (await store.get(`pay:${paymentId}`))) || null;
  if (!ix || !want) return { state: "waiting" };
  const rec = ix.lic ? await store.get(`lic:${ix.lic}`) : null;
  const known = rec?.email || ix.email || "";
  if (!known || known !== want) return { state: "waiting" };
  if (!rec) return { state: ix.state === "paid" ? "paid" : ix.state || "waiting" };   // processing, failed, cancelled, or paid with the key on its way
  if (rec.status === "revoked") return { state: "refunded" };
  return { state: "ready", key: rec.key, kind: rec.kind, exp: rec.exp };
}

/** The extension sends the key it has; it gets the newest key for that licence, or hears it was refunded. */
export async function refresh(s, store, key) {
  const p = await readKey(s.pubLine, key); if (!p) return { state: "bad-key" };
  const rec = await store.get(`lic:${p.id}`); if (!rec) return { state: "unknown" };   // keys signed by hand keep working
  if (rec.status === "revoked") return { state: "revoked" };
  if (rec.key && rec.key !== key && (rec.exp === null || (p.exp !== null && rec.exp > p.exp))) return { state: "newer", key: rec.key, exp: rec.exp };
  return { state: "current", status: rec.status };
}

// ---- Refer a friend (2.7, spec 00 SHARE-SPEC-2.7.md). The referrer is known only by a code made from a secret that lives
// in their extension; the friend's checkout carries that code as metadata.ref. A credit is recorded once per new paid
// licence, held 14 days (refund window), and turned into 30 days of Pro per credit, at most 12 a rolling year.
// Installs, ratings and reviews are never rewarded (Chrome Web Store policy).
export const REF_RE = /^[A-HJ-NP-Z2-9]{8}$/;
export const REF_SECRET_RE = /^[A-Za-z0-9_-]{43}$/;
const B32 = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
export const REF_HOLD = 14 * DAY, REF_DAYS = 30 * DAY, REF_CAP = 12, YEAR = 365 * DAY;
/** Invite code: first 8 chars of base32 (alphabet above, 5 bits per char, most significant bit first) of SHA-256 of the
 *  secret string's UTF-8 bytes. The extension makes the same code from the same secret. */
export function refCode(secret) {
  const d = createHash("sha256").update(String(secret), "utf8").digest();
  let out = "";
  for (let i = 0; i < 8; i++) {
    const bit = i * 5, byte = bit >> 3, off = bit & 7;
    const two = (d[byte] << 8) | d[byte + 1];   // 40 bits used of 256, so byte + 1 always exists
    out += B32[(two >> (11 - off)) & 31];
  }
  return out;
}
async function creditRef(store, ref, lic, now) {
  if (typeof ref !== "string" || !REF_RE.test(ref)) return;
  const k = `ref:${ref}`, r = (await store.get(k)) ?? { credits: [] };
  if (r.credits.some((c) => c.lic === lic)) return;   // one credit per licence, however many events arrive
  r.credits.push({ lic, at: now }); r.credits = r.credits.slice(-200);
  await store.set(k, r);
}
/** POST /tlb/api/ref: the referrer's extension sends its secret; credits older than 14 days whose licence was not
 *  refunded become 30 days each on the referrer's own reward licence "ref-<CODE>" (refresh keeps working for it). */
export async function claimRefs(s, store, secret, now = Date.now()) {
  if (typeof secret !== "string" || !REF_SECRET_RE.test(secret)) return { state: "bad" };
  const code = refCode(secret), k = `ref:${code}`, r = (await store.get(k)) ?? { credits: [] };
  const live = [];
  for (const c of r.credits) {
    if (c.claimed) continue;
    const lic = await store.get(`lic:${c.lic}`);
    if (!lic || lic.status === "revoked") continue;   // refunded or disputed: never pays out
    live.push(c);
  }
  const used = r.credits.filter((c) => c.claimed && now - c.claimed < YEAR).length;
  const ready = live.filter((c) => now - c.at >= REF_HOLD).slice(0, Math.max(0, REF_CAP - used));
  const pending = live.length - ready.length;
  if (!ready.length) return { state: "none", pending };
  const id = `ref-${code}`, old = await store.get(`lic:${id}`);
  const exp = Math.max(now, old?.exp ?? 0) + REF_DAYS * ready.length;
  const key = await signKey(s.privJwk, { id, kind: "month", exp, now });
  await store.set(`lic:${id}`, { ...(old ?? { createdAt: now }), id, kind: "month", exp, status: "active", key, ref: code, updatedAt: now });
  for (const c of ready) c.claimed = now;
  await store.set(k, r);
  return { state: "ready", key, exp, added: ready.length, pending };
}

/** Body of a Dodo checkout session for one plan. The buyer's details are typed on Dodo's page, never here. */
export function checkoutBody(s, bill, cur = "usd", ref = "") {
  const metadata = { app: "tab-lifeboat", bill, cur };
  if (typeof ref === "string" && REF_RE.test(ref)) metadata.ref = ref;   // a friend's invite code (2.7); anything else is left out
  return { product_cart: [{ product_id: s.products[bill][CURS.includes(cur) ? cur : "usd"], quantity: 1 }], return_url: `${s.site}/tab-lifeboat/thanks/`, metadata };
}
/** The two Dodo calls the webhook may need (injected, so tests fake them). Field and route names from Dodo's API
 *  reference (GET /payments/{id}, GET /subscriptions/{id}, PATCH /subscriptions/{id}); confirmed in test mode. */
export function dodoApi(s, fetchFn = fetch) {
  const call = (path, init = {}) => fetchFn(`${s.api}${path}`, { ...init, headers: { authorization: `Bearer ${s.apiKey}`, "content-type": "application/json" }, signal: AbortSignal.timeout(8000) });
  return {
    email: async (d) => { const r = await call(d.subscription_id ? `/subscriptions/${encodeURIComponent(d.subscription_id)}` : `/payments/${encodeURIComponent(d.payment_id)}`); return r.ok ? emailOf(await r.json()) : ""; },
    stopRenewal: async (subId) => (await call(`/subscriptions/${encodeURIComponent(subId)}`, { method: "PATCH", body: JSON.stringify({ cancel_at_next_billing_date: true }) })).ok,
  };
}
/** One log line per event, with no email or key in it (Netlify keeps function logs; errors there are what the alert watches). */
export const logLine = (what, fields) => console.log(JSON.stringify({ app: "tlb", what, ...fields }));
export const okCheckoutUrl = (u) => { try { const x = new URL(u); return x.protocol === "https:" && (x.hostname === "dodopayments.com" || x.hostname.endsWith(".dodopayments.com")); } catch { return false; } };

// ---- small helpers shared by the four functions
const hits = new Map();
export function limited(ip, bucket, max, now = Date.now()) {
  const k = `${bucket}:${ip || "?"}`, t = (hits.get(k) || []).filter((x) => now - x < 60_000);
  t.push(now); hits.set(k, t); if (hits.size > 5000) hits.clear();
  return t.length > max;
}
export const json = (obj, status = 200, extra = {}) => new Response(JSON.stringify(obj), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...extra } });
/** CORS for the extension's own pages only (chrome-extension:// and the like), never for other websites. */
export const extCors = (origin, ids = ["kkdmhgljkdoclnifiegbiaklgjmnbfcc"]) => (ids.some((id) => origin === `chrome-extension://${id}`) ? { "access-control-allow-origin": origin, "access-control-allow-methods": "POST, OPTIONS", "access-control-allow-headers": "content-type", vary: "origin" } : { vary: "origin" });
/** Netlify Blobs store wrapper (the site already uses @netlify/blobs for the chat limiter). */
export async function blobStore() {
  const { getStore } = await import("@netlify/blobs");
  const st = getStore({ name: "tlb-licences", consistency: "strong" });
  return {
    get: (k) => st.get(k, { type: "json" }), set: (k, v) => st.setJSON(k, v),
    // Conditional write (Netlify Blobs onlyIfNew): two copies of the same webhook can't both pass.
    claim: async (k, v) => { const r = await st.setJSON(k, v, { onlyIfNew: true }); return r?.modified !== false; },
    del: (k) => st.delete(k),
  };
}
