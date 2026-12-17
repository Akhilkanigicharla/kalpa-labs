// Tab Lifeboat Pro licence server (v2.6). Built and tested in test mode before any real sale (Akhil, 17 Dec 2026:
// "Prepare it for production … did you check that payment gateway integration double check everything").
// Payment provider: Dodo Payments (Merchant of Record). Facts used here, each read on Dodo's docs on 17 Dec 2026
// (04-extensions/research/v26-payments-2026-12-17.md): Standard Webhooks signatures; checkout sessions with metadata
// and a return_url that gets status, payment_id / subscription_id and email; weekly billing; Indian renewals debited
// 48-51 hours after the renewal date. Anything the docs did not show (for example where the buyer's email sits in a
// payload) is read defensively and listed in RELEASE-CHECKLIST.md as "confirm with the first test webhook".
//
// What it does:
//   GET  /tlb/buy?bill=week|month|lifetime   makes a Dodo checkout session and sends the buyer to it
//   POST /tlb/api/webhook                     checks Dodo's signature, records the purchase, signs a TLB1 licence key
//   GET  /tlb/api/key?payment_id|subscription_id&email   the thank-you page fetches the key (email must match)
//   POST /tlb/api/refresh {key}               the extension swaps a key for the newest one (renewals), or learns it was refunded;
//                                             {dodoKey} swaps the licence key Dodo emailed for our signed key
// The extension checks every key offline with the public key; this server only signs. No card data ever reaches it.

export const DAY = 864e5;
export const KINDS = ["week", "month", "lifetime"];
const ID_RE = /^[A-Za-z0-9_-]{4,64}$/;
const enc = new TextEncoder();
const b64u = (b) => Buffer.from(b).toString("base64url");

/** Settings come only from the host's environment (set by Akhil). Missing ones are named, never guessed. */
export function settings(env) {
  const live = env.DODO_ENV === "live";
  const s = {
    live, api: live ? "https://live.dodopayments.com" : "https://test.dodopayments.com",
    apiKey: env.DODO_API_KEY || "", webhookSecret: env.DODO_WEBHOOK_SECRET || "",
    products: { week: env.TLB_PRODUCT_WEEK || "", month: env.TLB_PRODUCT_MONTH || "", lifetime: env.TLB_PRODUCT_LIFETIME || "" },
    privJwk: env.TLB_LICENCE_PRIVATE_JWK || "", pubLine: env.TLB_LICENCE_PUBLIC_KEY || "",
    site: (env.TLB_SITE || "https://kalpalabs.dpdns.org").replace(/\/+$/, ""),
  };
  const need = { DODO_API_KEY: s.apiKey, DODO_WEBHOOK_SECRET: s.webhookSecret, TLB_PRODUCT_WEEK: s.products.week, TLB_PRODUCT_MONTH: s.products.month, TLB_PRODUCT_LIFETIME: s.products.lifetime, TLB_LICENCE_PRIVATE_JWK: s.privJwk, TLB_LICENCE_PUBLIC_KEY: s.pubLine };
  s.missing = Object.entries(need).filter(([, v]) => !v).map(([k]) => k);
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
/** Which plan a payload is for: our own product ids first, then the metadata we set at checkout. Null = not Tab Lifeboat. */
export function kindOf(s, d) {
  const p = productOf(d);
  for (const k of KINDS) if (p && s.products[k] === p) return k;
  if (d?.metadata?.app === "tab-lifeboat" && KINDS.includes(d.metadata.bill)) return d.metadata.bill;
  return null;
}
const when = (v) => { const t = typeof v === "number" ? (v < 1e12 ? v * 1000 : v) : Date.parse(v ?? ""); return Number.isFinite(t) ? t : null; };

/** One webhook event -> the records it changes. store: { get(k) -> object|null, set(k, object) }. */
export async function handleEvent(s, store, ev, now = Date.now()) {
  const type = str(ev?.type), d = ev?.data ?? {};
  const kind = kindOf(s, d); const email = emailOf(d);
  const payId = str(d.payment_id), subId = str(d.subscription_id);
  const save = async (rec) => { rec.updatedAt = now; await store.set(`lic:${rec.id}`, rec); return rec; };
  const mint = async (rec) => { rec.key = await signKey(s.privJwk, { id: rec.id, kind: rec.kind, exp: rec.exp, now }); return rec; };
  const byPay = async (id) => { const ix = id && (await store.get(`pay:${id}`)); return ix?.lic ? store.get(`lic:${ix.lic}`) : null; };

  switch (type) {
    case "payment.processing": case "payment.failed": case "payment.cancelled": {
      if (!payId || !kind) return { ignored: true };
      const prev = await store.get(`pay:${payId}`);
      if (prev?.lic) return { ok: true };   // already paid: a late failure for a retried attempt changes nothing
      await store.set(`pay:${payId}`, { state: type.slice(8), email, at: now }); return { ok: true, state: type.slice(8) };
    }
    case "payment.succeeded": {
      if (!payId || !kind) return { ignored: true };
      if (subId || kind !== "lifetime") {   // a subscription's payment: its key comes with subscription.active / renewed
        await store.set(`pay:${payId}`, { lic: subId || null, state: subId ? "paid" : "waiting", email, at: now });
        if (subId) await store.set(`sub:${subId}`, { lic: subId });
        return { ok: true };
      }
      const old = await store.get(`lic:${payId}`);
      if (old?.status === "revoked") return { ok: true, note: "refunded before" };
      const rec = old?.key ? old : await mint({ id: payId, kind: "lifetime", exp: null, status: "active", email, pay: payId, createdAt: now });
      await save(rec); await store.set(`pay:${payId}`, { lic: payId, state: "paid", email, at: now });
      return { ok: true, licence: payId };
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
      await save(rec); await store.set(`sub:${subId}`, { lic: subId });
      if (payId) await store.set(`pay:${payId}`, { lic: subId, state: "paid", email: rec.email, at: now });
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
      const rec = await byPay(payId); if (!rec) return { ignored: true };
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
  const ix = (subscriptionId && ID_RE.test(subscriptionId) && (await store.get(`sub:${subscriptionId}`))) || (paymentId && ID_RE.test(paymentId) && (await store.get(`pay:${paymentId}`))) || null;
  if (!ix) return { state: "waiting" };
  if (!ix.lic) return { state: ix.state || "waiting" };   // processing, failed, cancelled, or paid but the subscription event is still on its way
  const rec = await store.get(`lic:${ix.lic}`); if (!rec) return { state: ix.state === "paid" ? "paid" : "waiting" };   // paid, key on its way
  const want = String(email || "").toLowerCase().trim();
  if (rec.email ? rec.email !== want : now - (rec.createdAt ?? 0) > 2 * DAY) return { state: "not-found" };   // the buyer's email must match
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

/** Body of a Dodo checkout session for one plan. The buyer's details are typed on Dodo's page, never here. */
export function checkoutBody(s, bill) {
  return { product_cart: [{ product_id: s.products[bill], quantity: 1 }], return_url: `${s.site}/tab-lifeboat/thanks/`, metadata: { app: "tab-lifeboat", bill } };
}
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
export const extCors = (origin) => (/^(chrome|moz|ms-browser|safari-web)-extension:\/\/[a-z0-9-]{8,64}$/i.test(origin || "") ? { "access-control-allow-origin": origin, "access-control-allow-methods": "POST, OPTIONS", "access-control-allow-headers": "content-type", vary: "origin" } : {});
/** Netlify Blobs store wrapper (the site already uses @netlify/blobs for the chat limiter). */
export async function blobStore() {
  const { getStore } = await import("@netlify/blobs");
  const st = getStore({ name: "tlb-licences", consistency: "strong" });
  return { get: (k) => st.get(k, { type: "json" }), set: (k, v) => st.setJSON(k, v) };
}
