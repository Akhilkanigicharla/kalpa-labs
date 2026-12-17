// Kit checkout with Razorpay Standard Checkout (Akhil, 10 Dec 2026: "Do you integrate razorpay"; kits still go out by email).
// Flow (Razorpay docs, payment-gateway/web-integration/standard/integration-steps, read 10 Dec 2026):
//   1. GET  /kits/pay/:kit/      page with the 18+ tick and a Pay button (checkout.js only on this page, own CSP)
//   2. POST /kits/api/order      {kit, age:"yes", email} -> Razorpay Orders API, amount from catalog.json (never from the browser)
//   3. checkout.js modal         buyer pays; Razorpay returns razorpay_payment_id, razorpay_order_id, razorpay_signature
//   4. POST /kits/api/verify     HMAC-SHA256(order_id|payment_id, key_secret) == signature, then the payment is fetched:
//                                only a captured payment of the right amount for that order counts as paid.
// Keys: RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET, set by Akhil in Netlify (Functions scope). The secret never leaves the server.
// No database: Razorpay keeps the order (notes: kit, age_consent, email) and the payment; Akhil sends the kit by email.
// Test buy 13 Dec 2026: Razorpay's window asked only for a phone number and gave the payment void@razorpay.com,
// so the buyer types their email on our page, it goes in the order notes, and that is the address the kit goes to.
import { createHmac, timingSafeEqual, randomBytes } from "node:crypto";
import CATALOG from "./catalog.json" with { type: "json" };

const API = "https://api.razorpay.com/v1";
export const SUPPORT = "hustlerlobo29@gmail.com"; // support email Akhil chose for kit buyers (4 Dec 2026)
export const BY_MAIL = "Your kit comes to this email within 24 hours";
const EMAIL = /^[^\s@<>()"',;:]{1,64}@[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/; // input capped at 254 chars before this test
export function cleanEmail(v) {
  const e = String(v || "").trim().toLowerCase();
  return e.length <= 254 && EMAIL.test(e) && !e.endsWith("@razorpay.com") ? e : "";
}
const ID = /^[A-Za-z0-9_]{6,40}$/;
const hits = new Map(); // per function copy: ip -> timestamps (a cheap brake on order spam; Razorpay orders cost nothing)
export const LIMIT = 20; // order or verify tries a minute per visitor IP (Indian mobile networks share IPs, so not lower)
export const PAGE_LIMIT = 60; // pay-page loads a minute per visitor IP

export function product(kit) {
  return Object.prototype.hasOwnProperty.call(CATALOG.items, kit) ? CATALOG.items[kit] : null;
}

export function keys(env) {
  const id = (env.RAZORPAY_KEY_ID || "").trim(), secret = (env.RAZORPAY_KEY_SECRET || "").trim();
  return /^rzp_(test|live)_[A-Za-z0-9]+$/.test(id) && secret ? { id, secret, mode: id.startsWith("rzp_live_") ? "live" : "test" } : null;
}

export function limited(ip, now = Date.now(), bucket = "order", max = LIMIT) {   // one bucket per route: page, order, verify
  const k = `${bucket}:${ip || "?"}`, t = (hits.get(k) || []).filter((x) => now - x < 60_000);
  t.push(now); hits.set(k, t);
  if (hits.size > 5000) hits.clear();
  return t.length > max;
}

export function signature(orderId, paymentId, secret) {
  return createHmac("sha256", secret).update(`${orderId}|${paymentId}`).digest("hex");
}

export function sameSig(a, b) {
  const x = Buffer.from(String(a), "utf8"), y = Buffer.from(String(b), "utf8");
  return x.length === y.length && timingSafeEqual(x, y);
}

async function rzp(path, k, { method = "GET", body, fetchImpl = fetch, timeoutMs = 8000 } = {}) {
  const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const r = await fetchImpl(`${API}${path}`, {
      method, signal: ctl.signal,
      headers: { authorization: "Basic " + Buffer.from(`${k.id}:${k.secret}`).toString("base64"), "content-type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    const j = await r.json().catch(() => ({}));
    return { ok: r.ok, status: r.status, j };
  } catch {
    return { ok: false, status: 0, j: {} };
  } finally { clearTimeout(t); }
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
  const k = keys(env);
  if (!k) return json(503, { error: "Payments are not switched on yet. Please try again later." });
  const b = await readJson(req);
  const p = b && product(String(b.kit || ""));
  if (!p) return json(400, { error: "Unknown kit." });
  if (b.age !== "yes") return json(400, { error: "Please tick the 18+ / parent or guardian box first." });
  const email = cleanEmail(b.email);
  if (!email) return json(400, { error: "Please type the email where we should send your kit." });
  const receipt = `kit-${b.kit}-${Date.now().toString(36)}`.slice(0, 40);
  const r = await rzp("/orders", k, { method: "POST", fetchImpl, body: {
    amount: p.paise, currency: "INR", receipt, notes: { kit: b.kit, kit_name: p.name, age_consent: "yes", delivery: "email", email } } });
  if (!r.ok || !ID.test(r.j.id || "") || r.j.amount !== p.paise) {
    console.error("razorpay order failed", r.status, r.j && r.j.error && r.j.error.code);
    return json(502, { error: "We could not start the payment. Nothing was charged. Please try again in a minute." });
  }
  return json(200, { order_id: r.j.id, amount: p.paise, currency: "INR", key: k.id, name: "Kalpa Labs", description: p.name, email });
}

export async function verifyPayment(req, { env = process.env, fetchImpl = fetch, ip } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "verify")) return json(429, { error: "Too many tries. Please wait a minute; your payment is safe with Razorpay." });
  const k = keys(env);
  if (!k) return json(503, { error: "Payments are not switched on yet." });
  const b = await readJson(req);
  const oid = b && String(b.razorpay_order_id || ""), pid = b && String(b.razorpay_payment_id || ""), sig = b && String(b.razorpay_signature || "");
  if (!b || !ID.test(oid) || !ID.test(pid) || !/^[a-f0-9]{64}$/.test(sig)) return json(400, { error: "That payment reply was not complete." });
  if (!sameSig(signature(oid, pid, k.secret), sig)) return json(400, { error: "We could not confirm this payment. If money left your account, write to " + SUPPORT + " with your payment ID." });
  const [o, p] = await Promise.all([rzp(`/orders/${oid}`, k, { fetchImpl }), rzp(`/payments/${pid}`, k, { fetchImpl })]);
  const item = o.ok && product(String(o.j.notes && o.j.notes.kit || ""));
  if (!item || !p.ok || p.j.order_id !== oid || p.j.amount !== item.paise || o.j.amount !== item.paise || p.j.currency !== "INR") {
    console.error("razorpay verify mismatch", o.status, p.status);
    return json(502, { error: "Your payment reached Razorpay but we could not check it just now. Write to " + SUPPORT + " with your payment ID: " + pid + "." });
  }
  const to = cleanEmail(o.j.notes && o.j.notes.email) || cleanEmail(p.j.email);   // our page's email first; Razorpay's may be void@razorpay.com
  if (p.j.status !== "captured") {
    return json(202, { paid: false, status: p.j.status, payment_id: pid,
      message: "Razorpay has your payment and is confirming it. Once it is confirmed, your kit comes to " + (to || "your email") + " within 24 hours." });
  }
  return json(200, { paid: true, payment_id: pid, kit: item.name, email: to, message: to ? `Payment received for the ${item.name}. ${BY_MAIL}: ${to}.` : `Payment received for the ${item.name}. Write to ${SUPPORT} with your payment ID ${pid} and the email for your kit, and it comes within 24 hours.` });
}

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export function payPage(kit, { env = process.env, nonce = randomBytes(16).toString("base64"), ip } = {}) {
  if (ip && limited(ip, Date.now(), "page", PAGE_LIMIT)) return new Response("Too many requests. Please wait a minute.",
    { status: 429, headers: { "content-type": "text/plain; charset=utf-8", "retry-after": "60" } });
  const p = product(kit), on = !!keys(env);
  if (!p) return new Response(`<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Kit not found · Kalpa exam kits</title></head><body><h1>Kit not found</h1><p><a href="/kits/">See all Kalpa exam kits</a></p></body></html>`,
    { status: 404, headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" } });
  const back = p.page;
  const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>Pay for the ${esc(p.name)} · Kalpa exam kits</title>
<style>
:root{--bg:#fbf8f1;--fg:#2b2118;--mute:#6b5d4f;--panel:#fff;--rule:#d9cdb8;--accent:#2f6b3a;--accent-fg:#fff;--bad:#a3341f;--ok:#2f6b3a}
@media (prefers-color-scheme:dark){:root{--bg:#171310;--fg:#f1e9dc;--mute:#c2b4a2;--panel:#221c17;--rule:#4a3f34;--accent:#8fd19a;--accent-fg:#10210f;--bad:#ff9a85;--ok:#8fd19a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,"Noto Sans","Noto Sans Telugu",sans-serif}
main{max-width:560px;margin:0 auto;padding:20px 16px 40px}h1{font-size:24px;line-height:1.2;margin:8px 0}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:12px;padding:16px;margin:16px 0}
.price{font:700 28px/1.1 ui-monospace,monospace}.mute{color:var(--mute);font-size:14px}
label{display:grid;grid-template-columns:28px 1fr;gap:10px;align-items:center;min-height:44px;font-size:15px}
.field{margin:8px 0 4px}.field .em{display:block;min-height:0;font-weight:700;margin-bottom:4px}
input[type=email]{width:100%;min-height:48px;padding:8px 12px;border:1px solid var(--rule);border-radius:8px;background:var(--bg);color:var(--fg);font:16px/1.4 inherit}
input[type=email][aria-invalid=true]{border-color:var(--bad)}
#emhint{margin:4px 0 8px}
input[type=checkbox]{width:24px;height:24px;margin:0;accent-color:var(--accent)}
button,.back{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;border:0;border-radius:8px;font:700 16px/1.2 inherit;margin-top:12px;text-decoration:none;cursor:pointer}
button{background:var(--accent);color:var(--accent-fg)}button[disabled]{opacity:.5;cursor:not-allowed}
.back{background:transparent;color:var(--accent);border:1px solid var(--accent)}
#msg{min-height:24px;margin-top:12px}#msg.bad,#emhint.bad{color:var(--bad)}#msg.ok{color:var(--ok);font-weight:700}
.skel{height:14px;width:60%;border-radius:6px;background:linear-gradient(90deg,var(--rule),transparent,var(--rule));background-size:200% 100%;animation:s 1.2s infinite}
@keyframes s{to{background-position:-200% 0}}@media (prefers-reduced-motion:reduce){.skel{animation:none}}
</style></head><body><main>
<p class="mute"><a href="${esc(back)}">← Back to the ${esc(p.name)}</a></p>
<h1>Pay for the ${esc(p.name)}</h1>
<div class="card"><p class="price">₹${p.paise / 100}</p><p class="mute">One payment, no expiry. Your kit comes within 24 hours to the email you type below. Payments are handled by Razorpay; we never see your card or UPI PIN.</p>
${on ? `<div class="field"><label class="em" for="email">Email for your kit</label><input type="email" id="email" name="email" autocomplete="email" inputmode="email" maxlength="254" placeholder="you@example.com" aria-describedby="emhint"><p class="mute" id="emhint">Check it carefully: the kit goes only to this address.</p></div>
<label><input type="checkbox" id="age"> I am 18 or older, or I am the parent or guardian buying for a student under 18.</label>
<button id="pay" type="button" disabled>Pay ₹${p.paise / 100} with Razorpay</button>` : `<p id="off"><b>Payments open soon.</b> Please check back shortly.</p>`}
<p id="msg" role="status" aria-live="polite"></p></div>
<p class="mute">Something wrong? Write to ${SUPPORT}. If a kit file fails or a formula is wrong, we fix it within 48 hours or refund in full within 7 days.</p>
<a class="back" href="${esc(back)}">Back to the kit page</a>
</main>
${on ? `<script nonce="${nonce}" src="https://checkout.razorpay.com/v1/checkout.js" defer></script>
<script nonce="${nonce}">
(function(){var kit=${JSON.stringify(kit)},age=document.getElementById("age"),em=document.getElementById("email"),hint=document.getElementById("emhint"),pay=document.getElementById("pay"),msg=document.getElementById("msg"),busy=false,pending=null;
function say(t,cls){msg.className=cls||"";msg.textContent=t}
function wait(){msg.className="";msg.innerHTML='<span class="skel" aria-hidden="true"></span><span class="mute"> Working…</span>'}
function okEmail(){return /^[^\\s@<>()"',;:]{1,64}@[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)+$/.test(em.value.trim())&&em.value.trim().length<=254}
function ready(){pay.disabled=(!pending&&(!age.checked||!okEmail()))||busy}
age.addEventListener("change",ready);em.addEventListener("input",function(){em.removeAttribute("aria-invalid");hint.className="mute";hint.textContent="Check it carefully: the kit goes only to this address.";ready()});
em.addEventListener("blur",function(){if(em.value.trim()&&!okEmail()){em.setAttribute("aria-invalid","true");hint.className="bad";hint.textContent="That email looks incomplete, for example name@gmail.com."}});
function post(u,b){return fetch(u,{method:"POST",signal:AbortSignal.timeout?AbortSignal.timeout(20000):undefined,headers:{"content-type":"application/json"},body:JSON.stringify(b)}).then(function(r){return r.json().catch(function(){return {error:"Unexpected reply. Please try again."}}).then(function(j){j._s=r.status;return j})})}
function done(){busy=false;ready()}
function check(r){pending=null;wait();post("/kits/api/verify",r).then(function(v){busy=false;if(v.paid){pay.remove();age.closest("label").remove();em.closest(".field").remove();say(v.message,"ok")}else if(v.message){pending=r;say(v.message,"");pay.textContent="Check again";ready()}else{var e=v.error||"We could not confirm the payment.",id=r.razorpay_payment_id;say(e.indexOf(id)<0?e+" Your payment ID is "+id+": keep it and write to ${SUPPORT} if the kit does not arrive.":e,"bad")}}).catch(function(){busy=false;pending=r;pay.textContent="Check again";ready();say("Your connection dropped while we confirmed the payment. Your money is safe with Razorpay and the kit still comes to "+em.value.trim()+". Tap Check again when you are back online. Payment ID: "+r.razorpay_payment_id+".","bad")})}
pay.addEventListener("click",function(){if(busy)return;if(pending){busy=true;pay.disabled=true;check(pending);return}if(!age.checked||!okEmail())return;if(!navigator.onLine){say("You seem to be offline. Connect to the internet and try again.","bad");return}
if(typeof Razorpay!=="function"){say("The payment window did not load. Check your internet and reload this page.","bad");return}
busy=true;pay.disabled=true;wait();
post("/kits/api/order",{kit:kit,age:"yes",email:em.value.trim()}).then(function(o){if(o.error||!o.order_id){say(o.error||"Could not start the payment. Nothing was charged.","bad");done();return}
var rz=new Razorpay({key:o.key,amount:o.amount,currency:o.currency,name:o.name,description:o.description,order_id:o.order_id,notes:{kit:kit},prefill:{email:o.email||em.value.trim()},theme:{color:"#2f6b3a"},
modal:{ondismiss:function(){if(busy){say("Payment cancelled. Nothing was charged. You can try again.","");done()}}},
handler:check});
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
