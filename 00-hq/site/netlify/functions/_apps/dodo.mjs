// Dodo Payments for app buyers in the EU, EEA and UK (22 Dec 2026, Akhil: "Yes, use Dodo"). Dodo is the seller of record:
// it charges and pays the VAT those countries put on digital sales from the first sale (00-hq/research/worldwide-2026-12-22/
// legal-tax.md section 5), so Kalpa Labs doesn't register for EU or UK VAT. Razorpay stays for India, PayPal for elsewhere.
//
// OFF until all of these are set in Netlify (Akhil, laptop): APP_DODO_ON=yes, DODO_API_KEY (the same Dodo account as
// Tab Lifeboat), DODO_ENV=live (anything else = Dodo test mode), APP_DODO_WEBHOOK_SECRET, and one Dodo product per offer
// sold this way, APP_DODO_PRODUCT_<OFFER> (e.g. APP_DODO_PRODUCT_PHOTO_INTL), priced in Dodo as in catalog.json.
//
// Dodo facts used (docs.dodopayments.com, read 22 Dec 2026; same as Tab Lifeboat's 17 Dec read, 04-extensions/research/
// v26-payments-2026-12-17.md): POST /checkouts {product_cart, return_url, metadata} -> {session_id, checkout_url};
// return_url gets payment_id and status; GET /payments/{payment_id} -> status ("succeeded" ...), product_cart, metadata,
// total_amount + currency (tax included), refunds[] {status}, disputes[] {dispute_status}; Standard Webhooks signatures.
// Not shown in the docs, so read defensively and confirmed with the first test payment: the exact payment_id characters.
import { verifyWebhook } from "../_tlb/core.mjs";

export const EU_EEA_UK = new Set(["AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","HU","IE","IT","LV","LT","LU","MT","NL",
  "PL","PT","RO","SK","SI","ES","SE","IS","LI","NO","GB"]);
export const viaDodoCountry = (country) => EU_EEA_UK.has(String(country || "").toUpperCase());
export const DODO_PAY_ID = /^pay_[A-Za-z0-9]{6,40}$/;   // Dodo's own payment ID
// Our payment ID for a Dodo payment: "dd_" + the part after "pay_", so it never looks like a Razorpay "pay_" ID.
export const toPid = (dodoId) => `dd_${String(dodoId).slice(4)}`;
export const fromPid = (pid) => `pay_${String(pid).slice(3)}`;

export function dodoKeys(env = process.env) {
  if (String(env.APP_DODO_ON || "").trim().toLowerCase() !== "yes") return null;
  const key = String(env.DODO_API_KEY || "").trim();
  if (key.length < 16) return null;
  const live = env.DODO_ENV === "live";
  return { key, live, mode: live ? "live" : "test", api: live ? "https://live.dodopayments.com" : "https://test.dodopayments.com" };
}
export const productEnv = (id) => `APP_DODO_PRODUCT_${String(id).toUpperCase().replace(/[^A-Z0-9]/g, "_")}`;
export function dodoProduct(env, id) {
  const v = String(env[productEnv(id)] || "").trim();
  return /^[A-Za-z0-9_-]{4,64}$/.test(v) ? v : "";
}

async function call(k, path, { method = "GET", body, fetchImpl = fetch, timeoutMs = 8000 } = {}) {
  try {
    const r = await fetchImpl(`${k.api}${path}`, { method, signal: AbortSignal.timeout(timeoutMs),
      headers: { authorization: `Bearer ${k.key}`, "content-type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
    const j = await r.json().catch(() => ({}));
    return { ok: r.ok, status: r.status, j: j && typeof j === "object" ? j : {} };
  } catch { return { ok: false, status: 0, j: {} }; }
}

export const okCheckoutUrl = (u) => { try { const x = new URL(u); return x.protocol === "https:" && (x.hostname === "dodopayments.com" || x.hostname.endsWith(".dodopayments.com")); } catch { return false; } };

/** A Dodo checkout session for one offer. The buyer types every detail on Dodo's page, never here. */
export async function createDodoCheckout(k, productId, id, { origin, fetchImpl = fetch } = {}) {
  const r = await call(k, "/checkouts", { method: "POST", fetchImpl, body: {
    product_cart: [{ product_id: productId, quantity: 1 }],
    return_url: `${origin}/apps/pay/${encodeURIComponent(id)}/?dd=return`,
    // The buyer ticked both boxes on our page before this call (18+ and terms; deliver now and lose the 14-day right).
    metadata: { app: "kalpa-apps", item: id, terms: "yes", deliver_now_waiver: "yes" } } });
  const url = r.ok ? r.j.checkout_url : "";
  return okCheckoutUrl(url) ? { ok: true, url } : { ok: false, status: r.status };
}

export async function getDodoPayment(k, dodoId, { fetchImpl = fetch, timeoutMs = 8000 } = {}) {
  if (!DODO_PAY_ID.test(String(dodoId))) return { ok: false, status: 400, pay: null };
  const r = await call(k, `/payments/${encodeURIComponent(dodoId)}`, { fetchImpl, timeoutMs });
  return { ok: r.ok, status: r.status, pay: r.ok ? r.j : null };
}

/** Refunded (a refund that went through) or a dispute lost: the unlock ends. */
export function dodoEnded(pay) {
  const refunds = Array.isArray(pay && pay.refunds) ? pay.refunds : [], disputes = Array.isArray(pay && pay.disputes) ? pay.disputes : [];
  if (refunds.some((r) => r && r.status === "succeeded")) return "refunded";
  if (disputes.some((d) => d && d.dispute_status === "dispute_lost")) return "disputed";
  return "";
}

/** "paid" only when Dodo says succeeded for exactly this offer's product, sold from this checkout. Amount isn't compared:
 *  Dodo adds the buyer's VAT and may show their own currency, so the product ID is what ties the price to the catalog. */
export function dodoState(pay, id, productId) {
  if (!pay || typeof pay !== "object") return "unknown";
  const cart = Array.isArray(pay.product_cart) ? pay.product_cart : [];
  const meta = pay.metadata && typeof pay.metadata === "object" ? pay.metadata : {};
  const mine = meta.item === id && cart.length === 1 && cart[0] && cart[0].product_id === productId;
  if (!mine) return "mismatch";
  const ended = dodoEnded(pay);
  if (ended) return ended;
  if (pay.status === "succeeded") return "paid";
  if (pay.status === "processing" || String(pay.status || "").startsWith("requires_")) return "pending";
  return "failed";
}

export const dodoWebhookOk = (env, headers, raw, now = Date.now()) => verifyWebhook(String(env.APP_DODO_WEBHOOK_SECRET || "").trim(), headers, raw, now);
