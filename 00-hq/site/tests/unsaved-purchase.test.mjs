// A633: a buyer whose browser will not save (private window, storage full or switched off) still gets what they paid for,
// is never shown the Pay buttons a second time, and is never told "Unlocked" when nothing was saved.
// The real page scripts run here on stand-in pages; the server is faked; no network.
// Run: node --test 00-hq/site/tests/unsaved-purchase.test.mjs
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { payPage } from "../netlify/functions/_apps/pay-core.mjs";

const site = (p) => readFileSync(new URL(`../${p}`, import.meta.url), "utf8");
const UNLOCK = (item) => ({ item, pid: "pay_ABC1234567", exp: 0, sig: "s".repeat(64) });
const tick = () => new Promise((r) => setTimeout(r, 5));
// Stores a buyer can really have. "refuses": private window or full. "forgets": keeps nothing, says nothing. "off": even reading throws.
const STORES = {
  ok: () => { const m = new Map(); return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => { m.set(k, String(v)); }, removeItem: (k) => { m.delete(k); } }; },
  refuses: () => ({ getItem: () => null, setItem: () => { throw new Error("QuotaExceededError"); }, removeItem: () => {} }),
  forgets: () => ({ getItem: () => null, setItem: () => {}, removeItem: () => {} }),
  off: () => ({ getItem: () => { throw new Error("SecurityError"); }, setItem: () => { throw new Error("SecurityError"); }, removeItem: () => { throw new Error("SecurityError"); } }),
};

// A stand-in page: every id exists, starts hidden or shown as the real page has it, and remembers what was done to it.
function standIn(src, { page = "", shown = [], store = "refuses", replies = {}, search = "", referrer = "", fonts } = {}) {
  const els = {}, listeners = {}, sent = [], state = { replaced: null };
  const mk = (id) => ({ id, hidden: !shown.includes(id), value: "", textContent: "", className: "", checked: false, disabled: false, href: "", on: {},
    addEventListener(t, f) { this.on[t] = f; }, focus() {}, scrollIntoView(o) { this.scrolled = o; }, select() {}, replaceChildren() {}, appendChild() {}, prepend() {}, remove() {}, click() {},
    setAttribute() {}, getBoundingClientRect() {}, querySelector: () => mk("x") });
  const $ = (id) => (els[id] ||= mk(id));
  const document = { referrer, fonts, body: { getAttribute: () => page, appendChild() {} }, getElementById: $, createElement: () => mk("new"),
    addEventListener: (t, f) => { (listeners[t] ||= []).push(f); } };
  const fetchFn = async (url, init) => { const body = JSON.parse(init.body); sent.push({ url, body });
    const [status, json] = (replies[url] || (() => [500, {}]))(body); return { ok: status === 200, status, json: async () => json, headers: { get: () => "" }, blob: async () => ({}) }; };
  new Function("document", "localStorage", "fetch", "location", "navigator", "AbortSignal", "URLSearchParams", "URL", "setTimeout", "setInterval", "clearInterval", src)(
    document, STORES[store](), fetchFn, { search, origin: "https://kalpa.test", pathname: "/map-story/order/", replace: (u) => { state.replaced = u; } }, { onLine: true }, {}, URLSearchParams,
    { createObjectURL: () => "blob:x", revokeObjectURL() {} }, () => 0, () => 0, () => {});
  // What the restore box does when the browser will not save: hand the signed record to the page. True when the page took it.
  const restored = (unlock) => { const ev = { type: "kalpa:restored", detail: unlock, taken: false, preventDefault() { this.taken = true; } };
    (listeners["kalpa:restored"] || []).forEach((f) => f(ev)); return ev.taken; };
  return { $, sent, state, restored };
}

test("Agent Team download: a purchase the browser could not save opens on the page; a record for something else is left alone", () => {
  const src = site("agent-team/at-download.js");
  const p = standIn(src, { shown: ["none"] });
  assert.equal(p.$("have").hidden, true);
  assert.equal(p.restored(UNLOCK("mapstory")), false, "not this page's product"); assert.equal(p.$("have").hidden, true);
  assert.equal(p.restored({ item: "agentteam" }), false, "no signature, no purchase"); assert.equal(p.$("have").hidden, true);
  assert.equal(p.restored(UNLOCK("agentteam")), true);
  assert.deepEqual([p.$("have").hidden, p.$("steps").hidden, p.$("none").hidden, p.$("call").hidden], [false, false, true, true]);
  const withCall = standIn(src, { shown: ["none"] });
  assert.equal(withCall.restored(UNLOCK("agentteam-setup")), true); assert.equal(withCall.$("call").hidden, false);
});

test("Map Story download: the skill that was paid for opens on the page and its download goes out with the same signed record", async () => {
  const src = site("map-story/ms.js");
  for (const [item, map, chart] of [["mapstory", false, true], ["chartstory", true, false], ["storypack", false, false], ["mapstory-pro", false, true]]) {
    const p = standIn(src, { page: "download", shown: ["none"], replies: { "/map-story/api/file": () => [200, {}] } });
    assert.equal(p.restored(UNLOCK("agentteam")), false, "not this page's product");
    assert.equal(p.restored(UNLOCK(item)), true, item);
    assert.deepEqual([p.$("have-map").hidden, p.$("have-chart").hidden, p.$("none").hidden, p.$("steps").hidden], [map, chart, true, false], item);
    const skill = map ? "chart" : "map"; p.$("dl-" + skill).on.click(); await tick();
    assert.deepEqual(p.sent[0], { url: "/map-story/api/file", body: { unlock: UNLOCK(item), skill } }, item);
  }
});

// The made-for-you video: brief -> pay -> claim. With storage that will not save, the payment record lives only in the open page.
const ORDER = { "/map-story/api/link": () => [200, { ok: true }], "/map-story/api/brief": () => [200, { ok: true, id: "b1" }],
  "/map-story/api/claim": () => [200, { ok: true, status: "/map-story/order/?p=P1&k=K1" }] };
const fill = (p) => { p.$("topic").value = "How the river reaches the sea"; p.$("agree").checked = true; };
const send = async (p) => { p.$("bf").on.submit({ preventDefault() {} }); await tick(); };

test("Map Story video: a buyer who paid, in a browser that will not save, sends the brief and is never asked to pay again", async () => {
  for (const store of ["refuses", "forgets", "off"]) {
    const p = standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf"], store, replies: ORDER });
    assert.equal(p.$("pay").hidden, true);
    assert.equal(p.restored(UNLOCK("chartstory")), false, "not this page's product");
    assert.equal(p.restored(UNLOCK("mapstory-video")), true, store); await tick();
    assert.deepEqual(p.sent[0], { url: "/map-story/api/link", body: { unlock: UNLOCK("mapstory-video") } }, "it first asks whether this payment already has its order");
    assert.deepEqual([p.$("brief").hidden, p.$("bf").hidden, p.$("pay").hidden, p.$("save").textContent], [false, false, true, "Send my brief"], store);
    assert.match(p.$("bmsg").textContent, /We have your payment/); assert.doesNotMatch(p.$("bmsg").textContent, /saved/, "nothing was saved, so it does not say so");
    fill(p); await send(p);
    assert.deepEqual(p.sent.map((s) => s.url), ["/map-story/api/link", "/map-story/api/brief", "/map-story/api/claim"], store);
    assert.deepEqual(p.sent[2].body, { brief: "b1", unlock: UNLOCK("mapstory-video") }, "the brief goes out with the payment");
    assert.equal(p.$("pay").hidden, true, "a buyer who paid is asked to pay again"); assert.equal(p.state.replaced, "/map-story/order/?p=P1&k=K1");
  }
});

test("Map Story video: when that payment already has its order, the buyer is taken straight to it", async () => {
  const p = standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf"], replies: { "/map-story/api/link": () => [200, { status: "/map-story/order/?p=P9&k=K9" }] } });
  p.restored(UNLOCK("mapstory-video")); await tick();
  assert.equal(p.state.replaced, "/map-story/order/?p=P9&k=K9");
});

test("Map Story video: a failed try keeps the brief and its button on the page, because a reload would lose the unsaved payment", async () => {
  for (const [reply, words] of [[() => [503, { error: "Our storage is busy. Please try again in a minute." }], /storage is busy.*Send my brief/], [() => { throw new Error("offline"); }, /connection dropped.*payment is safe.*Send my brief/]]) {
    const p = standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf"], replies: { ...ORDER, "/map-story/api/claim": reply } });
    p.restored(UNLOCK("mapstory-video")); await tick(); fill(p); await send(p);
    assert.deepEqual([p.$("brief").hidden, p.$("bf").hidden, p.$("pay").hidden, p.$("claiming").hidden], [false, false, true, true]);
    assert.match(p.$("bmsg").textContent, words); assert.doesNotMatch(p.$("bmsg").textContent + p.$("cmsg").textContent, /Reload/);
    assert.equal(p.$("topic").value, "How the river reaches the sea", "the brief is still there");
  }
});

test("Map Story video: a buyer whose browser does save is handled exactly as before", async () => {
  const p = standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf"], store: "ok", replies: ORDER });
  fill(p); await send(p);
  assert.deepEqual(p.sent.map((s) => s.url), ["/map-story/api/brief"]); assert.deepEqual([p.$("bf").hidden, p.$("pay").hidden], [true, false], "not paid yet: brief, then the Pay buttons");
});

test("Map Story video: the 'Already paid?' line opens by itself only for a buyer who comes from this video's payment page", () => {
  const open = (referrer) => !!standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf", "paidFold"], referrer }).$("paidFold").open;
  for (const from of ["/apps/pay/mapstory-video-in/", "/apps/pay/mapstory-video-intl/?pp=return&token=X"]) assert.equal(open("https://kalpa.test" + from), true, from);
  for (const from of ["", "https://kalpa.test/map-story/", "https://kalpa.test/apps/pay/chartstory-in/", "https://evil.test/apps/pay/mapstory-video-in/", "https://kalpa.test/"]) assert.equal(open(from), false, from || "straight here");
});

test("Map Story video: opened by itself, the line comes onto the screen when it does not fit there, and nothing moves for a new buyer", async () => {
  let fontsIn; const fonts = { ready: new Promise((r) => { fontsIn = r; }) };   // a late font moves the text, so the page waits for it
  const fold = (referrer, f) => standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf", "paidFold"], referrer, fonts: f }).$("paidFold");
  const PAY = "https://kalpa.test/apps/pay/mapstory-video-in/", late = fold(PAY, fonts), old = fold(PAY), fresh = fold("");
  await tick(); assert.equal(late.scrolled, undefined, "not before the fonts are in"); assert.equal(late.open, true);
  fontsIn(); await tick(); assert.deepEqual(late.scrolled, { block: "nearest" }, "nearest: no scroll when it is already fully on the screen");
  assert.deepEqual(old.scrolled, { block: "nearest" }, "a browser that cannot tell about fonts"); assert.equal(fresh.scrolled, undefined);
});

test("Map Story video: once the payment is in hand the page no longer asks 'Already paid?'", async () => {
  const p = standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf", "paidFold"], replies: ORDER });
  assert.equal(p.$("paidFold").hidden, false, "a buyer who has not paid sees the line");
  p.restored(UNLOCK("mapstory-video")); await tick(); assert.equal(p.$("paidFold").hidden, true);
  const gone = standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf", "paidFold"], replies: { ...ORDER, "/map-story/api/link": () => [402, { error: "This payment was refunded." }] } });
  gone.restored(UNLOCK("mapstory-video")); await tick(); assert.equal(gone.$("paidFold").hidden, false, "the payment is not good any more: the line is back");
});

test("Map Story video: after payment is brought back, the page no longer says 'Step 2: pay'", async () => {
  const p = standIn(site("map-story/ms.js"), { page: "order", shown: ["brief", "bf", "paidFold", "lead"], replies: ORDER });
  assert.match(p.$("lead").textContent || "Step 1 of 2: tell us what the video is about. Step 2: pay.", /Step 2: pay/);
  p.restored(UNLOCK("mapstory-video")); await tick();
  assert.doesNotMatch(p.$("lead").textContent, /Step 2: pay/);
  assert.equal(p.$("lead").textContent, "Tell us what the video is about.");
});

// The checkout page's own script, as the server sends it.
const ENV = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s".repeat(24) };
async function checkout(item, store) {
  const html = await payPage(item, { env: ENV, nonce: "N" }).text(), code = html.match(/<script nonce="N">([\s\S]*?)<\/script>/)[1];
  const els = {}, mk = () => ({ hidden: false, value: "", textContent: "", className: "", checked: false, disabled: false, on: {},
    addEventListener(t, f) { this.on[t] = f; }, focus() {}, replaceChildren() {}, setAttribute() {}, querySelector: () => null });
  const $ = (id) => (els[id] ||= mk()), unlock = UNLOCK(html.match(/unl="([a-z-]+)"/)[1]);
  new Function("document", "localStorage", "fetch", "location", "navigator", "AbortSignal", "window", "chrome", code)(
    { getElementById: $, createElement: mk }, STORES[store](), async () => ({ status: 200, json: async () => ({ paid: true, payment_id: unlock.pid, unlock }) }),
    { search: "", pathname: "/" }, { onLine: true }, {}, {}, { runtime: { sendMessage() {} } });
  $("rpid").value = unlock.pid; $("rbtn").on.click(); await tick();
  return { said: $("doneWhat").textContent, pid: $("donePid").textContent, done: !$("done").hidden };
}

test("checkout: it says Unlocked only when the purchase is really saved; otherwise it says so and how to open the purchase", async () => {
  assert.match((await checkout("mapstory-video-in", "ok")).said, /^Unlocked in this browser\./);
  for (const store of ["refuses", "forgets", "off"]) {
    const c = await checkout("mapstory-video-in", store);
    assert.doesNotMatch(c.said, /Unlocked/, store); assert.match(c.said, /payment went through.*did not save.*payment ID below/, store);
    assert.equal(c.pid, "pay_ABC1234567"); assert.equal(c.done, true, "the paid screen with the payment ID still shows");
    assert.ok(!/—|–/.test(c.said));
  }
  assert.match((await checkout("tlb-month-in", "refuses")).said, /^Unlocked in Tab Lifeboat/, "an extension keeps its own record, so its words stay");
});
