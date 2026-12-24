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
import { opsAlert } from "./alert.mjs";
import { kitLinks, mailOn } from "./deliver.mjs";
import { STEPS } from "./steps.mjs";

const API = "https://api.razorpay.com/v1";
export const SUPPORT = "hustlerlobo29@gmail.com"; // support email Akhil chose for kit buyers (4 Dec 2026)
export const TERMS_VERSION = "draft-0.3-2026-12-13"; // legal read 13 Dec: the pay box also accepts the Terms, Refund and Delivery pages
export const BY_MAIL = "Your kit comes to this email within 24 hours";
// Audit 17 Dec 2026 (eng 119): an apostrophe is valid in an email's local part (o'neil@company.in), so it is allowed; the
// address only ever travels as JSON and is shown with textContent.
const EMAIL = /^[^\s@<>()",;:]{1,64}@[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$/; // input capped at 254 chars before this test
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

// Live keys take real money, so live sales stay closed ("Payments open soon", order/verify 503) until BOTH
// RAZORPAY_WEBHOOK_SECRET is set (without the webhook a buyer who closes the tab before the verify call would
// pay and get no kit) AND Akhil turns sales on with the Netlify env var KIT_SALES=on after he has tested one
// real sale himself (his yes, 17 Dec 2026). Any other KIT_SALES value, or none, keeps live sales closed. 24 Dec 2026: and the shop must be open to the public
// (catalog public_sales, from shop.json "checkout"), checked here on the server; the webhook passes open=true so a paid order is always delivered. Test keys need none of this.
export const salesSwitch = (env) => String(env.KIT_SALES || "").trim().toLowerCase();
export function keys(env, open = CATALOG.public_sales !== false) {
  const id = (env.RAZORPAY_KEY_ID || "").trim(), secret = (env.RAZORPAY_KEY_SECRET || "").trim();
  if (!/^rzp_(test|live)_[A-Za-z0-9]+$/.test(id) || !secret) return null;
  const mode = id.startsWith("rzp_live_") ? "live" : "test";
  if (mode === "live" && (!open || !String(env.RAZORPAY_WEBHOOK_SECRET || "").trim() || salesSwitch(env) !== "on")) return null;
  return { id, secret, mode };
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

export async function rzp(path, k, { method = "GET", body, fetchImpl = fetch, timeoutMs = 8000 } = {}) {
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
  if (b.website) return json(400, { error: "That did not go through. Nothing was charged. Please press the button once more." });   // honeypot: a hidden field people never see or fill (eng 122)
  if (b.age !== "yes") return json(400, { error: "Please tick the box first (18+ or parent/guardian, and the terms)." });
  const email = cleanEmail(b.email);
  if (!email) return json(400, { error: "Please type the email where we should send your kit." });
  const receipt = `kit-${b.kit}-${Date.now().toString(36)}`.slice(0, 40);
  const r = await rzp("/orders", k, { method: "POST", fetchImpl, body: {
    amount: p.paise, currency: "INR", receipt, notes: { kit: b.kit, kit_name: p.name, age_consent: "yes", terms_accepted: TERMS_VERSION, accepted_at: new Date().toISOString(), delivery: "email", email } } });
  if (!r.ok || !ID.test(r.j.id || "") || r.j.amount !== p.paise) {
    console.error(JSON.stringify({ ev: "kit_order_fail", status: r.status, code: (r.j && r.j.error && r.j.error.code) || null }));   // one JSON line, no PII (eng 52)
    return json(502, { error: "We could not start the payment. Nothing was charged. Please try again in a minute." });
  }
  return json(200, { order_id: r.j.id, amount: p.paise, currency: "INR", key: k.id, name: "Kalpa Labs", description: p.name, email });
}

export async function verifyPayment(req, { env = process.env, fetchImpl = fetch, ip, alert = opsAlert } = {}) {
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
  // The order's amount was set by our own server (with our secret) from the catalog at the time, so the payment is checked
  // against the order, not today's catalog: a buyer who paid just before a price change is still paid (Payments case 18).
  if (!item || !p.ok || p.j.order_id !== oid || !Number.isInteger(o.j.amount) || o.j.amount <= 0 || p.j.amount !== o.j.amount || p.j.currency !== "INR") {
    console.error(JSON.stringify({ ev: "kit_verify_mismatch", order: o.status, payment: p.status }));
    await alert("kit_verify_mismatch", { env, fetchImpl });   // a paid buyer may be waiting: tell Akhil (no buyer data in the line)
    return json(502, { error: "Your payment reached Razorpay but we could not check it just now. Write to " + SUPPORT + " with your payment ID: " + pid + "." });
  }
  const to = cleanEmail(o.j.notes && o.j.notes.email) || cleanEmail(p.j.email);   // our page's email first; Razorpay's may be void@razorpay.com
  if (p.j.status !== "captured") {
    return json(202, { paid: false, status: p.j.status, payment_id: pid,
      message: "Razorpay has your payment and is confirming it. Once it is confirmed, your kit comes to " + (to || "your email") + " within 24 hours." });
  }
  // Automatic delivery (deliver.mjs): with a link set for this kit the buyer gets it on this page at once, and by email
  // too when the mailer is on. Without one the kit still goes out by hand within 24 hours, and the page says so plainly.
  const links = kitLinks(String(o.j.notes.kit), env), ready = links.length > 0;
  const message = ready
    ? `Payment received. Your ${item.name} is ready: open it with the button below.` + (to && mailOn(env) ? ` We are also emailing the link to ${to}.` : "")
    : to ? `Payment received for the ${item.name}. ${BY_MAIL}: ${to}.` : `Payment received for the ${item.name}. Write to ${SUPPORT} with your payment ID ${pid} and the email for your kit, and it comes within 24 hours.`;
  return json(200, { paid: true, payment_id: pid, kit: item.name, amount: o.j.amount, email: to, delivery: ready ? "ready" : "by_hand", links, message });
}

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// Kalpa design system on the pay page (audit 17 Dec 2026, polish 4/10, fonts 9, tap 3): the token values of
// 00-hq/design/tokens.css (a test keeps them equal), the shop's self-hosted fonts under /kits/fonts/ and the Kalpa tap
// feedback (/kits/tap.css + /kits/tap.js, loaded with the page's nonce). The page itself still works if they fail to load.
const FONTS = [["Rozha One", 400, "rozha-one-latin-400-normal.woff", "woff"], ["Anek Latin", 400, "anek-latin-latin-400-normal.woff2", "woff2"],
  ["Anek Latin", 600, "anek-latin-latin-600-normal.woff", "woff"], ["Anek Latin", 700, "anek-latin-latin-700-normal.woff", "woff"],
  ["JetBrains Mono", 600, "jetbrains-mono-latin-600-normal.woff2", "woff2"]];
const FONT_CSS = FONTS.map(([f, w, file, fmt]) => `@font-face{font-family:"${f}";src:url(/kits/fonts/${file}) format("${fmt}");font-weight:${w};font-display:swap}`).join("")
  + [[400, "noto-sans-telugu-telugu-400-normal.woff2"], [600, "noto-sans-telugu-telugu-600-normal.woff2"]].map(([w, file]) =>
    `@font-face{font-family:"Noto Sans Telugu";src:url(/kits/fonts/${file}) format("woff2");font-weight:${w === 400 ? "400" : "500 700"};font-display:swap;unicode-range:U+0C00-0C7F,U+200C-200D,U+25CC}`).join("");
// Pro design pass 18 Dec 2026 (00-hq/design/PRO-PASS-2026-12-18.md rule 8): a checkout modelled on Stripe Checkout and
// Razorpay's hosted page: order summary first, one form, one full-width pay button that says why it is off, a trust row.
// Every rule the page needs is in this <style>, so it never falls back to a serif or to browser-default controls.
const STYLE = `${FONT_CSS}
:root{--bg:#F2EEE3;--panel:#FCFAF4;--fg:#1E2A1F;--muted:#5A6152;--rule:#DCD5C3;--soft:#E9E3D3;--accent:#2F6A3A;--accent-fg:#FFFFFF;--gold:#C38E12;--ok:#2C7A43;--warn:#A06400;--bad:#B13A2D;--leaf:#5E9E4C;--bark:#6B4226;
--f-display:"Rozha One","Noto Serif",Georgia,serif;--f-body:"Anek Latin","Anek Telugu",ui-sans-serif,system-ui,sans-serif;--f-mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;--r-s:8px;--r-m:12px;--r-l:18px}
@media (prefers-color-scheme:dark) and (max-width:0px){:root{--bg:#0F1912;--panel:#16231A;--fg:#ECE7D8;--muted:#A8B39B;--rule:#2A3A2D;--soft:#1D2C21;--accent:#8FCB8C;--accent-fg:#0F1912;--gold:#E8B64A;--ok:#6FD08F;--warn:#E8B64A;--bad:#F07A6B;--leaf:#8FCB8C;--bark:#C08A5E;color-scheme:dark}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 var(--f-body);overflow-wrap:anywhere;-webkit-font-smoothing:antialiased}
button,input{font:inherit;color:inherit}
a{color:var(--accent);text-underline-offset:3px;text-decoration-thickness:1px}
a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.ic{width:20px;height:20px;flex:none;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round}
.bar{background:var(--panel);border-bottom:1px solid var(--rule)}
.bar>div{max-width:560px;margin:0 auto;padding:0 20px;min-height:56px;display:flex;align-items:center;justify-content:space-between;gap:12px}
.brand{display:inline-flex;align-items:center;gap:8px;min-height:44px;color:var(--fg);text-decoration:none;font-weight:700;font-size:17px}
.logo{width:28px;height:28px;flex:none}.logo .k1{fill:var(--accent)}.logo .k2{fill:var(--leaf)}.logo .k3{fill:var(--gold)}.logo .k4{fill:var(--bark)}
.secure{display:inline-flex;align-items:center;gap:4px;font-size:14px;font-weight:600;color:var(--muted)}.secure .ic{width:16px;height:16px}
main{max-width:560px;margin:0 auto;padding:8px 20px 64px}
h1{font:400 28px/1.2 var(--f-display);margin:12px 0 16px;text-wrap:balance}
h2{font:400 24px/1.2 var(--f-display);margin:4px 0 8px}
p{margin:12px 0}
.te{display:block;font-family:"Noto Sans Telugu",var(--f-body);color:var(--muted);font-size:15px;font-weight:400}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-m);padding:20px;margin:16px 0;box-shadow:0 1px 0 color-mix(in srgb,var(--fg) 6%,transparent),0 10px 24px -18px color-mix(in srgb,var(--accent) 55%,transparent)}
.lbl{margin:0 0 8px;font:600 13px/1 var(--f-mono);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.item{margin:0;font-weight:700;font-size:18px;line-height:1.3}
.ticks{list-style:none;margin:12px 0 0;padding:0}.ticks li{display:flex;gap:8px;margin:8px 0;font-size:15px}.ticks .ic{color:var(--ok);margin-top:1px}
.total{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:16px 0 0;padding-top:16px;border-top:1px solid var(--rule)}
.total span{font-weight:600}
.price{font:600 32px/1 var(--f-mono);font-variant-numeric:tabular-nums;margin:0;white-space:nowrap}
.mute{color:var(--muted);font-size:15px}.sum .mute{margin:12px 0 0}
.top{display:inline-flex;align-items:center;gap:4px;min-height:44px;font-size:15px;font-weight:600;text-decoration:none}
.testmode{border:2px dashed var(--warn);color:var(--fg);border-radius:var(--r-s);padding:8px 12px;font-weight:700;font-size:15px}
label{display:grid;grid-template-columns:24px 1fr;gap:12px;align-items:center;min-height:44px;font-size:15px}
.field{margin:0 0 16px}.field .em{display:block;min-height:0;font-weight:700;font-size:16px;margin-bottom:8px}
input[type=email]{display:block;width:100%;min-height:48px;padding:12px 16px;border:1px solid var(--rule);border-radius:var(--r-m);background:var(--bg);color:var(--fg);font:16px/1.4 var(--f-body);-webkit-appearance:none;appearance:none;transition:border-color .15s cubic-bezier(.2,.8,.2,1)}
input[type=email]::placeholder{color:var(--muted);opacity:1}
input[type=email]:focus{border-color:var(--accent)}
input[type=email][aria-invalid=true]{border-color:var(--bad)}
#emhint{margin:8px 0 0;font-size:14px}.hp{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}
.chk{padding:12px 16px;border:1px solid var(--rule);border-radius:var(--r-m);background:var(--bg);cursor:pointer}
.links{display:flex;flex-wrap:wrap;gap:0 16px;margin:0 0 4px}.links a{display:inline-flex;align-items:center;min-height:44px;color:var(--accent)}
.chk:has(#age:checked){border-color:var(--accent)}
input[type=checkbox]{width:22px;height:22px;margin:0;accent-color:var(--accent);cursor:pointer}
button,.back,.go{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:52px;border:1px solid transparent;border-radius:var(--r-m);font:700 17px/1.2 var(--f-body);margin-top:16px;text-decoration:none;cursor:pointer;padding:12px 20px;text-align:center;transition:background-color .15s cubic-bezier(.2,.8,.2,1),transform .15s cubic-bezier(.2,.8,.2,1)}
button,.go{background:var(--accent);color:var(--accent-fg)}
@media (hover:hover){button:not([disabled]):hover,.go:hover{background:color-mix(in srgb,var(--accent) 88%,var(--fg))}}
button:not([disabled]):active,.go:active{transform:scale(.98)}
button[disabled]{background:var(--soft);color:var(--muted);border-color:var(--rule);cursor:not-allowed}
.alt{background:transparent;color:var(--accent);border-color:var(--accent)}
.back{display:inline-flex;width:auto;min-height:44px;margin-top:8px;padding:0;background:none;color:var(--accent);font-size:15px;font-weight:600}
.why{display:none;margin:8px 0 0;font-size:14px;color:var(--muted);text-align:center}.why span{display:none}.why .w0{display:inline}
#pay:disabled+.why{display:block}#pay[hidden]+.why,#buy:has(.skel) .why,#buy:has(#form[hidden]) .why{display:none}
#buy:has(#age:checked) .why .w0{display:none}#buy:has(#age:checked) .why .w2{display:inline}
#buy:has(#email:not(:placeholder-shown)):has(#age:not(:checked)) .why .w0{display:none}#buy:has(#email:not(:placeholder-shown)):has(#age:not(:checked)) .why .w1{display:inline}
.trust{display:flex;align-items:center;justify-content:center;gap:8px;margin:16px 0 0;font-size:14px;font-weight:600;color:var(--muted)}.trust .ic{width:16px;height:16px;color:var(--ok)}
.fine{margin:8px 0 0;font-size:14px;color:var(--muted);text-align:center}
#off{margin:0;padding:12px 16px;border-radius:var(--r-s);background:var(--soft)}
#msg{min-height:24px;margin:12px 0 0}#msg:empty{min-height:0;margin:0}#msg.bad,#emhint.bad{color:var(--bad)}#msg.ok{color:var(--ok);font-weight:700}
.done .tick{display:flex;align-items:center;justify-content:center;width:56px;height:56px;border-radius:50%;background:var(--ok);color:var(--bg);font-size:32px;font-weight:700;margin:0 0 8px}
.done dl{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;margin:12px 0}.done dt{color:var(--muted)}.done dd{margin:0;font-weight:600;font-variant-numeric:tabular-nums}
.skel{display:inline-block;height:14px;width:60%;border-radius:6px;background:linear-gradient(90deg,var(--rule),var(--soft),var(--rule));background-size:200% 100%;animation:s 1.2s infinite}
@keyframes s{to{background-position:-200% 0}}@media (prefers-reduced-motion:reduce){.skel{animation:none}*{transition:none!important}}
.hand{border:2px solid var(--warn);border-radius:var(--r-s);padding:4px 12px;margin:12px 0}
.help{margin:24px 0 0;padding-top:16px;border-top:1px solid var(--rule)}
[hidden]{display:none!important}`;

// One icon style (24 px grid, 1.75 stroke, round caps) and the Kalpavruksha mark, drawn inline: no extra request.
const ic = (d) => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="${d}"/></svg>`;
const LOCK = ic("M7 10.5V8a5 5 0 0 1 10 0v2.5M5.5 10.5h13a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1h-13a1 1 0 0 1-1-1v-8a1 1 0 0 1 1-1z");
const TICK = ic("M4.5 12.5l4.5 4.5L19.5 7");
const BACK = ic("M15 5.5L8.5 12l6.5 6.5");
// Kalpa Labs mark, the same as the home page header (UI pass 23 Dec 2026)
const LOGO = '<svg class="logo" viewBox="0 0 32 32" aria-hidden="true" focusable="false"><rect width="32" height="32" rx="9" fill="currentColor"/><path d="M16 25V14m0 3c-3-1-5-3.5-5-7 3 .3 5 2.3 5 5m0 2c3-1 5-3.5 5-7-3 .3-5 2.3-5 5" fill="none" stroke="var(--bg)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
// What the buyer gets, as 2-3 short ticks in the order summary (the same promises the shop pages make)
const GETS = (kit) => kit === "bundle" ? ["Every exam kit in the shop, in one payment", "Planner, tracker and exam-date alerts for each exam"]
  : String(kit).startsWith("tax-") ? ["Old vs new regime, side by side", "HRA, SIP goal and home-loan tabs", "A Google Sheet you copy to your own Drive"]
  : ["Daily study planner in your phone calendar", "Tracker: tick topics, see % done", "Exam-date alerts"];

// Telugu lines for the Telangana kits (UX 9): drafts, read by a Telugu speaker before go (same CEO task as the shop's TE lines).
const TE = {
  email: "మీ కిట్ పంపాల్సిన ఈమెయిల్",
  hint: "జాగ్రత్తగా చూడండి: కిట్ ఈ చిరునామాకే వస్తుంది.",
  age: "నాకు 18 ఏళ్లు నిండాయి, లేదా 18 ఏళ్లలోపు విద్యార్థి కోసం కొంటున్న తల్లిదండ్రులు / సంరక్షకులం.",
  done: "చెల్లింపు పూర్తయింది. మీ కిట్ వెంటనే, లేదా 24 గంటల్లోపు, మీ ఈమెయిల్‌కు వస్తుంది.",  // same as /refunds: straight away or within 24 hours
};

function head(title, nonce) {
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><meta name="color-scheme" content="light dark"><title>${esc(title)}</title>
<style>${STYLE}</style><link rel="stylesheet" href="/kits/tap.css"><script nonce="${nonce}" src="/kits/tap.js" defer></script>
<link rel="stylesheet" href="/motion.css"><script nonce="${nonce}" src="/motion.js" defer></script><link rel="stylesheet" href="/grove.css"><script nonce="${nonce}" src="/grove.js" defer></script></head><body>
<header class="bar"><div><a class="brand" href="/kits/">${LOGO}<span>Kalpa exam kits</span></a><span class="secure">${LOCK}Secure checkout</span></div></header><main>`;
}

const csp = (nonce) => ["default-src 'none'", `script-src 'nonce-${nonce}' https://checkout.razorpay.com`, "style-src 'self' 'unsafe-inline' https://checkout.razorpay.com",
  "img-src 'self' data: https://*.razorpay.com", "font-src 'self' https://*.razorpay.com", "connect-src 'self' https://*.razorpay.com",
  "frame-src https://api.razorpay.com https://checkout.razorpay.com", "base-uri 'none'", "form-action 'none'", "object-src 'none'", "frame-ancestors 'none'"].join("; ");

const HEADERS = (nonce) => ({
  "content-type": "text/html; charset=utf-8", "cache-control": "no-store", "content-security-policy": csp(nonce), "x-robots-tag": "noindex",
  "x-content-type-options": "nosniff", "referrer-policy": "strict-origin-when-cross-origin", "x-frame-options": "DENY", "cross-origin-opener-policy": "same-origin-allow-popups",
  "strict-transport-security": "max-age=31536000", "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=(self \"https://api.razorpay.com\" \"https://checkout.razorpay.com\")" });

export function payPage(kit, { env = process.env, nonce = randomBytes(16).toString("base64"), ip } = {}) {
  if (ip && limited(ip, Date.now(), "page", PAGE_LIMIT)) return new Response("Too many requests. Please wait a minute.",
    { status: 429, headers: { "content-type": "text/plain; charset=utf-8", "retry-after": "60" } });
  const p = product(kit), k = keys(env), on = !!k;
  if (!p) return new Response(`${head("Kit not found · Kalpa exam kits", nonce)}
<p><a class="top" href="/kits/">${BACK}All Kalpa exam kits</a></p><h1>Kit not found</h1>
<div class="card"><p>This payment page does not exist. The link may be old or mistyped.</p><a class="go" href="/kits/">See all Kalpa exam kits</a></div>
<p class="mute">Need help with a kit or a payment? Write to <a href="mailto:${SUPPORT}">${SUPPORT}</a>.</p></main></body></html>`,
    { status: 404, headers: HEADERS(nonce) });
  const back = p.page, te = !!p.te, t = (key) => te ? `<span class="te" lang="te">${TE[key]}</span>` : "";
  const rupees = `₹${p.paise / 100}`, first = p.first || { url: back, label: "See what is in your kit" };
  const html = `${head(`Pay for the ${p.name} · Kalpa exam kits`, nonce)}
<p><a class="top" href="${esc(back)}">${BACK}Back to the ${esc(p.name)}</a></p>
<h1>Pay for the ${esc(p.name)}</h1>${on ? STEPS : ""}
${on && k.mode === "test" ? `<p class="testmode" role="note">TEST MODE: Razorpay test keys are on, so no real money is taken on this page.</p>` : ""}
<section class="card sum kl-g-light" aria-labelledby="sum-h"><p class="lbl" id="sum-h">Your order</p><p class="item">${esc(p.name)}</p>
<ul class="ticks">${GETS(kit).map((x) => `<li>${TICK}<span>${esc(x)}</span></li>`).join("")}</ul>
<div class="total"><span>Total</span><p class="price">${rupees}</p></div>
<p class="mute">One payment, no expiry. ${on ? "Your kit is sent straight away or within 24 hours to the email you type below." : "Your kit is sent by email, straight away or within 24 hours of payment."}</p></section>
<div class="card" id="buy">
${on ? `<div id="form"><div class="field"><label class="em" for="email">Email for your kit${t("email")}</label><input type="email" id="email" name="email" autocomplete="email" inputmode="email" maxlength="254" placeholder="you@example.com" aria-describedby="emhint"><p class="mute" id="emhint">Check it carefully: the kit goes only to this address.</p>${t("hint")}</div>
<div class="hp" aria-hidden="true"><label for="hp">Leave this empty</label><input type="text" id="hp" name="leave-empty" tabindex="-1" autocomplete="off" data-1p-ignore data-lpignore="true" data-bwignore data-form-type="other"></div>
<p class="links"><a href="/terms">Terms</a><a href="/refunds">Refund and cancellation policy</a><a href="/shipping">Delivery policy</a><a href="/privacy">Privacy notice</a></p>
<label class="chk"><span class="kl-m-box"><input type="checkbox" id="age"><svg viewBox="0 0 16 16" aria-hidden="true"><path fill="none" d="M3.5 8.5l3 3 6-6.5"/></svg></span> <span>I am 18 or older, or I am the parent or guardian buying for a student under 18, and I agree to the Terms, Refund and cancellation policy and Delivery policy above.${t("age")}</span></label></div>
<button id="pay" type="button" disabled>Pay ${rupees} with Razorpay</button>
<p class="why"><span class="w0">Type your email and tick the box above to pay.</span><span class="w1">Tick the box above to pay.</span><span class="w2">Type your full email above to pay.</span></p>
<button id="another" class="alt" type="button" hidden>Buy another copy for a different email</button>` : `<p id="off"><b>Payments open soon.</b> Please check back shortly.</p>`}
<p id="msg" role="status" aria-live="polite"></p>
${on ? `<p class="trust">${LOCK}<span>Secured by Razorpay</span></p>
<p class="fine">Payments are handled by Razorpay; we never see your card or UPI PIN.</p>` : ""}
<p class="fine">If the link fails or a formula is wrong, tell us within 7 days of paying. We fix it within 48 hours; if we can&#39;t, or you prefer, we refund in full.</p></div>
<div class="card done" id="done" hidden tabindex="-1"><p class="tick" aria-hidden="true">✓</p><h2>Payment complete</h2>${t("done")}
<dl><dt>Kit</dt><dd id="d-kit">${esc(p.name)}</dd><dt>Paid</dt><dd id="d-amt">${rupees}</dd><dt>Payment ID</dt><dd id="d-pid"></dd></dl>
<p id="d-next"></p>
<div id="d-links"></div>
<p class="mute" id="d-tip" hidden>The button opens your own copy of the kit in Google Sheets. Keep this page or the payment ID: the link works on any device. If it does not open, write to <a href="mailto:${SUPPORT}">${SUPPORT}</a>.</p>
<div class="hand" id="d-hand" hidden role="note"><p><b>Your kit comes by email.</b> Your payment is safe. We send the kit within 24 hours to the email you typed. Not there after 24 hours? Check your spam folder, then write to <a href="mailto:${SUPPORT}">${SUPPORT}</a> with your payment ID.</p></div>
<p><b>Your receipt:</b> this payment ID. Take a screenshot or note it down; quote it in any message to us.</p>
<p class="mute">If the link fails or a formula is wrong, tell us within 7 days of paying. We fix it within 48 hours; if we can't, or you prefer, we refund in full.</p>
<a class="go" href="${esc(first.url)}">${esc(first.label)}</a></div>
<div class="help"><p class="mute">Something wrong? Write to <a href="mailto:${SUPPORT}">${SUPPORT}</a>. If the link fails or a formula is wrong, tell us within 7 days of paying. We fix it within 48 hours; if we can't, or you prefer, we refund in full.</p>
<a class="back" href="${esc(back)}">${BACK}Back to the kit page</a></div>
</main>
${on ? `<script nonce="${nonce}" src="https://checkout.razorpay.com/v1/checkout.js" defer></script>
<script nonce="${nonce}">
(function(){var kit=${JSON.stringify(kit)},$=function(i){return document.getElementById(i)},age=$("age"),em=$("email"),hint=$("emhint"),pay=$("pay"),msg=$("msg"),form=$("form"),done=$("done"),another=$("another"),hp=$("hp"),busy=false,pending=null,
W=typeof window!=="undefined"?window:null,LS=null,KEY="kalpa-kit-pay:"+kit,LABEL=pay.textContent,errs=0;
try{LS=W&&W.localStorage}catch(e){}
if(W&&W.addEventListener){var beacon=function(m){if(errs++>=3)return;try{fetch("/api/chat",{method:"POST",keepalive:true,signal:AbortSignal.timeout?AbortSignal.timeout(5000):undefined,headers:{"content-type":"application/json"},body:JSON.stringify({type:"client_error",kind:"kit_pay",msg:String(m||"").slice(0,300),file:"/kits/pay/"})}).catch(function(){})}catch(e){}};
W.addEventListener("error",function(e){beacon(e&&e.target&&e.target.src?"script failed: "+e.target.src:e&&e.message)},true);W.addEventListener("unhandledrejection",function(e){beacon(e&&e.reason)})}
function load(){try{var v=LS&&JSON.parse(LS.getItem(KEY)||"null");return v&&v.r&&v.r.razorpay_payment_id?v:null}catch(e){return null}}
function save(v){try{LS&&LS.setItem(KEY,JSON.stringify(v))}catch(e){}}
function say(t,cls){msg.className=cls||"";msg.textContent=t}
function wait(){msg.className="";msg.innerHTML='<span class="skel" aria-hidden="true"></span><span class="mute"> Working…</span>'}
function okEmail(){var v=em.value.trim();return /^[^\\s@<>()",;:]{1,64}@[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)+$/.test(v)&&v.length<=254}
function ready(){pay.disabled=(!pending&&(!age.checked||!okEmail()))||busy}
function showForm(on){if(form)form.hidden=!on;if(another)another.hidden=on}
function paid(v,fresh){pending=null;busy=false;showForm(false);pay.hidden=true;say("","");$("d-pid").textContent=v.payment_id||"";$("d-next").textContent=v.message||"";if(v.amount)$("d-amt").textContent="₹"+v.amount/100;var box=$("d-links"),hand=$("d-hand"),tip=$("d-tip"),L=(v.links||[]).filter(function(x){return x&&/^https:\\/\\/(docs|drive)\\.google\\.com\\//.test(String(x.url))}).slice(0,8);
if(box){box.textContent="";L.forEach(function(x){var a=document.createElement("a");a.className="go";a.href=x.url;a.target="_blank";a.rel="noopener noreferrer";a.textContent="Open your "+x.name;box.appendChild(a)})}
if(hand)hand.hidden=L.length>0;if(tip)tip.hidden=!L.length;if(done){done.hidden=false;try{done.focus()}catch(e){}}
var G=window.KlGrove;if(G)G.step($("steps"),3);var M=window.KlMotion;if(fresh&&M&&done){if(v.amount)M.count($("d-amt"),v.amount/100,{prefix:"₹",decimals:v.amount%100?2:0});M.confetti(done.querySelector(".tick")||done)}}
age.addEventListener("change",ready);em.addEventListener("input",function(){em.removeAttribute("aria-invalid");hint.className="mute";hint.textContent="Check it carefully: the kit goes only to this address.";ready()});
em.addEventListener("blur",function(){if(em.value.trim()&&!okEmail()){em.setAttribute("aria-invalid","true");hint.className="bad";hint.textContent="That email looks incomplete, for example name@gmail.com."}});
function post(u,b){return fetch(u,{method:"POST",signal:AbortSignal.timeout?AbortSignal.timeout(20000):undefined,headers:{"content-type":"application/json"},body:JSON.stringify(b)}).then(function(r){return r.json().catch(function(){return {error:"Unexpected reply. Please try again."}}).then(function(j){j._s=r.status;return j})})}
function fin(){busy=false;ready()}
function check(r){pending=null;wait();post("/kits/api/verify",r).then(function(v){busy=false;if(v.paid){var s=load()||{r:r,at:Date.now()};s.paid=true;s.v={payment_id:v.payment_id,message:v.message,amount:v.amount,links:v.links||[]};save(s);paid(s.v,true)}else if(v.message){pending=r;say(v.message,"");pay.textContent="Check again";ready()}else{var e=v.error||"We could not confirm the payment.",id=r.razorpay_payment_id;pending=r;pay.textContent="Check again";ready();say(e.indexOf(id)<0?e+" Your payment ID is "+id+": keep it and write to ${SUPPORT} if the kit does not arrive.":e,"bad")}}).catch(function(){busy=false;pending=r;pay.textContent="Check again";ready();say("Your connection dropped while we confirmed the payment. Your money is safe with Razorpay and the kit still comes to the email you typed. Tap Check again when you are back online. Payment ID: "+r.razorpay_payment_id+".","bad")})}
function handler(r){save({r:r,at:Date.now(),paid:false});check(r)}
var old=load();if(old){if(old.paid&&old.v){paid(old.v)}else{pending=old.r;showForm(false);pay.textContent="Check payment status";say("You started a payment for this kit on "+new Date(old.at).toLocaleDateString()+" (payment ID "+old.r.razorpay_payment_id+"). Check its status before you pay again.","");ready()}}
if(another)another.addEventListener("click",function(){try{LS&&LS.removeItem(KEY)}catch(e){}pending=null;pay.hidden=false;pay.textContent=LABEL;if(done)done.hidden=true;showForm(true);say("","");ready()});
pay.addEventListener("click",function(){if(busy)return;if(pending){busy=true;pay.disabled=true;check(pending);return}if(!age.checked||!okEmail())return;if(!navigator.onLine){say("You seem to be offline. Connect to the internet and try again.","bad");return}
if(typeof Razorpay!=="function"){say("The payment window did not load. Check your internet and reload this page.","bad");return}
busy=true;pay.disabled=true;wait();
post("/kits/api/order",{kit:kit,age:"yes",email:em.value.trim(),website:hp&&hp.value||undefined}).then(function(o){if(hp)hp.value="";if(o.error||!o.order_id){say(o.error||"Could not start the payment. Nothing was charged.","bad");fin();return}
var rz=new Razorpay({key:o.key,amount:o.amount,currency:o.currency,name:o.name,description:o.description,order_id:o.order_id,notes:{kit:kit},prefill:{email:o.email||em.value.trim()},theme:{color:"#2F6A3A"},
modal:{ondismiss:function(){if(busy&&!pending){say("Payment window closed before paying. Nothing was charged. You can try again.","");fin()}}},
handler:handler});
rz.on("payment.failed",function(e){var d=e&&e.error&&e.error.description;say("Payment failed"+(d?": "+d:"")+". If money left your account for this try, your bank or Razorpay usually returns it on its own; write to ${SUPPORT} with the time you paid if it hasn\u2019t arrived within 7 working days. You can try again with another method.","bad");fin()});
rz.open()}).catch(function(){say("Network problem. Nothing was charged. Please try again.","bad");fin()})})})();
</script>` : ""}
</body></html>`;
  return new Response(html, { status: 200, headers: HEADERS(nonce) });
}
