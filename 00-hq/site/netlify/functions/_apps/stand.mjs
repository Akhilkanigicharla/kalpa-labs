// Kalpa QR shop stand, printed and posted (₹399, Hyderabad only; Akhil said yes to the price on 12 Dec 2026).
// The buyer types the shop's name, Google review link and UPI ID (the same three fields as the free stand in Kalpa QR),
// who to send it to and where, ticks the box, and pays with Razorpay. There is no database of buyers: every detail goes in
// the Razorpay order's notes (Razorpay keeps them, Akhil reads them in Payments → the payment → Notes). Our sale record
// (sales.mjs) holds only the payment ID, item and amount, and the Telegram line to Akhil carries no name, phone or address.
// Rules match the draft Shipping and Refund pages (PR 52): Hyderabad only, proof first, posted within 3 working days of
// the buyer's OK, delivery included, full refund until printing starts.
// Routes: GET /apps/stand/ (standPage), POST /apps/api/stand-order (standOrder), POST /apps/api/stand-verify (standVerify).
import { randomBytes, timingSafeEqual } from "node:crypto";
import { product, price, keys, limited, signature, log, SUPPORT, PAGE_LIMIT } from "./pay-core.mjs";
import { recordSale } from "./sales.mjs";

export const ITEM = "qr-stand";
const API = "https://api.razorpay.com/v1";
const ID = /^[A-Za-z0-9_]{6,40}$/;
const VPA = /^[A-Za-z0-9._-]{2,256}@[A-Za-z][A-Za-z0-9]{1,63}$/;       // same rule as Kalpa QR's payload.js
const MAX = 3000;                                                         // input cap for the order body

const json = (status, obj) => new Response(JSON.stringify(obj), {
  status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "x-content-type-options": "nosniff" } });
const same = (a, b) => { const x = Buffer.from(String(a)), y = Buffer.from(String(b)); return x.length === y.length && timingSafeEqual(x, y); };
// One line, no control characters, no angle brackets (the details are read by people and by a print shop, never as HTML).
const line = (v, n) => String(v ?? "").normalize("NFC").replace(/[\u0000-\u001f\u007f<>]/g, " ").replace(/\s+/g, " ").trim().slice(0, n);

async function readJson(req) {
  if (!(req.headers.get("content-type") || "").includes("application/json")) return null;
  if (Number(req.headers.get("content-length") || 0) > MAX) return null;
  const t = await req.text();
  if (t.length > MAX) return null;
  try { const v = JSON.parse(t); return v && typeof v === "object" ? v : null; } catch { return null; }
}

async function rzp(path, k, { method = "GET", body, fetchImpl = fetch } = {}) {
  try {
    const r = await fetchImpl(`${API}${path}`, { method, signal: AbortSignal.timeout(8000),
      headers: { authorization: "Basic " + Buffer.from(`${k.id}:${k.secret}`).toString("base64"), "content-type": "application/json" },
      body: body ? JSON.stringify(body) : undefined });
    return { ok: r.ok, status: r.status, j: await r.json().catch(() => ({})) };
  } catch { return { ok: false, status: 0, j: {} }; }
}

// A Google review link: https, on a Google host (the "Ask for reviews" share link is g.page/r/... or a maps.app.goo.gl short link).
const REVIEW_HOSTS = /^(g\.page|maps\.app\.goo\.gl|goo\.gl|search\.google\.com|www\.google\.com|google\.com|maps\.google\.com|www\.google\.co\.in|google\.co\.in)$/;

// Every field the print and the post need, checked the same way here and in the page. Returns {ok, f} or {ok:false, field, error}.
export function checkStand(b) {
  b = b || {};
  const shop = line(b.shop, 40);
  if (shop.length < 2) return { ok: false, field: "shop", error: "Type the shop's name as it should appear on the stand." };
  const review = String(b.review ?? "").trim();
  let u = null;
  try { u = new URL(review); } catch { u = null; }
  if (!u || u.protocol !== "https:" || !REVIEW_HOSTS.test(u.hostname) || review.length > 250 || /\s/.test(review))
    return { ok: false, field: "review", error: "Paste the review link from Google Business Profile (it starts with https://g.page/ or https://maps.app.goo.gl/)." };
  const vpa = String(b.vpa ?? "").trim().toLowerCase();
  if (!VPA.test(vpa) || vpa.length > 100) return { ok: false, field: "vpa", error: "Type the shop's UPI ID, like shopname@okaxis." };
  const name = line(b.name, 60);
  if (name.length < 2) return { ok: false, field: "name", error: "Type the name of the person who will receive the stand." };
  const digits = String(b.phone ?? "").replace(/[\s()-]/g, "").replace(/^(\+91|0091|91(?=\d{10}$)|0(?=\d{10}$))/, "");
  if (!/^[6-9]\d{9}$/.test(digits)) return { ok: false, field: "phone", error: "Type a 10-digit Indian mobile number for the courier." };
  const email = String(b.email ?? "").trim().toLowerCase();
  if (email.length > 120 || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return { ok: false, field: "email", error: "Type an email address. The print proof and tracking number go there." };
  const address = line(b.address, 200);
  if (address.length < 10) return { ok: false, field: "address", error: "Type the full address: shop or house number, street and area." };
  const pin = String(b.pin ?? "").replace(/\s/g, "");
  if (!/^\d{6}$/.test(pin)) return { ok: false, field: "pin", error: "Type the 6-digit PIN code." };
  if (!pin.startsWith("500")) return { ok: false, field: "pin", error: "We deliver only in Hyderabad for now (PIN codes starting 500)." };
  return { ok: true, f: { shop, review, vpa, name, phone: digits, email, address, pin } };
}

export const standLive = (env) => !!keys(env);

export async function standOrder(req, { env = process.env, fetchImpl = fetch, ip } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "stand-order", 10)) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  const p = product(ITEM);
  if (!p) return json(404, { error: "Not found." });
  if (!p.on_sale) return json(409, { error: p.off || "Printed stands open soon." });
  const k = keys(env);
  if (!k) return json(503, { error: "Payments are not switched on yet. Please try again later." });
  const b = await readJson(req);
  if (!b) return json(400, { error: "That order was not complete. Please reload the page and try again." });
  const c = checkStand(b);
  if (!c.ok) return json(400, { field: c.field, error: c.error });
  if (b.agree !== "yes") return json(400, { field: "agree", error: "Please tick the box first." });
  const f = c.f;
  const receipt = `stand-${Date.now().toString(36)}`;
  // Razorpay notes: at most 15 keys of 256 characters each; every value here is capped well under that.
  const r = await rzp("/orders", k, { method: "POST", fetchImpl, body: { amount: p.amount, currency: p.currency, receipt,
    notes: { item: ITEM, item_name: p.name, age_consent: "yes", shop: f.shop, review: f.review, vpa: f.vpa,
      name: f.name, phone: f.phone, email: f.email, address: f.address, pin: f.pin } } });
  if (!r.ok || !ID.test(r.j.id || "") || r.j.amount !== p.amount) {
    console.error("razorpay stand order failed", r.status, r.j && r.j.error && r.j.error.code);
    log("order_failed", { item: ITEM, status: r.status });
    return json(502, { error: "We could not start the payment. Nothing was charged. Please try again in a minute." });
  }
  log("order", { item: ITEM, status: 200 });
  return json(200, { order_id: r.j.id, amount: p.amount, currency: p.currency, key: k.id, name: "Kalpa Labs", description: p.name,
    prefill: { name: f.name, email: f.email, contact: f.phone } });
}

const maskEmail = (e) => { const [u, d] = String(e || "").split("@"); return u && d ? `${u.slice(0, 2)}***@${d}` : "your email"; };

export async function standVerify(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "stand-verify", 20)) return json(429, { error: "Too many tries. Please wait a minute; your payment is safe with Razorpay." });
  const k = keys(env), p = product(ITEM);
  if (!k || !p) return json(503, { error: "Payments are not switched on yet." });
  const b = await readJson(req);
  const oid = b && String(b.razorpay_order_id || ""), pid = b && String(b.razorpay_payment_id || ""), sig = b && String(b.razorpay_signature || "");
  if (!b || !ID.test(oid) || !ID.test(pid) || !/^[a-f0-9]{64}$/.test(sig)) return json(400, { error: "That payment reply was not complete." });
  if (!same(signature(oid, pid, k.secret), sig)) return json(400, { error: `We could not confirm this payment. If money left your account, write to ${SUPPORT} with your payment ID.` });
  const [o, pay] = await Promise.all([rzp(`/orders/${oid}`, k, { fetchImpl }), rzp(`/payments/${pid}`, k, { fetchImpl })]);
  const notes = (o.ok && o.j.notes) || {};
  if (notes.item !== ITEM || !pay.ok || pay.j.order_id !== oid || pay.j.amount !== p.amount || o.j.amount !== p.amount || pay.j.currency !== p.currency) {
    log("verify_mismatch", { item: ITEM, pid, status: 502 });
    return json(502, { error: `Your payment reached Razorpay but we could not check it just now. Write to ${SUPPORT} with your payment ID: ${pid}.` });
  }
  if (pay.j.status !== "captured") {
    log("verify_pending", { item: ITEM, pid, status: pay.j.status });
    return json(202, { paid: false, payment_id: pid,
      message: `Razorpay has your payment and is confirming it. Tap "Check again" in a minute, or write to ${SUPPORT} with your payment ID: ${pid}.` });
  }
  await recordSale({ pid, item: ITEM, provider: "razorpay", amount: p.amount, currency: p.currency, mode: k.mode }, { store, env, fetchImpl, now, alertMs: 1500 });
  log("stand_ordered", { pid, status: 200 });
  return json(200, { paid: true, payment_id: pid, shop: line(notes.shop, 40), email: maskEmail(notes.email),
    message: `Order placed for ${line(notes.shop, 40)}. Payment ID: ${pid}.` });
}

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export function standPage({ env = process.env, nonce = randomBytes(16).toString("base64"), ip } = {}) {
  if (ip && limited(ip, Date.now(), "page", PAGE_LIMIT)) return new Response("Too many requests. Please wait a minute.",
    { status: 429, headers: { "content-type": "text/plain; charset=utf-8", "retry-after": "60" } });
  const p = product(ITEM);
  const on = !!(p && p.on_sale && standLive(env)), cost = p ? price(p) : "";
  const field = (id, label, attrs, hint = "") => `<label for="${id}">${label}</label><input id="${id}" name="${id}" ${attrs} aria-describedby="${id}-e${hint ? ` ${id}-h` : ""}">`
    + (hint ? `<p class="hint" id="${id}-h">${hint}</p>` : "") + `<p class="err" id="${id}-e" aria-live="polite"></p>`;
  const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>Order a printed QR shop stand · Kalpa Labs</title>
<meta name="description" content="A printed table stand with your shop's Google review code and UPI code, posted to you in Hyderabad.">
<link rel="stylesheet" href="/apps/tokens.css"><link rel="stylesheet" href="/tap.css">
<style>
@font-face{font-family:"Rozha One";src:url(/fonts/rozha-one-latin-400-normal.woff) format("woff");font-weight:400;font-display:swap}
@font-face{font-family:"Anek Latin";src:url(/fonts/anek-latin-latin-600-normal.woff) format("woff");font-weight:400 600;font-display:swap}
@font-face{font-family:"Anek Latin";src:url(/fonts/anek-latin-latin-700-normal.woff) format("woff");font-weight:700;font-display:swap}
*{box-sizing:border-box}[hidden]{display:none!important}body{margin:0;background:var(--bg);color:var(--fg);font:400 16px/1.55 var(--f-body)}
main{max-width:560px;margin:0 auto;padding:20px 16px 40px}h1,h2{font-family:var(--f-display);font-weight:400;line-height:1.2;margin:8px 0}h1{font-size:28px}h2{font-size:22px}
a{color:var(--accent)}.card{background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-l);box-shadow:var(--shadow);padding:16px;margin:16px 0}
.price{font:700 28px/1.1 var(--f-mono)}.mute,.hint{color:var(--muted);font-size:15px}.hint{margin:4px 0 0}
label{display:block;font-weight:600;margin-top:16px}
input[type=text],input[type=email],input[type=tel],input[type=url],textarea{width:100%;min-height:48px;padding:12px;border:1px solid var(--rule);border-radius:var(--r-m);background:var(--bg);color:var(--fg);font:400 16px/1.3 var(--f-body)}
textarea{min-height:96px;resize:vertical}[aria-invalid=true]{border-color:var(--bad)}
label.tick{display:grid;grid-template-columns:28px 1fr;gap:12px;align-items:center;min-height:44px;font-weight:400;font-size:15px}
input[type=checkbox]{width:24px;height:24px;margin:0;accent-color:var(--accent)}
.err{color:var(--bad);font-size:15px;margin:4px 0 0;min-height:0}.err:empty{display:none}
button,.btn{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;border:1px solid var(--accent);border-radius:var(--r-m);font:700 16px/1.2 var(--f-body);margin-top:16px;text-decoration:none;cursor:pointer}
button.primary,.btn.primary{background:var(--accent);color:var(--accent-fg)}.btn{background:transparent;color:var(--accent)}button[disabled]{opacity:.5;cursor:not-allowed}
#msg{min-height:24px;margin-top:12px}.bad{color:var(--bad)}.done{border-color:var(--ok)}
.done .mark{display:inline-grid;place-items:center;width:44px;height:44px;border-radius:50%;background:var(--ok);color:var(--accent-fg);font:700 24px/1 var(--f-body)}
ul{padding-left:20px;margin:8px 0}li{margin:4px 0}
.links{display:flex;flex-wrap:wrap;gap:0 16px;margin:16px 0 0}.links a{display:inline-flex;align-items:center;min-height:44px}
.skel{display:inline-block;height:14px;width:40%;border-radius:4px;background:linear-gradient(90deg,var(--rule),transparent,var(--rule));background-size:200% 100%;animation:s 1.2s infinite}
@keyframes s{to{background-position:-200% 0}}@media (prefers-reduced-motion:reduce){.skel{animation:none}}
</style></head><body><main>
<p class="mute"><a href="/apps/qr/">← Back to Kalpa QR</a></p>
<h1>Printed QR shop stand</h1>
<div class="card" id="buy"><p class="price">${esc(cost)}</p>
<p>${esc(p ? p.what : "")}</p>
<ul><li>Hyderabad only for now. Delivery is included.</li><li>We email you a print proof first. Nothing is printed until you reply OK.</li>
<li>We post it within 3 working days of your OK. It usually arrives about 2 working days later.</li>
<li>Full refund until printing starts.</li></ul>
${on ? `<form id="f" novalidate>
<h2>On the stand</h2>
${field("shop", "Shop name", 'type="text" maxlength="40" autocomplete="organization" required')}
${field("review", "Google review link", 'type="url" inputmode="url" maxlength="250" autocapitalize="none" spellcheck="false" placeholder="https://g.page/r/..." required', "Google Business Profile → Ask for reviews → copy the link.")}
${field("vpa", "Shop's UPI ID", 'type="text" maxlength="100" autocapitalize="none" spellcheck="false" placeholder="shopname@okaxis" required', "The stand's UPI code works in any UPI app.")}
<h2>Deliver to</h2>
${field("name", "Name", 'type="text" maxlength="60" autocomplete="name" required')}
${field("phone", "Mobile number", 'type="tel" inputmode="tel" maxlength="16" autocomplete="tel" required', "For the courier only.")}
${field("email", "Email", 'type="email" inputmode="email" maxlength="120" autocomplete="email" autocapitalize="none" spellcheck="false" required', "The print proof and tracking number go here.")}
<label for="address">Address</label><textarea id="address" name="address" maxlength="200" autocomplete="street-address" aria-describedby="address-e" required></textarea><p class="err" id="address-e" aria-live="polite"></p>
${field("pin", "PIN code", 'type="text" inputmode="numeric" maxlength="6" autocomplete="postal-code" placeholder="500001" required')}
<p class="links"><a href="/terms">Terms</a><a href="/refunds">Refund policy</a><a href="/shipping">Delivery policy</a><a href="/privacy">Privacy notice</a></p>
<label class="tick"><input type="checkbox" id="agree"><span>I am 18 or older, and I agree to the Terms, Refund policy and Delivery policy above.</span></label>
<p class="err" id="agree-e" aria-live="polite"></p>
<p class="mute">Your details go to Razorpay with the payment so we can print and post this stand. We use them only for this order.</p>
<button id="pay" class="primary" type="submit">Pay ${esc(cost)} with Razorpay</button>
</form>` : `<p id="off"><b>${esc((p && p.off) || "Printed stands open soon.")}</b></p><a class="btn primary" href="/apps/qr/">Make your stand free in Kalpa QR</a>`}
<p id="msg" role="status" aria-live="polite"></p></div>
<section class="card done" id="done" hidden aria-labelledby="doneH">
<p><span class="mark" aria-hidden="true">✓</span></p><h2 id="doneH" tabindex="-1">Order placed</h2>
<p id="doneWhat"></p>
<ul><li>Next: a print proof reaches <b id="doneMail"></b>. Reply OK, or tell us what to change.</li>
<li>Receipt: Razorpay emails it to you.</li><li>Your payment ID: <b id="donePid"></b>. Keep it for any question.</li></ul>
<a class="btn" href="/apps/qr/">Back to Kalpa QR</a></section>
<p class="mute">Questions? Write to ${SUPPORT}.</p>
</main>
<script nonce="${nonce}" src="/tap.js" defer></script>
${on ? `<script nonce="${nonce}" src="https://checkout.razorpay.com/v1/checkout.js" defer></script>
<script nonce="${nonce}">
(function(){var f=document.getElementById("f"),pay=document.getElementById("pay"),msg=document.getElementById("msg"),busy=false,pending=null,KEY="kalpa-stand-draft";
var names=["shop","review","vpa","name","phone","email","address","pin"];
function say(t,c){msg.className=c||"";msg.textContent=t}
function wait(){msg.className="";var k=document.createElement("span");k.className="skel";k.setAttribute("aria-hidden","true");var w=document.createElement("span");w.className="mute";w.textContent=" Working…";msg.replaceChildren(k,w)}
function post(u,b){return fetch(u,{method:"POST",signal:AbortSignal.timeout?AbortSignal.timeout(20000):undefined,headers:{"content-type":"application/json"},body:JSON.stringify(b)}).then(function(r){return r.json().catch(function(){return {error:"Unexpected reply. Please try again."}})})}
function err(n,t){var i=document.getElementById(n),e=document.getElementById(n+"-e");if(e)e.textContent=t||"";if(i&&i.type!=="checkbox")i.setAttribute("aria-invalid",t?"true":"false");if(t&&i)i.focus()}
function clear(){names.concat("agree").forEach(function(n){err(n,"")})}
/* autosave on this phone only, so a dropped connection or a reload keeps what was typed; cleared once the order is placed */
try{var d=JSON.parse(sessionStorage.getItem(KEY)||"{}");names.forEach(function(n){if(d[n])f[n].value=d[n]})}catch(e){}
f.addEventListener("input",function(){var d={};names.forEach(function(n){d[n]=f[n].value});try{sessionStorage.setItem(KEY,JSON.stringify(d))}catch(e){}});
names.forEach(function(n){f[n].addEventListener("blur",function(){if(f[n].value.trim()&&document.getElementById(n+"-e").textContent)err(n,"")})});
function placed(v){try{sessionStorage.removeItem(KEY)}catch(e){}document.getElementById("buy").hidden=true;
 document.getElementById("doneWhat").textContent="Your stand for "+v.shop+" is ordered.";document.getElementById("doneMail").textContent=v.email;
 document.getElementById("donePid").textContent=v.payment_id;var d=document.getElementById("done");d.hidden=false;document.getElementById("doneH").focus()}
function check(r){pending=null;wait();post("/apps/api/stand-verify",r).then(function(v){busy=false;
 if(v.paid){placed(v)}else if(v.message){pending=r;say(v.message,"");pay.textContent="Check again";pay.disabled=false}
 else{say(v.error||"We could not confirm the payment. Write to ${SUPPORT} with your payment ID: "+r.razorpay_payment_id,"bad");pay.disabled=false}})
 .catch(function(){busy=false;pending=r;say("Network problem while confirming. Your payment ID is "+r.razorpay_payment_id+". Tap Check again, or write to ${SUPPORT}.","bad");pay.textContent="Check again";pay.disabled=false})}
f.addEventListener("submit",function(ev){ev.preventDefault();if(busy)return;if(pending){busy=true;pay.disabled=true;check(pending);return}
 clear();if(!document.getElementById("agree").checked){err("agree","Please tick the box first.");return}
 if(!navigator.onLine){say("You seem to be offline. Connect to the internet and try again. What you typed is kept.","bad");return}
 if(typeof Razorpay!=="function"){say("The payment window did not load. Check your internet and reload this page. What you typed is kept.","bad");return}
 var b={agree:"yes"};names.forEach(function(n){b[n]=f[n].value});busy=true;pay.disabled=true;wait();
 post("/apps/api/stand-order",b).then(function(o){if(o.field){busy=false;pay.disabled=false;say("");err(o.field,o.error);return}
  if(o.error||!o.order_id){busy=false;pay.disabled=false;say(o.error||"Could not start the payment. Nothing was charged.","bad");return}
  var rz=new Razorpay({key:o.key,amount:o.amount,currency:o.currency,name:o.name,description:o.description,order_id:o.order_id,prefill:o.prefill,notes:{item:"qr-stand"},theme:{color:"#2f6b3a"},
   modal:{ondismiss:function(){if(busy){busy=false;pay.disabled=false;say("Payment cancelled. Nothing was charged. What you typed is kept.","")}}},handler:check});
  rz.on("payment.failed",function(e){var d=e&&e.error&&e.error.description;busy=false;pay.disabled=false;say("Payment failed"+(d?": "+d:"")+". Nothing was charged for this try.","bad")});
  rz.open()}).catch(function(){busy=false;pay.disabled=false;say("Network problem. Nothing was charged. Please try again.","bad")})});
})();
</script>` : ""}
</body></html>`;
  const csp = ["default-src 'none'", `script-src 'nonce-${nonce}' https://checkout.razorpay.com`, "style-src 'self' 'unsafe-inline' https://checkout.razorpay.com",
    "img-src 'self' data: https://*.razorpay.com", "font-src 'self' https://*.razorpay.com", "connect-src 'self' https://*.razorpay.com",
    "frame-src https://api.razorpay.com https://checkout.razorpay.com", "base-uri 'none'", "form-action 'none'", "object-src 'none'", "frame-ancestors 'none'"].join("; ");
  return new Response(html, { status: 200, headers: {
    "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "content-security-policy": csp, "x-robots-tag": "noindex",
    "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "x-frame-options": "DENY",
    "strict-transport-security": "max-age=31536000", "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=(self \"https://api.razorpay.com\" \"https://checkout.razorpay.com\")" } });
}
