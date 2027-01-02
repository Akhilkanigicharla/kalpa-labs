// PayPal for buyers outside India (Akhil, 18 Dec 2026: "PayPal or razorpay for international also"). Off until Akhil sets
// PAYPAL_CLIENT_ID and PAYPAL_CLIENT_SECRET in Netlify (and PAYPAL_ENV=live for real money; anything else is the sandbox).
// The pay page needs no PayPal script: the server creates the order and the buyer is sent to PayPal's own approval page,
// then comes back and the server captures and checks the payment. That keeps the page's strict CSP unchanged.
// PayPal docs read 18 Dec 2026 (developer.paypal.com):
//   * OAuth: POST /v1/oauth2/token, Basic client_id:secret, body grant_type=client_credentials (checkout/standard/integrate).
//   * Create: POST /v2/checkout/orders, intent CAPTURE, purchase_units[{amount{currency_code,value}, custom_id, invoice_id,
//     description}], payment_source.paypal.experience_context{return_url, cancel_url, user_action PAY_NOW, shipping_preference
//     NO_SHIPPING}; the response's "payer-action" link is where the buyer approves (api/orders/v2 orders-create, definitions/order,
//     v1-v2 migration guide: redirect_urls -> payment_source.{source}.experience_context).
//   * Capture: POST /v2/checkout/orders/{id}/capture; status COMPLETED and purchase_units[0].payments.captures[0] {id, status,
//     amount, custom_id, create_time}. PayPal-Request-Id makes a repeated capture safe.
//   * Captures: GET /v2/payments/captures/{id} for restore; status REFUNDED / PARTIALLY_REFUNDED / REVERSED ends the unlock.
// Sandbox https://api-m.sandbox.paypal.com, live https://api-m.paypal.com.

const ORDER = /^[A-Z0-9]{8,40}$/;
const CAPTURE = /^[A-Z0-9]{8,40}$/;
const APPROVE_HOSTS = new Set(["www.paypal.com", "www.sandbox.paypal.com"]);

export function paypalKeys(env) {
  const id = String(env.PAYPAL_CLIENT_ID || "").trim(), secret = String(env.PAYPAL_CLIENT_SECRET || "").trim();
  if (!/^[A-Za-z0-9_-]{20,128}$/.test(id) || secret.length < 20) return null;
  const live = String(env.PAYPAL_ENV || "").trim() === "live";
  return { id, secret, mode: live ? "live" : "sandbox", base: live ? "https://api-m.paypal.com" : "https://api-m.sandbox.paypal.com" };
}

let tokenCache = null;   // {key, token, until}: PayPal tokens last hours; one per function copy saves a call per sale

async function token(k, { fetchImpl = fetch, now = Date.now() } = {}) {
  const ck = `${k.mode}:${k.id}`;
  if (tokenCache && tokenCache.key === ck && tokenCache.until > now) return tokenCache.token;
  try {
    const r = await fetchImpl(`${k.base}/v1/oauth2/token`, {
      method: "POST", signal: AbortSignal.timeout(6000),
      headers: { authorization: "Basic " + Buffer.from(`${k.id}:${k.secret}`).toString("base64"), "content-type": "application/x-www-form-urlencoded" },
      body: "grant_type=client_credentials",
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || typeof j.access_token !== "string") return null;
    const secs = Number.isFinite(j.expires_in) ? j.expires_in : 300;
    tokenCache = { key: ck, token: j.access_token, until: now + Math.max(60, secs - 120) * 1000 };
    return j.access_token;
  } catch { return null; }
}

async function call(k, path, { method = "GET", body, requestId, fetchImpl = fetch, again = true } = {}) {
  const t = await token(k, { fetchImpl });
  if (!t) return { ok: false, status: 0, j: {}, auth: false };
  try {
    const headers = { authorization: `Bearer ${t}`, "content-type": "application/json", prefer: "return=representation" };
    if (requestId) headers["paypal-request-id"] = requestId;
    const r = await fetchImpl(`${k.base}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined, signal: AbortSignal.timeout(8000) });
    if (r.status === 401 && again) { // PayPal ended our login early (it can, before its own end time): log in once more, not for hours of failed sales
      tokenCache = null;
      return call(k, path, { method, body, requestId, fetchImpl, again: false });
    }
    const j = await r.json().catch(() => ({}));
    return { ok: r.ok, status: r.status, j };
  } catch { return { ok: false, status: 0, j: {} }; }
}

export const value = (amount) => (amount / 100).toFixed(2);   // PayPal takes "4.99", the catalog keeps cents

export async function createPaypalOrder(k, item, id, { origin, fetchImpl = fetch, invoice, sheet = false } = {}) {
  const back = `${origin}/apps/pay/${encodeURIComponent(id)}/`;
  const r = await call(k, "/v2/checkout/orders", { method: "POST", fetchImpl, requestId: invoice, body: {
    intent: "CAPTURE",
    purchase_units: [{ custom_id: id, invoice_id: invoice, description: item.name.slice(0, 127),
      amount: { currency_code: item.currency, value: value(item.amount) } }],
    // PayPal's own buttons (the pay sheet) choose the way to pay themselves, so that order names no payment source.
    ...(sheet ? { application_context: { brand_name: "Kalpa Labs", user_action: "PAY_NOW", shipping_preference: "NO_SHIPPING" } }
      : { payment_source: { paypal: { experience_context: { brand_name: "Kalpa Labs", user_action: "PAY_NOW", shipping_preference: "NO_SHIPPING",
        return_url: `${back}?pp=return`, cancel_url: `${back}?pp=cancel` } } } }),
  } });
  if (!r.ok || !ORDER.test(String(r.j.id || ""))) return { ok: false, status: r.status };
  if (sheet) return { ok: true, order_id: r.j.id, approve: null };
  const link = (r.j.links || []).find((l) => l && (l.rel === "payer-action" || l.rel === "approve"));
  let href = null;
  try { const u = new URL(String(link && link.href)); if (u.protocol === "https:" && APPROVE_HOSTS.has(u.hostname)) href = u.href; } catch { /* no link */ }
  return href ? { ok: true, order_id: r.j.id, approve: href } : { ok: false, status: 502 };
}

// No capture on an order PayPal did not complete: a refused card or a closed PayPal page. Say so, or the buyer waits for ever.
export const NOT_TAKEN = "PayPal did not take the payment, so nothing was charged. Please press the pay button to try again, with another card if this one was refused.";

// The one capture of an order, after the buyer approved on PayPal. Safe to repeat: PayPal-Request-Id is the order ID,
// and an order that was already captured is read back instead.
export async function capturePaypalOrder(k, orderId, { fetchImpl = fetch } = {}) {
  if (!ORDER.test(String(orderId || ""))) return { ok: false, status: 400 };
  let r = await call(k, `/v2/checkout/orders/${orderId}/capture`, { method: "POST", fetchImpl, requestId: `cap-${orderId}`, body: {} });
  if (!r.ok && r.status === 422) r = await call(k, `/v2/checkout/orders/${orderId}`, { fetchImpl });
  if (!r.ok) return { ok: false, status: r.status };
  const pu = (r.j.purchase_units || [])[0] || {};
  const c = ((pu.payments && pu.payments.captures) || [])[0] || null;
  return { ok: true, order_status: r.j.status, custom_id: String(pu.custom_id || (c && c.custom_id) || ""), capture: c };
}

// Where an order stands, without taking any money: CREATED, APPROVED, COMPLETED ...
export async function getPaypalOrder(k, orderId, { fetchImpl = fetch } = {}) {
  if (!ORDER.test(String(orderId || ""))) return { ok: false, status: 400 };
  const r = await call(k, `/v2/checkout/orders/${orderId}`, { fetchImpl });
  if (!r.ok) return { ok: false, status: r.status };
  const pu = (r.j.purchase_units || [])[0] || {}, cap = ((pu.payments && pu.payments.captures) || [])[0];
  return { ok: true, order_status: String(r.j.status || ""), capture: String((cap && cap.status) || ""), email: String((r.j.payer && r.j.payer.email_address) || "") };
}

export async function getCapture(k, captureId, { fetchImpl = fetch } = {}) {
  if (!CAPTURE.test(String(captureId || ""))) return { ok: false, status: 400 };
  const r = await call(k, `/v2/payments/captures/${captureId}`, { fetchImpl });
  return r.ok ? { ok: true, capture: r.j } : { ok: false, status: r.status };
}

// A capture counts only when PayPal says COMPLETED for the catalog's exact amount and currency. "was" in catalog.json lists an
// offer's earlier prices (add the old one with every price change), so people who paid it can still restore.
export function captureMatches(c, item) {
  return !!(c && c.status === "COMPLETED" && CAPTURE.test(String(c.id || "")) && c.amount
    && c.amount.currency_code === item.currency && [item.amount, ...(item.was || [])].some((a) => c.amount.value === value(a)));
}

export const ENDED = new Set(["REFUNDED", "PARTIALLY_REFUNDED", "REVERSED"]);
export const _resetToken = () => { tokenCache = null; };
