// App checkout with Razorpay Standard Checkout (Akhil, 12 Dec 2026: yes to Photo Studio ₹99 / $4.99, Telugu naming kit ₹199,
// kids family pack $9.99). Same flow and checks as the exam kits checkout (branch fix/kits-sale-ready, _kits/pay-core.mjs);
// kept separate until that branch is merged, then the two can share one core.
// Flow (Razorpay docs, payment-gateway/quick-integration/integration-steps, read 10 and 12 Dec 2026):
//   1. GET  /apps/pay/:item/     page with the 18+ tick and a Pay button (checkout.js only on this page, own CSP + nonce)
//   2. POST /apps/api/order      {item, age:"yes"} -> Razorpay Orders API; amount + currency from catalog.json, never the browser
//   3. checkout.js modal         buyer pays; Razorpay returns razorpay_payment_id, razorpay_order_id, razorpay_signature
//   4. POST /apps/api/verify     HMAC-SHA256(order_id|payment_id, key_secret) == signature, then order + payment are fetched:
//                                only a captured payment of the right amount and currency for that order counts.
//   5. The page saves a signed unlock in this browser (localStorage "kalpa-unlock:<unlocks>") and sends the buyer back to the app.
// The apps run on the buyer's phone with no server, so the unlock lives in the browser: clearing site data removes it; the
// buyer writes to support with the payment ID and gets it back. Keys: RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET (Akhil sets them
// in Netlify, Functions scope). The secret never leaves the server. No database: Razorpay keeps the order (notes) and payment.
import { createHmac, timingSafeEqual, randomBytes } from "node:crypto";
import CATALOG from "./catalog.json" with { type: "json" };

const API = "https://api.razorpay.com/v1";
export const SUPPORT = "hustlerlobo29@gmail.com"; // the support email Akhil chose for buyers (4 Dec 2026)
const ID = /^[A-Za-z0-9_]{6,40}$/;
const DAY = 86400000;
const hits = new Map(); // per function copy: bucket:ip -> timestamps
export const LIMIT = 20; // order or verify tries a minute per visitor IP (Indian mobile networks share IPs, so not lower)
export const PAGE_LIMIT = 60;

export function product(id) {
  return Object.prototype.hasOwnProperty.call(CATALOG.items, id) ? CATALOG.items[id] : null;
}

export function price(p) {
  const v = p.amount / 100;
  return p.currency === "INR" ? `₹${Number.isInteger(v) ? v : v.toFixed(2)}` : p.currency === "USD" ? `$${v.toFixed(2)}` : `${v.toFixed(2)} ${p.currency}`;
}

export function keys(env) {
  const id = (env.RAZORPAY_KEY_ID || "").trim(), secret = (env.RAZORPAY_KEY_SECRET || "").trim();
  return /^rzp_(test|live)_[A-Za-z0-9]+$/.test(id) && secret ? { id, secret, mode: id.startsWith("rzp_live_") ? "live" : "test" } : null;
}

export function limited(ip, now = Date.now(), bucket = "order", max = LIMIT) {
  const k = `${bucket}:${ip || "?"}`, t = (hits.get(k) || []).filter((x) => now - x < 60_000);
  t.push(now); hits.set(k, t);
  if (hits.size > 5000) hits.clear();
  return t.length > max;
}

export function signature(orderId, paymentId, secret) {
  return createHmac("sha256", secret).update(`${orderId}|${paymentId}`).digest("hex");
}

// The unlock is signed with a key derived from the Razorpay secret, so a later server check can tell a real one from a typed one.
export function unlockSig(u, secret) {
  const k = createHmac("sha256", secret).update("kalpa-app-unlock-v1").digest();
  return createHmac("sha256", k).update(`${u.item}|${u.pid}|${u.exp}`).digest("hex").slice(0, 32);
}

function same(a, b) {
  const x = Buffer.from(String(a), "utf8"), y = Buffer.from(String(b), "utf8");
  return x.length === y.length && timingSafeEqual(x, y);
}

async function rzp(path, k, { method = "GET", body, fetchImpl = fetch, timeoutMs = 8000 } = {}) {
  try {
    const r = await fetchImpl(`${API}${path}`, {
      method, signal: AbortSignal.timeout(timeoutMs),
      headers: { authorization: "Basic " + Buffer.from(`${k.id}:${k.secret}`).toString("base64"), "content-type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    const j = await r.json().catch(() => ({}));
    return { ok: r.ok, status: r.status, j };
  } catch {
    return { ok: false, status: 0, j: {} };
  }
}

const json = (status, obj) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" } });

async function readJson(req) {
  if (!(req.headers.get("content-type") || "").includes("application/json")) return null;
  const t = await req.text();
  if (t.length > 2000) return null;
  try { const v = JSON.parse(t); return v && typeof v === "object" ? v : null; } catch { return null; }
}

export async function createOrder(req, { env = process.env, fetchImpl = fetch, ip } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "order")) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  const b = await readJson(req);
  const id = b && String(b.item || ""), p = b && product(id);
  if (!p) return json(400, { error: "Unknown item." });
  if (!p.on_sale) return json(409, { error: p.off || "This is not on sale yet." });
  const k = keys(env);
  if (!k) return json(503, { error: "Payments are not switched on yet. Please try again later." });
  if (b.age !== "yes") return json(400, { error: "Please tick the 18+ box first." });
  const receipt = `app-${id}-${Date.now().toString(36)}`.slice(0, 40);
  const r = await rzp("/orders", k, { method: "POST", fetchImpl, body: {
    amount: p.amount, currency: p.currency, receipt, notes: { item: id, item_name: p.name, age_consent: "yes" } } });
  if (!r.ok || !ID.test(r.j.id || "") || r.j.amount !== p.amount) {
    console.error("razorpay order failed", r.status, r.j && r.j.error && r.j.error.code);
    return json(502, { error: "We could not start the payment. Nothing was charged. Please try again in a minute." });
  }
  return json(200, { order_id: r.j.id, amount: p.amount, currency: p.currency, key: k.id, name: "Kalpa Labs", description: p.name });
}

export async function verifyPayment(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now() } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "verify")) return json(429, { error: "Too many tries. Please wait a minute; your payment is safe with Razorpay." });
  const k = keys(env);
  if (!k) return json(503, { error: "Payments are not switched on yet." });
  const b = await readJson(req);
  const oid = b && String(b.razorpay_order_id || ""), pid = b && String(b.razorpay_payment_id || ""), sig = b && String(b.razorpay_signature || "");
  if (!b || !ID.test(oid) || !ID.test(pid) || !/^[a-f0-9]{64}$/.test(sig)) return json(400, { error: "That payment reply was not complete." });
  if (!same(signature(oid, pid, k.secret), sig)) return json(400, { error: `We could not confirm this payment. If money left your account, write to ${SUPPORT} with your payment ID.` });
  const [o, p] = await Promise.all([rzp(`/orders/${oid}`, k, { fetchImpl }), rzp(`/payments/${pid}`, k, { fetchImpl })]);
  const id = o.ok ? String((o.j.notes && o.j.notes.item) || "") : "", item = id && product(id);
  if (!item || !p.ok || p.j.order_id !== oid || p.j.amount !== item.amount || o.j.amount !== item.amount || p.j.currency !== item.currency) {
    console.error("razorpay verify mismatch", o.status, p.status);
    return json(502, { error: `Your payment reached Razorpay but we could not check it just now. Write to ${SUPPORT} with your payment ID: ${pid}.` });
  }
  if (p.j.status !== "captured") {
    return json(202, { paid: false, status: p.j.status, payment_id: pid,
      message: `Razorpay has your payment and is confirming it. Keep this page open and tap "Check again" in a minute, or write to ${SUPPORT} with your payment ID: ${pid}.` });
  }
  // The days count from when the buyer paid (Razorpay's created_at, unix seconds), not from this check, so sending the same
  // payment reply again later can't stretch a 30-day unlock for ever.
  const paidAt = Number.isFinite(p.j.created_at) && p.j.created_at > 0 ? p.j.created_at * 1000 : now;
  const unlock = { item: item.unlocks, pid, exp: item.days ? paidAt + item.days * DAY : 0 };
  if (unlock.exp && unlock.exp <= now) {
    return json(410, { paid: false, payment_id: pid,
      error: `This payment's ${item.days} days ended on ${new Date(unlock.exp).toISOString().slice(0, 10)}. Questions? Write to ${SUPPORT} with your payment ID: ${pid}.` });
  }
  unlock.sig = unlockSig(unlock, k.secret);
  return json(200, { paid: true, payment_id: pid, unlock, back: item.app, app_name: item.app_name,
    message: `Payment received for ${item.name}. Payment ID: ${pid}. Keep it in case you change phones.` });
}

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export function payPage(id, { env = process.env, nonce = randomBytes(16).toString("base64"), ip } = {}) {
  if (ip && limited(ip, Date.now(), "page", PAGE_LIMIT)) return new Response("Too many requests. Please wait a minute.",
    { status: 429, headers: { "content-type": "text/plain; charset=utf-8", "retry-after": "60" } });
  const p = product(id);
  if (!p) return new Response(`<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Not found · Kalpa Labs</title></head><body><h1>Not found</h1><p><a href="/">Kalpa Labs home</a></p></body></html>`,
    { status: 404, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
  const on = p.on_sale && !!keys(env), cost = price(p);
  const why = !p.on_sale ? `<p id="off"><b>${esc(p.off)}</b></p>` : `<p id="off"><b>Payments open soon.</b> Please check back shortly.</p>`;
  const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>Pay for ${esc(p.name)} · Kalpa Labs</title>
<style>
:root{--bg:#fbf8f1;--fg:#2b2118;--mute:#6b5d4f;--panel:#fff;--rule:#d9cdb8;--accent:#2f6b3a;--accent-fg:#fff;--bad:#a3341f;--ok:#2f6b3a}
@media (prefers-color-scheme:dark){:root{--bg:#171310;--fg:#f1e9dc;--mute:#c2b4a2;--panel:#221c17;--rule:#4a3f34;--accent:#8fd19a;--accent-fg:#10210f;--bad:#ff9a85;--ok:#8fd19a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,"Noto Sans","Noto Sans Telugu",sans-serif}
main{max-width:560px;margin:0 auto;padding:20px 16px 40px}h1{font-size:24px;line-height:1.2;margin:8px 0}a{color:var(--accent)}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:12px;padding:16px;margin:16px 0}
.price{font:700 28px/1.1 ui-monospace,monospace}.mute{color:var(--mute);font-size:14px}
label{display:grid;grid-template-columns:28px 1fr;gap:10px;align-items:center;min-height:44px;font-size:15px}
input[type=checkbox]{width:24px;height:24px;margin:0;accent-color:var(--accent)}
button,.back{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;border:0;border-radius:8px;font:700 16px/1.2 inherit;margin-top:12px;text-decoration:none;cursor:pointer}
button{background:var(--accent);color:var(--accent-fg)}button[disabled]{opacity:.5;cursor:not-allowed}
.back{background:transparent;color:var(--accent);border:1px solid var(--accent)}
#msg{min-height:24px;margin-top:12px}#msg.bad{color:var(--bad)}#msg.ok{color:var(--ok);font-weight:700}
.skel{display:inline-block;height:14px;width:40%;border-radius:6px;background:linear-gradient(90deg,var(--rule),transparent,var(--rule));background-size:200% 100%;animation:s 1.2s infinite}
@keyframes s{to{background-position:-200% 0}}@media (prefers-reduced-motion:reduce){.skel{animation:none}}
</style></head><body><main>
<p class="mute"><a href="${esc(p.app)}">← Back to ${esc(p.app_name)}</a></p>
<h1>${esc(p.name)}</h1>
<div class="card"><p class="price">${cost}</p><p>${esc(p.what)}</p><p class="mute">One payment, no subscription. Payments are handled by Razorpay; we never see your card or UPI PIN.</p>
${on ? `<label><input type="checkbox" id="age"> I am 18 or older${p.unlocks === "kids-pack" ? ", and I am the parent or guardian" : ""}.</label>
<button id="pay" type="button" disabled>Pay ${cost} with Razorpay</button>` : why}
<p id="msg" role="status" aria-live="polite"></p></div>
<p class="mute">Something wrong, or changed phones? Write to ${SUPPORT} with your payment ID.</p>
<a class="back" id="back" href="${esc(p.app)}">Back to ${esc(p.app_name)}</a>
</main>
${on ? `<script nonce="${nonce}" src="https://checkout.razorpay.com/v1/checkout.js" defer></script>
<script nonce="${nonce}">
(function(){var item=${JSON.stringify(id)},age=document.getElementById("age"),pay=document.getElementById("pay"),msg=document.getElementById("msg"),busy=false,pending=null;
function say(t,cls){msg.className=cls||"";msg.textContent=t}
function wait(){msg.className="";var k=document.createElement("span");k.className="skel";k.setAttribute("aria-hidden","true");var w=document.createElement("span");w.className="mute";w.textContent=" Working…";msg.replaceChildren(k,w)}
age.addEventListener("change",function(){pay.disabled=(!age.checked&&!pending)||busy});
function post(u,b){return fetch(u,{method:"POST",signal:AbortSignal.timeout?AbortSignal.timeout(20000):undefined,headers:{"content-type":"application/json"},body:JSON.stringify(b)}).then(function(r){return r.json().catch(function(){return {error:"Unexpected reply. Please try again."}}).then(function(j){j._s=r.status;return j})})}
function done(){busy=false;pay.disabled=!age.checked}
function check(r){pending=null;wait();post("/apps/api/verify",r).then(function(v){busy=false;
 if(v.paid&&v.unlock){try{localStorage.setItem("kalpa-unlock:"+v.unlock.item,JSON.stringify(v.unlock))}catch(e){}
  pay.remove();age.closest("label").remove();say(v.message,"ok");var b=document.getElementById("back");b.textContent="Back to "+v.app_name+" (unlocked)";b.className="back";b.style.background="var(--accent)";b.style.color="var(--accent-fg)";b.focus()}
 else if(v.message){pending=r;say(v.message,"");pay.textContent="Check again";pay.disabled=false}
 else{say(v.error||"We could not confirm the payment. Write to ${SUPPORT} with your payment ID: "+r.razorpay_payment_id,"bad")}})
 .catch(function(){busy=false;say("Network problem while confirming. Your payment ID is "+r.razorpay_payment_id+". Tap Check again, or write to ${SUPPORT}.","bad");pending=r;pay.textContent="Check again";pay.disabled=false})}
pay.addEventListener("click",function(){if(busy)return;if(pending){busy=true;pay.disabled=true;check(pending);return}if(!age.checked)return;if(!navigator.onLine){say("You seem to be offline. Connect to the internet and try again.","bad");return}
if(typeof Razorpay!=="function"){say("The payment window did not load. Check your internet and reload this page.","bad");return}
busy=true;pay.disabled=true;wait();
post("/apps/api/order",{item:item,age:"yes"}).then(function(o){if(o.error||!o.order_id){say(o.error||"Could not start the payment. Nothing was charged.","bad");done();return}
var rz=new Razorpay({key:o.key,amount:o.amount,currency:o.currency,name:o.name,description:o.description,order_id:o.order_id,notes:{item:item},theme:{color:"#2f6b3a"},
modal:{ondismiss:function(){if(busy){say("Payment cancelled. Nothing was charged. You can try again.","");done()}}},handler:check});
rz.on("payment.failed",function(e){var d=e&&e.error&&e.error.description;say("Payment failed"+(d?": "+d:"")+". Nothing was charged for this try. You can try again with another method.","bad");done()});
rz.open()}).catch(function(){say("Network problem. Nothing was charged. Please try again.","bad");done()})})})();
</script>` : ""}
</body></html>`;
  const csp = ["default-src 'none'", `script-src 'nonce-${nonce}' https://checkout.razorpay.com`, "style-src 'unsafe-inline' https://checkout.razorpay.com",
    "img-src 'self' data: https://*.razorpay.com", "font-src 'self' https://*.razorpay.com", "connect-src 'self' https://*.razorpay.com",
    "frame-src https://api.razorpay.com https://checkout.razorpay.com", "base-uri 'none'", "form-action 'none'", "object-src 'none'", "frame-ancestors 'none'"].join("; ");
  return new Response(html, { status: 200, headers: {
    "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "content-security-policy": csp, "x-robots-tag": "noindex",
    "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "x-frame-options": "DENY",
    "strict-transport-security": "max-age=31536000", "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=(self \"https://api.razorpay.com\" \"https://checkout.razorpay.com\")" } });
}
