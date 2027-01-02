// The pay sheet in a real Chromium, over the real studio and the real server code, with a pretend Razorpay and PayPal behind it.
// Counts taps and seconds, and tries what goes wrong: a closed tab, a double press, a refused card, a slow or lost network, a refund.
//   node pay_sheet_browser.mjs [name of one check]      needs playwright-core + @sparticuz/chromium, and the studio on BASE
//   (node 08-microapps/map-story/web/tools/trip-serve.mjs <map data> 8123). Pictures go to SHOTS when it is set.
import fs from "node:fs";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";

const NM = process.env.NODE_LIBS || process.cwd() + "/node_modules/";
const { chromium } = await import(NM + "playwright-core/index.mjs"), bin = (await import(NM + "@sparticuz/chromium/build/index.js")).default;
const F = new URL("../netlify/functions/_apps/", import.meta.url), core = await import(F + "pay-core.mjs"), { resumeOrder } = await import(F + "resume.mjs"),
  { sheetPage } = await import(F + "sheet.mjs"), move = await import(F + "move.mjs"), { moveMail } = await import(F + "mail-link.mjs"), sales = await import(F + "sales.mjs");
const BASE = process.env.BASE || "http://localhost:8123", SHOTS = process.env.SHOTS || "", only = process.argv[2];
const ENV = { APP_UNLOCK_SECRET: "t".repeat(40), RAZORPAY_KEY_ID: "rzp_test_x1234567890123", RAZORPAY_KEY_SECRET: "s".repeat(24), PAYPAL_CLIENT_ID: "A".repeat(80), PAYPAL_CLIENT_SECRET: "E".repeat(80) };
const toml = fs.readFileSync(fileURLToPath(new URL("../netlify.toml", import.meta.url)), "utf8"), CSP = /for = "\/map-story\/\*"[\s\S]*?Content-Security-Policy = "([^"]+)"/.exec(toml)[1].replace("; upgrade-insecure-requests", "");
let hits = 0; // a new visitor address for every call, so the limits (tested elsewhere) don't stop this run
const J = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json" } });

// The two payment companies, as far as our server can see them. IDs never repeat: the server remembers a refunded payment.
let made = 0;
function company() {
  const s = { orders: new Map(), pays: [], approve: "COMPLETED", refund: false };
  const amountOf = (id) => s.orders.get(id);
  s.pay = (order, status = "captured") => { const p = { id: `pay_TEST${String(++made).padStart(10, "0")}`, order_id: order, status, amount: amountOf(order).amount, currency: "INR", amount_refunded: 0, created_at: Math.floor(Date.now() / 1000) }; s.pays.push(p); return p; };
  s.fetch = async (url, o = {}) => {
    const u = new URL(url), p = u.pathname.replace(/^\/v[12]/, ""), b = o.body && /^{/.test(o.body) ? JSON.parse(o.body) : {};
    if (u.host === "api.razorpay.com") {
      if (p === "/orders") { const id = `order_TEST${String(++made).padStart(10, "0")}`; s.orders.set(id, { id, amount: b.amount, currency: b.currency, notes: b.notes }); return J(s.orders.get(id)); }
      const [, kind, id, more] = p.split("/");
      if (kind === "orders") return J(more ? { items: s.pays.filter((x) => x.order_id === id) } : amountOf(id));
      return J(s.pays.find((x) => x.id === id) || {}, s.pays.some((x) => x.id === id) ? 200 : 404);
    }
    if (p === "/oauth2/token") return J({ access_token: "t", expires_in: 3000 });
    if (p === "/checkout/orders") { const id = `PPTEST${String(++made).padStart(10, "0")}`; s.orders.set(id, { id, status: "CREATED", unit: b.purchase_units[0] }); return J({ id, status: "CREATED" }, 201); }
    const m = /^\/checkout\/orders\/(\w+)(\/capture)?$/.exec(p), c = /^\/payments\/captures\/(\w+)$/.exec(p);
    if (c) return J(s.cap || {}, s.cap ? 200 : 404);
    const ord = m && s.orders.get(m[1]);
    if (!ord) return J({}, 404);
    if (m[2] && ord.status === "APPROVED" && s.approve === "DECLINED") return J({}, 422);
    if (m[2] && ord.status === "APPROVED") { ord.status = "COMPLETED"; s.cap = { id: "CAPTEST123456", status: "COMPLETED", amount: ord.unit.amount, custom_id: ord.unit.custom_id, create_time: new Date().toISOString() }; ord.caps = (ord.caps || 0) + 1; }
    return J({ id: ord.id, status: ord.status, purchase_units: [{ custom_id: ord.unit.custom_id, payments: ord.caps ? { captures: [s.cap] } : {} }], payer: { email_address: "buyer@example.com" } });
  };
  return s;
}
// Their windows, inside the sheet's frame. window.top can't be used by the test, so buttons with clear names do what a buyer does.
const RZ = `window.Razorpay=class{constructor(o){this.o=o}open(){const w=document.createElement("div");w.id="rz";w.style="position:fixed;inset:0;z-index:9;background:#fff;display:grid;place-content:center;gap:16px;font:18px sans-serif";
 for(const [id,t] of [["rz-pay","UPI app: approve"],["rz-late","UPI app: approve, bank slow"],["rz-gone","Paid, then the page dies"],["rz-no","Close"]]){const b=document.createElement("button");b.id=id;b.textContent=t;b.style="min-height:52px";w.append(b);b.onclick=async()=>{
 if(id==="rz-no"){w.remove();this.o.modal.ondismiss();return}
 const r=await(await fetch("/test/pay",{method:"POST",body:JSON.stringify({order:this.o.order_id,kind:id})})).json(); if(id==="rz-gone")return; w.remove();this.o.handler(r)}}document.body.append(w)}};`;
const PPS = `window.paypal={Buttons:(o)=>({render:async(sel)=>{const el=document.querySelector(sel);let on=true;const a={enable(){on=true},disable(){on=false},restart(){window.__restarted=1}};
 for(const [id,t] of [["pp-pay","PayPal"],["pp-no","PayPal, then cancel"]]){const b=document.createElement("button");b.id=id;b.textContent=t;b.style="width:100%;min-height:50px;border-radius:25px;border:0;background:#ffc439;font:700 18px sans-serif;margin-bottom:8px";el.append(b);
 b.onclick=async()=>{o.onClick&&o.onClick({},a);if(!on)return;try{const id2=await o.createOrder();if(id==="pp-no"){o.onCancel();return}await fetch("/test/approve",{method:"POST",body:id2});await o.onApprove({orderID:id2},a)}catch(e){o.onError(e)}}}o.onInit({},a)}})};`;

async function visitor(browser, { country = "IN", phone = { width: 390, height: 844 }, co = company(), ctx = null } = {}) {
  const c = ctx || await browser.newContext({ viewport: phone, hasTouch: true, isMobile: phone.width < 600, deviceScaleFactor: 2, locale: country === "IN" ? "en-IN" : "en-US", timezoneId: country === "IN" ? "Asia/Kolkata" : "America/New_York" });
  const net = { slow: 0, dead: new Set(), deny: new Map() }, seen = [], bad = [];
  const api = { order: core.createOrder, verify: core.verifyPayment, unlock: core.checkUnlock, restore: core.restoreUnlock, "paypal-order": core.createPaypal, "paypal-capture": core.capturePaypal, resume: resumeOrder, "move-link": move.moveLink, "move-open": move.moveOpen, "move-mail": moveMail };
  await c.route("**/apps/api/*", async (r) => {
    const q = r.request(), name = new URL(q.url()).pathname.split("/").pop(); seen.push(name);
    if (net.slow) await new Promise((ok) => setTimeout(ok, net.slow));
    if (net.dead.has(name)) return r.abort("internetdisconnected");
    if (net.deny.has(name)) return r.fulfill({ status: net.deny.get(name), contentType: "text/html", body: "<h1>Not our answer</h1>" });
    const x = await api[name](new Request("https://kalpalabs.dpdns.org/apps/api/" + name, { method: "POST", headers: { "content-type": "application/json" }, body: q.postData() }), { env: ENV, fetchImpl: co.fetch, ip: `10.1.${++hits >> 8}.${hits & 255}`, country });
    return r.fulfill({ status: x.status, contentType: "application/json", body: await x.text() }).catch(() => {});
  });
  await c.route("**/apps/sheet/**", async (r) => { const u = new URL(r.request().url()), x = sheetPage(u.pathname.split("/")[3], { env: ENV, ip: `10.2.${++hits >> 8}.${hits & 255}`, country, side: u.searchParams.get("from") || "" }); await r.fulfill({ status: x.status, headers: Object.fromEntries(x.headers), body: await x.text() }); });
  await c.route("https://checkout.razorpay.com/**", (r) => (net.dead.has("window") ? r.abort() : r.fulfill({ contentType: "text/javascript", body: RZ })));
  await c.route("https://www.paypal.com/**", (r) => (net.dead.has("window") ? r.abort() : r.fulfill({ contentType: "text/javascript", body: PPS })));
  await c.route("**/test/*", async (r) => {
    const b = r.request().postData();
    if (r.request().url().endsWith("approve")) { co.orders.get(b).status = "APPROVED"; return r.fulfill({ body: "{}" }); }
    const { order, kind } = JSON.parse(b), p = co.pay(order, kind === "rz-late" ? "authorized" : "captured");
    if (kind === "rz-late") setTimeout(() => { p.status = "captured"; }, 5000);
    return r.fulfill({ contentType: "application/json", body: JSON.stringify({ razorpay_order_id: order, razorpay_payment_id: p.id, razorpay_signature: core.signature(order, p.id, ENV.RAZORPAY_KEY_SECRET) }) });
  });
  for (const page of ["/map-story/trip/", "/map-story/"]) await c.route(BASE + page, async (r) => { const x = await r.fetch(); await r.fulfill({ response: x, headers: { ...x.headers(), "content-security-policy": CSP } }); });
  const p = await c.newPage();
  p.on("pageerror", (e) => bad.push(e.message)); p.on("console", (m) => { if (/Content Security|Refused/.test(m.text())) bad.push(m.text().slice(0, 200)); });
  const v = { c, p, co, net, seen, bad, taps: 0, frame: () => p.frameLocator("iframe.kp-frame") };
  v.tap = async (l) => { v.taps++; await (typeof l === "string" ? p.locator(l) : l).click(); };
  v.load = async (path = "/map-story/trip/") => { await p.goto(BASE + path); await p.waitForFunction(() => !document.getElementById("ms-play").disabled, null, { timeout: 60000 }); };
  v.ask = async (q = "1080p") => { await v.tap("#ms-export-open"); await v.tap(p.locator(`#x-q label:has(input[value="${q}"])`)); await p.waitForFunction(() => !document.getElementById("x-go").disabled); await v.tap("#x-go"); await v.frame().locator("#buy").waitFor(); };
  v.running = () => p.waitForFunction(() => { const on = (id) => !document.getElementById(id).hidden; if (on("x-fail")) throw new Error("export failed: " + document.getElementById("x-fail").textContent.trim().slice(0, 160)); return on("x-run") || on("x-done"); }, null, { timeout: 30000 })
    .catch(async (e) => { throw new Error(`${e.message.split("\n")[0]} | ${await p.evaluate(() => [...document.querySelectorAll("dialog[open]")].map((d) => d.id + ":" + d.innerText.replace(/\s+/g, " ").slice(0, 200)).join(" || ") + " tier " + document.getElementById("ms-tier").textContent + " toasts " + document.getElementById("ms-toasts").textContent)}`); });
  v.shot = async (n) => { if (!SHOTS) return; await p.waitForTimeout(400); await p.screenshot({ path: `${SHOTS}/${n}.png` }); };
  return v;
}
const orders = (v) => [...v.co.orders.values()].length, charged = (v) => [...v.co.orders.values()].reduce((n, o) => n + (o.caps || 0), 0);
// An unlock as the server would have signed it, already in this browser.
const owned = (item, exp) => { const u = { item, pid: `pay_OWN${String(++made).padStart(11, "0")}`, exp }; return { ...u, sig: core.unlockSig(u, ENV.APP_UNLOCK_SECRET) }; };
const own = (v, u) => v.p.evaluate((u) => localStorage.setItem("kalpa-unlock:" + u.item, JSON.stringify(u)), u);
const payIn = async (v, button = "#rz-pay") => { await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().locator(button).click(); };
const text = (v) => v.frame().locator("main").innerText();
const open = (v, offer = 0) => v.p.evaluate((offer) => window.KalpaPay.open({ group: "mapstory-pro", unlocks: ["mapstory-pro", "mapstory-pass"], offer, side: "in", page: "/apps/pay/mapstory-pro-in/", onPaid: () => {} }), offer);

const CHECKS = {
  async "India, UPI: press Export, pay, the video starts"(b, note) {
    const v = await visitor(b); await v.load(); const title = await v.p.evaluate(() => document.querySelectorAll(".st-name").length);
    const t0 = Date.now(); await v.ask(); await v.shot("in-sheet"); await v.tap(v.frame().locator("#ok")); await v.tap(v.frame().locator("#pay")); await v.shot("in-window");
    await v.tap(v.frame().locator("#rz-pay")); await v.frame().locator("#done").waitFor(); await v.shot("in-paid"); await v.running(); await v.shot("in-export");
    note(`${v.taps} taps from Export to the video starting (the one inside the UPI app counted), ${((Date.now() - t0) / 1000).toFixed(1)} s of our own waiting`);
    assert.equal(await v.p.textContent("#ms-tier"), "Pro"); assert.equal(await v.p.evaluate(() => document.querySelectorAll(".st-name").length), title); assert.equal(new URL(v.p.url()).pathname, "/map-story/trip/"); assert.equal(orders(v), 1); assert.deepEqual(v.bad, []);
    return v;
  },
  async "Abroad, PayPal: press Export, pay, the video starts"(b, note) {
    const v = await visitor(b, { country: "US" }); await v.load(); const t0 = Date.now(); await v.ask(); await v.frame().locator("#pp-pay").waitFor(); await v.shot("us-sheet");
    await v.tap(v.frame().locator("#ok")); await v.tap(v.frame().locator("#pp-pay")); await v.running();
    note(`${v.taps} taps from Export to the video starting, ${((Date.now() - t0) / 1000).toFixed(1)} s of our own waiting`); assert.equal(orders(v), 1); assert.deepEqual(v.bad, []);
  },
  async "The studio, night look at 720p: the button works, and paying starts that video"(b, note) {
    const v = await visitor(b); await v.load("/map-story/"); await v.p.evaluate(() => document.querySelector("input[name=style][value=night]").click());
    await v.tap("#ms-export-open"); await v.p.waitForFunction(() => !document.getElementById("x-go").disabled); await v.shot("night-720p"); await v.tap("#x-go");
    await v.tap(v.frame().locator("#ok")); await v.tap(v.frame().locator("#pay")); await v.tap(v.frame().locator("#rz-pay")); await v.running();
    await v.shot("night-720p-run");
    note(`${v.taps} taps`); assert.equal(await v.p.textContent("#ms-tier"), "Pro"); assert.match(await v.p.textContent("#x-plan"), /720 × 1280/); assert.equal(await v.p.isChecked("input[name=style][value=night]"), true); assert.equal(orders(v), 1); assert.deepEqual(v.bad, []);
  },
  async "The tab dies right after paying: the next visit turns Pro on and makes the video"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); await v.tap(v.frame().locator("#ok")); await v.tap(v.frame().locator("#pay")); await v.frame().locator("#rz-gone").click(); await v.p.waitForTimeout(300); await v.p.close();
    const w = await visitor(b, { ctx: v.c, co: v.co }); await w.load(); await w.running(); assert.equal(await w.p.textContent("#ms-tier"), "Pro"); assert.equal(w.co.pays.length, 1);
  },
  async "PayPal approved, then the connection drops before we hear: finished on the next visit, charged once"(b) {
    const v = await visitor(b, { country: "US" }); await v.load(); await v.ask(); await v.frame().locator("#ok").click(); v.net.dead.add("paypal-capture"); v.net.dead.add("resume"); await v.frame().locator("#pp-pay").click(); await v.frame().locator("#wait").waitFor(); await v.p.waitForTimeout(500); await v.p.close();
    const w = await visitor(b, { ctx: v.c, co: v.co, country: "US" }); await w.load(); await w.running(); assert.equal([...v.co.orders.values()][0].caps, 1);
  },
  async "Double press makes one order, and closing then trying again uses the same one"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").dblclick(); await v.frame().locator("#rz").waitFor(); assert.equal(await v.frame().locator("#rz").count(), 1);
    await v.frame().locator("#rz-no").click(); await v.frame().getByText(/No payment has reached us/).waitFor(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz").waitFor(); assert.equal(orders(v), 1);
  },
  async "No tick, no payment"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); await v.frame().locator("#pay").click(); await v.frame().getByText("Please tick the box first.").waitFor(); assert.equal(orders(v), 0); await v.shot("in-no-tick");
  },
  async "The bank is slow: we wait and finish by ourselves"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz-late").click(); await v.frame().locator("#wait").waitFor(); await v.shot("in-wait"); await v.running();
  },
  async "The buyer closes the sheet while the bank is slow: Pro still comes on"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz-late").click(); await v.frame().locator("#wait").waitFor(); await v.frame().locator("#x").click(); await v.p.waitForFunction(() => !window.KalpaPay.isOpen()); await v.running();
  },
  async "A refused card: said plainly, and the buyer can try again"(b) {
    const v = await visitor(b, { country: "US" }); v.co.approve = "DECLINED"; await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pp-pay").click(); await v.frame().getByText(/could not take this payment/).waitFor();
    v.co.approve = "COMPLETED"; await v.frame().locator("#pp-pay").click(); await v.running();
  },
  async "PayPal cancelled: nothing charged, the trip untouched"(b) {
    const v = await visitor(b, { country: "US" }); await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pp-no").click(); await v.frame().getByText(/No payment has reached us/).waitFor(); await v.frame().locator("#x").click(); await v.p.waitForFunction(() => !window.KalpaPay.isOpen()); assert.equal(await v.p.textContent("#ms-tier"), "Free"); assert.equal(await v.p.locator("#d-export").isVisible(), true);
  },
  async "A slow network (3 s an answer)"(b) {
    const v = await visitor(b); await v.load(); v.net.slow = 3000; await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz-pay").click(); await v.running();
  },
  async "No connection when paying: nothing charged, and it says so"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); v.net.dead.add("order"); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().getByText(/No connection. Nothing was charged/).waitFor(); v.net.dead.clear(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz").waitFor();
  },
  async "Razorpay's window is blocked: the full payment page is offered"(b) {
    const v = await visitor(b); v.net.dead.add("window"); await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().locator("#full").waitFor({ timeout: 15000 }); assert.equal(await v.frame().locator("#full").getAttribute("href"), "/apps/pay/mapstory-pro-in/"); await v.shot("in-blocked");
  },
  async "Refunded: Pro goes off at the next check and the payment ID box is still there"(b) {
    const v = await CHECKS["India, UPI: press Export, pay, the video starts"](b, () => {}), pid = v.co.pays[0].id; await sales.endSale({ pid, state: "refunded", provider: "razorpay" }, { env: {} }); await v.p.close();
    const w = await visitor(b, { ctx: v.c, co: v.co }); await w.load(); await w.p.waitForFunction(() => document.getElementById("ms-tier").textContent === "Free"); await w.p.click("#ms-tier"); await w.p.click("#d-pro-restore summary"); assert.equal(await w.p.locator("#d-pro-pid").isVisible(), true);
  },
  async "Another phone: scan, one tap, Pro is on"(b, note) {
    const v = await CHECKS["India, UPI: press Export, pay, the video starts"](b, () => {}); await v.p.evaluate(() => document.getElementById("x-cancel").click()); await v.p.waitForTimeout(500); await v.p.evaluate(() => { document.getElementById("d-export").close(); document.getElementById("ms-tier").click(); });
    let url = ""; v.p.on("response", async (r) => { if (r.url().endsWith("move-link")) url = (await r.json()).url; }); await v.p.click("#d-pro-move button"); await v.p.locator("#d-pro-move svg").waitFor(); await v.shot("another-device"); await v.p.waitForTimeout(200);
    const w = await visitor(b, { co: v.co }); await w.p.goto(BASE + "/apps/open/" + new URL(url).hash); await w.shot("open-here"); await w.tap("#go"); await w.p.waitForURL("**/map-story/"); note(`${w.taps} tap on the new phone`);
    const u = await w.p.evaluate(() => JSON.parse(localStorage.getItem("kalpa-unlock:mapstory-pro"))); assert.equal(u.pid, v.co.pays[0].id);
    const x = await visitor(b, { co: v.co }); await x.p.goto(BASE + "/apps/open/" + new URL(url).hash); await x.tap("#go"); await x.p.getByText(/already used/).waitFor();
  },
  async "Paid, but no answer reaches us: never called unpaid, no second Pay button, and Check now finishes it"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); v.net.dead.add("verify"); v.net.dead.add("resume"); await payIn(v);
    await v.frame().getByText("We can't check your payment right now").waitFor({ timeout: 40000 }); assert.doesNotMatch(await text(v), /nothing was charged|Pay ₹/i); assert.equal(await v.frame().locator("#pay").isVisible(), false); await v.shot("in-cant-check");
    v.net.dead.clear(); await v.frame().locator("#again").click(); await v.running(); assert.equal(orders(v), 1);
  },
  async "Paid, the tab died, and Razorpay can't be reached: the sheet says don't pay again"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); await payIn(v, "#rz-gone"); await v.p.waitForTimeout(300); await v.p.close();
    const w = await visitor(b, { ctx: v.c, co: v.co }); w.net.dead.add("resume"); await w.c.unroute("**/apps/api/resume"); await w.c.route("**/apps/api/resume", (r) => r.abort()); await w.load(); await open(w); await w.frame().locator("#wait").waitFor(); assert.equal(await w.frame().locator("#pay").isVisible(), false);
  },
  async "A strange answer (403, 404) never loses a paid order"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); await payIn(v, "#rz-gone"); await v.p.waitForTimeout(300);
    for (const code of [403, 404]) { v.net.deny.set("resume", code); await v.load(); await v.p.waitForTimeout(800); assert.equal(await v.p.textContent("#ms-tier"), "Free"); assert.equal(await v.p.evaluate(() => window.KalpaOrders.list().length), 1); }
    v.net.deny.clear(); await v.load(); await v.running();
  },
  async "Two PayPal orders approved, neither finished: only one is ever charged"(b) {
    const v = await visitor(b, { country: "US" }); await v.load();
    const ids = await v.p.evaluate(async () => { const O = window.KalpaOrders, out = []; for (const [item, unlocks] of [["mapstory-pro-intl", "mapstory-pro"], ["mapstory-pass-intl", "mapstory-pass"]]) { const r = await O.post("/apps/api/paypal-order", { item, age: "yes", sheet: true }); O.save({ provider: "paypal", item, unlocks, order_id: r.body.order_id, claim: r.body.claim, at: Date.now(), opened: true }); out.push(r.body.order_id); } return out; });
    for (const id of ids) v.co.orders.get(id).status = "APPROVED";
    for (let i = 0; i < 3; i++) { await v.load(); await v.p.waitForTimeout(1200); }
    assert.equal(charged(v), 1);
  },
  async "A refused PayPal payment is not taken later by itself, and the next try gets its own order"(b) {
    const v = await visitor(b, { country: "US" }); v.co.approve = "DECLINED"; await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pp-pay").click(); await v.frame().getByText(/could not take this payment/).waitFor(); await v.frame().locator("#x").click();
    v.co.approve = "COMPLETED"; await v.load(); await v.p.waitForTimeout(1200); assert.equal(charged(v), 0);
    await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pp-pay").click(); await v.running(); assert.equal(orders(v), 2); assert.equal(charged(v), 1);
  },
  async "With the 30-day pass on, lifetime can be bought, and is not called paid before it is"(b) {
    const v = await visitor(b); await v.load(); await own(v, owned("mapstory-pass", Date.now() + 9 * 86400000)); await v.load(); await v.p.waitForFunction(() => document.getElementById("ms-tier").textContent !== "Free");
    await open(v); await v.frame().locator("#pay").waitFor(); assert.equal(await v.frame().locator("#done").isVisible(), false); await payIn(v); await v.frame().getByText("Paid. Pro is on.").waitFor(); assert.equal(await v.p.evaluate(() => window.KalpaOrders.unlockOf("mapstory-pro").pid.startsWith("pay_TEST")), true);
  },
  async "Owned already: said so, no payment offered; and when we can't check, still none"(b) {
    const v = await visitor(b); await v.load(); await own(v, owned("mapstory-pro", 0)); await v.load(); await open(v); await v.frame().getByText("Pro is already on.").waitFor(); await v.load();
    v.net.deny.set("unlock", 503); await open(v); await v.frame().getByText("We can't check your Pro right now").waitFor(); assert.equal(await v.frame().locator("#pay").isVisible(), false); assert.equal(orders(v), 0);
  },
  async "An old ended pass and a look at the full page is not a payment"(b) {
    const v = await visitor(b); await v.load(); await own(v, owned("mapstory-pass", Date.now() - 86400000));
    assert.equal(await v.p.evaluate(() => { window.KalpaOrders.saveWant("mapstory-pass", { quality: "1080p" }); return window.KalpaOrders.resume(["mapstory-pro", "mapstory-pass"]); }), null);
  },
  async "Storage blocked (a strict private window): closing the sheet while the bank is slow still ends in Pro"(b) {
    const v = await visitor(b); await v.c.addInitScript(() => { for (const k of ["getItem", "setItem"]) Storage.prototype[k] = () => { throw new DOMException("blocked", "SecurityError"); }; });
    await v.load(); await v.ask(); await payIn(v, "#rz-late"); await v.frame().locator("#wait").waitFor(); await v.frame().locator("#x").click(); await v.p.waitForFunction(() => !window.KalpaPay.isOpen()); await v.running(); assert.equal(orders(v), 1);
  },
  async "Storage full: a second press still uses the first order"(b) {
    const v = await visitor(b); await v.c.addInitScript(() => { Storage.prototype.setItem = () => { throw new DOMException("full", "QuotaExceededError"); }; });
    await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz-no").click(); await v.frame().getByText(/No payment has reached us/).waitFor(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz").waitFor(); assert.equal(orders(v), 1);
  },
  async "Escape pressed while the first answer is on its way: Pro still comes on"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); v.net.slow = 2500; await payIn(v); await v.frame().locator("#wait").waitFor(); await v.p.keyboard.press("Escape"); await v.p.waitForFunction(() => !window.KalpaPay.isOpen()); await v.running();
  },
  async "UPI approved only after the window was closed: the open sheet notices"(b) {
    const v = await visitor(b); await v.load(); await v.ask(); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz-no").click(); await v.frame().getByText(/No payment has reached us/).waitFor(); v.co.pay([...v.co.orders.keys()][0]); await v.running();
  },
  async "On a computer"(b) {
    const v = await visitor(b, { phone: { width: 1280, height: 800 } }); await v.load(); await v.ask("4k"); await v.shot("wide-sheet"); await v.frame().locator("#ok").click(); await v.frame().locator("#pay").click(); await v.frame().locator("#rz-pay").click(); await v.running(); assert.deepEqual(v.bad, []);
  },
};

const browser = await chromium.launch({ executablePath: await bin.executablePath(), args: ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--disable-dev-shm-usage"] });
let failed = 0;
for (const [name, run] of Object.entries(CHECKS)) {
  if (only && !name.includes(only)) continue;
  const notes = [];
  try { await run(browser, (n) => notes.push(n)); console.log("pass", name, notes.length ? `(${notes.join("; ")})` : ""); } catch (e) { failed++; console.log("FAIL", name, "\n    ", String(e.message).split("\n").slice(0, 6).join("\n     ")); }
  for (const c of browser.contexts()) await c.close().catch(() => {});
}
await browser.close();
console.log(failed ? `${failed} failed` : "all passed");
process.exit(failed ? 1 : 0);
