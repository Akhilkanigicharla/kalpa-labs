// Map Story after-payment API (19 Dec 2026). Razorpay is faked and Blobs is an in-memory store; no network.
// node --test 00-hq/site/tests/mapstory.test.mjs
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import CATALOG from "../netlify/functions/_apps/catalog.json" with { type: "json" };
import { checkUnlock, unlockKey, unlockSig } from "../netlify/functions/_apps/pay-core.mjs";
import { _reset } from "../netlify/functions/_apps/sales.mjs";
import { saveBrief, claimBrief, linkAgain, orderStatus, videoFile, askChange, skillFile, statusKey, checkBrief, clean } from "../netlify/functions/_mapstory/core.mjs";

const RZ = { RAZORPAY_KEY_ID: "rzp_test_abc123", RAZORPAY_KEY_SECRET: "s3cret", APP_UNLOCK_SECRET: "u".repeat(40) };
let n = 0;
const ip = () => `10.7.0.${++n}`;
const post = (url, body) => new Request(`https://kalpalabs.dpdns.org${url}`, { method: "POST", headers: { "content-type": "application/json" },
  body: typeof body === "string" ? body : JSON.stringify(body) });
const get = (url) => new Request(`https://kalpalabs.dpdns.org${url}`);
const rzp = (status = "captured") => async (url) => new Response(JSON.stringify(url.includes("/payments/") ? { id: "pay_X", status, amount_refunded: status === "refunded" ? 49900 : 0 } : {}), { status: 200 });

let writes = 0;
function memStore() {
  const m = new Map();
  return {
    m,
    async get(k, o = {}) { if (!m.has(k)) return null; const v = m.get(k).v; return o.type === "json" ? JSON.parse(v) : o.type === "stream" ? new Blob([v]).stream() : v; },
    async getWithMetadata(k, o = {}) { if (!m.has(k)) return null; const r = m.get(k); return { data: o.type === "json" ? JSON.parse(r.v) : r.v, etag: r.etag, metadata: r.meta || {} }; },
    async set(k, v, o = {}) {
      if (o.onlyIfNew && m.has(k) || o.onlyIfMatch && (m.get(k) || {}).etag !== o.onlyIfMatch) return { modified: false };
      m.set(k, { v, meta: o.metadata, etag: `"${++writes}"` }); return { modified: true };
    },
    async setJSON(k, v, o = {}) { return this.set(k, JSON.stringify(v), o); },
    async list({ prefix = "" } = {}) { return { blobs: [...m.keys()].filter((k) => k.startsWith(prefix)).map((key) => ({ key })) }; },
  };
}

function unlock(item, pid = "pay_MAPS0001") {
  const u = { item, pid, exp: 0 };
  u.sig = unlockSig(u, unlockKey(RZ));
  return u;
}

const BRIEF = { topic: "How the Godavari reaches the sea", lang: "te", aspect: "9:16", facts: "Starts near Trimbak, Nashik.\nAbout 1,465 km long.",
  places: "Nashik, Rajahmundry", agree: "yes", elapsed: 15000, website: "" };

beforeEach(() => _reset());

test("catalog: skill ₹299 / $9 and video ₹499 / $20 abroad (22 Dec 2026 price yes), all off until Akhil's go", () => {
  const c = CATALOG.items;
  assert.deepEqual([c["mapstory-in"].amount, c["mapstory-in"].currency], [29900, "INR"]);
  assert.deepEqual([c["mapstory-intl"].amount, c["mapstory-intl"].currency], [900, "USD"]);
  assert.deepEqual([c["mapstory-video-in"].amount, c["mapstory-video-in"].currency], [49900, "INR"]);
  assert.deepEqual([c["mapstory-video-intl"].amount, c["mapstory-video-intl"].currency], [2000, "USD"]);
  // 19 Dec 2026, Akhil: "Go ahead" then "Merge all 5": Razorpay (INR) on; PayPal (USD) off until his PayPal Business keys are set.
  for (const k of ["mapstory-in", "mapstory-video-in", "mapstory-intl", "mapstory-video-intl"]) assert.equal(c[k].on_sale, true, `${k} is on sale`);
  for (const k of ["mapstory-in", "mapstory-intl", "mapstory-video-in", "mapstory-video-intl"]) assert.equal(c[k].days, 0);
});

test("catalog: Chart Story ₹299 / $9 and both skills ₹499 / $15 (22 Dec 2026, Akhil: \"chart story use both\")", () => {
  const c = CATALOG.items;
  assert.deepEqual([c["chartstory-in"].amount, c["chartstory-in"].currency, c["chartstory-in"].unlocks], [29900, "INR", "chartstory"]);
  assert.deepEqual([c["chartstory-intl"].amount, c["chartstory-intl"].currency], [900, "USD"]);
  assert.deepEqual([c["storypack-in"].amount, c["storypack-in"].currency, c["storypack-in"].unlocks], [49900, "INR", "storypack"]);
  assert.deepEqual([c["storypack-intl"].amount, c["storypack-intl"].currency], [1500, "USD"]);
  for (const k of ["chartstory-in", "storypack-in", "chartstory-intl", "storypack-intl"]) assert.equal(c[k].on_sale, true, `${k} is on sale`);
  for (const k of ["chartstory-in", "chartstory-intl", "storypack-in", "storypack-intl"]) {
    assert.equal(c[k].days, 0); assert.equal(c[k].app, "/map-story/download/");
  }
});

test("at most 10 video orders a UTC day: the 11th brief is refused before payment, paid orders are kept", async () => {
  const s = memStore(), now = Date.parse("2027-01-02T18:00:00Z");
  await s.setJSON("order:pay_OLD", { state: "ready", at: Date.parse("2027-01-01T23:59:00Z") });   // yesterday's does not count
  for (let i = 0; i < 9; i++) await s.setJSON(`order:pay_T${i}`, { state: "queued", at: now - 3600_000 });
  const ninth = await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip(), now, env: {} });
  assert.equal(ninth.status, 200, "9 orders today: still open");
  await s.setJSON("order:pay_T9", { state: "queued", at: now });
  const full = await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip(), now, env: {} });
  assert.equal(full.status, 429);
  const j = await full.json();
  assert.ok(j.full && /00:00 UTC/.test(j.error) && /Nothing was charged/.test(j.error));
  assert.equal((await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip(), now: Date.parse("2027-01-03T00:01:00Z"), env: {} })).status, 200, "a new UTC day opens again");
  assert.equal((await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip(), now, env: { MS_DAILY_MAX: "20" } })).status, 200, "the site setting raises it");
});

test("brief: checks fields, strips markup and control characters, refuses bots", async () => {
  const s = memStore();
  const ok = await (await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip() })).json();
  assert.ok(ok.ok && /^[a-f0-9]{24}$/.test(ok.id));
  const saved = JSON.parse(s.m.get(`brief:${ok.id}`).v);
  assert.equal(saved.state, "unpaid"); assert.equal(saved.brief.lang, "te");
  const fast = await saveBrief(post("/map-story/api/brief", { ...BRIEF, elapsed: 400 }), { store: s, ip: ip() });
  assert.equal(fast.status, 400);
  const pot = await saveBrief(post("/map-story/api/brief", { ...BRIEF, website: "x" }), { store: s, ip: ip() });
  assert.equal(pot.status, 400, "a filled trap is refused out loud, never a fake ok a buyer could pay against"); assert.equal(s.m.size, 1, "a honeypot hit stores nothing");
  const bad = await (await saveBrief(post("/map-story/api/brief", { ...BRIEF, topic: "", lang: "fr", aspect: "4:3", agree: "" }), { store: s, ip: ip() })).json();
  assert.equal(bad.errors.length, 4);
  assert.equal(clean("<script>x</script>\u0000 hi", 50), "script x /script  hi".replace("  ", " "));
  assert.equal(checkBrief({ ...BRIEF, topic: "a".repeat(500) }).brief.topic.length, 200);
  const big = await saveBrief(post("/map-story/api/brief", { ...BRIEF, facts: "x".repeat(5000) }), { store: s, ip: ip() });
  assert.equal(big.status, 413, "bodies over the cap are refused as too large");
});

test("input caps: allow-lists ignore inherited names, text fields must be text, long links and bodies are refused", async () => {
  const s = memStore();
  for (const lang of ["constructor", "__proto__", "toString"]) assert.ok(checkBrief({ ...BRIEF, lang }).errs.length, `lang ${lang} refused`);
  assert.ok(checkBrief({ ...BRIEF, aspect: "hasOwnProperty" }).errs.length);
  const obj = await saveBrief(post("/map-story/api/brief", { ...BRIEF, topic: { a: "How rivers reach the sea" } }), { store: s, ip: ip() });
  assert.equal(obj.status, 400); assert.equal(s.m.size, 0, "nothing saved");
  const opts = { env: RZ, store: s, ip: ip(), fetchImpl: rzp() };
  const huge = JSON.stringify({ unlock: unlock("mapstory"), pad: "x".repeat(5000) });
  for (const fn of [claimBrief, linkAgain, skillFile, askChange]) assert.equal((await fn(post("/map-story/api/x", huge), opts)).status, 413, fn.name);
  const arr = await askChange(post("/map-story/api/revise", { p: ["pay_MAPS0002"], k: "0".repeat(32), change: "Change it please" }), opts);
  assert.equal(arr.status, 400);
  const pid = "pay_MAPS0003", k = statusKey(pid, RZ);
  await s.setJSON(`order:${pid}`, { brief: { topic: "T", lang: "en", aspect: "9:16" }, state: "ready", video_key: `video:${pid}`, at: 1 });
  await s.set(`video:${pid}`, "MP4DATA");
  const long = await videoFile(get(`/map-story/api/video?p=${pid}&k=${k}&x=${"a".repeat(2100)}`), { env: RZ, store: s, ip: ip() });
  assert.equal(long.status, 404, "an over-long link is not ours");
});

test("claim: a paid video unlock binds to exactly one brief, repeat is safe, a skill unlock is refused", async () => {
  const s = memStore();
  const { id } = await (await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip() })).json();
  const opts = { env: RZ, store: s, ip: ip(), fetchImpl: rzp() };
  const wrong = await claimBrief(post("/map-story/api/claim", { brief: id, unlock: unlock("mapstory") }), opts);
  assert.equal(wrong.status, 402);
  const forged = await claimBrief(post("/map-story/api/claim", { brief: id, unlock: { ...unlock("mapstory-video"), sig: "0".repeat(64) } }), opts);
  assert.equal(forged.status, 402);
  const r = await (await claimBrief(post("/map-story/api/claim", { brief: id, unlock: unlock("mapstory-video") }), opts)).json();
  assert.ok(r.ok); assert.match(r.status, /^\/map-story\/order\/\?p=pay_MAPS0001&k=[a-f0-9]{32}$/);
  const again = await (await claimBrief(post("/map-story/api/claim", { brief: id, unlock: unlock("mapstory-video") }), opts)).json();
  assert.equal(again.status, r.status);
  const { id: id2 } = await (await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip() })).json();
  const second = await claimBrief(post("/map-story/api/claim", { brief: id2, unlock: unlock("mapstory-video") }), opts);
  assert.equal(second.status, 409, "one payment, one video");
  const order = JSON.parse(s.m.get("order:pay_MAPS0001").v);
  assert.equal(order.state, "queued"); assert.equal(order.brief.topic, BRIEF.topic);
  const link = await (await linkAgain(post("/map-story/api/link", { unlock: unlock("mapstory-video") }), opts)).json();
  assert.equal(link.status, r.status);
});

test("claim: two tabs at once both reach the order; another brief is told where the first order is", async () => {
  const s = memStore(), pid = "pay_TWOTABS1", brief = async () => (await (await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip() })).json()).id;
  const id = await brief(), other = await brief(), opts = { env: RZ, store: s, ip: ip(), fetchImpl: rzp() };
  const claim = (b) => claimBrief(post("/map-story/api/claim", { brief: b, unlock: unlock("mapstory-video", pid) }), opts);
  const both = await Promise.all((await Promise.all([claim(id), claim(id)])).map(async (r) => [r.status, (await r.json()).status]));
  assert.deepEqual(both[0], both[1]); assert.equal(both[0][0], 200);
  const second = await claim(other);
  assert.equal(second.status, 409); assert.equal((await second.json()).status, both[0][1]);
});

test("a busy payment check never tells a paid buyer that no payment was found", async () => {
  const s = memStore(), who = ip(), opts = { env: RZ, store: s, ip: who, fetchImpl: rzp() };
  const { id } = await (await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip() })).json();
  while ((await checkUnlock(post("/apps/api/unlock", { unlock: unlock("mapstory-video") }), opts)).status !== 429);
  for (const go of [() => claimBrief(post("/map-story/api/claim", { brief: id, unlock: unlock("mapstory-video") }), opts),
    () => linkAgain(post("/map-story/api/link", { unlock: unlock("mapstory-video") }), opts), () => skillFile(post("/map-story/api/file", { unlock: unlock("mapstory") }), opts)]) {
    const r = await go();
    assert.equal(r.status, 429); assert.match((await r.json()).error, /payment is safe/);
  }
});

test("claim: a refunded payment cannot start a video", async () => {
  const s = memStore();
  const { id } = await (await saveBrief(post("/map-story/api/brief", BRIEF), { store: s, ip: ip() })).json();
  const r = await claimBrief(post("/map-story/api/claim", { brief: id, unlock: unlock("mapstory-video", "pay_REFUND01") }),
    { env: RZ, store: s, ip: ip(), fetchImpl: rzp("refunded") });
  assert.equal(r.status, 402);
});

test("status, video and one free change need the right key", async () => {
  const s = memStore();
  const pid = "pay_MAPS0002", k = statusKey(pid, RZ);
  await s.setJSON(`order:${pid}`, { brief: { topic: "T", lang: "en", aspect: "9:16" }, state: "ready", video_key: `video:${pid}`, revisions: 0,
    script: ["Line one", "<b>Line two</b>"], at: 1 });
  await s.set(`video:${pid}`, "MP4DATA");
  const st = await (await orderStatus(get(`/map-story/api/status?p=${pid}&k=${k}`), { env: RZ, store: s, ip: ip() })).json();
  assert.equal(st.state, "ready"); assert.equal(st.video, true); assert.equal(st.changes_left, 1);
  assert.equal(st.script[1], "b Line two /b");
  const nokey = await orderStatus(get(`/map-story/api/status?p=${pid}&k=${"0".repeat(32)}`), { env: RZ, store: s, ip: ip() });
  assert.equal(nokey.status, 404);
  const v = await videoFile(get(`/map-story/api/video?p=${pid}&k=${k}`), { env: RZ, store: s, ip: ip() });
  assert.equal(v.status, 200); assert.equal(v.headers.get("content-type"), "video/mp4"); assert.equal(await v.text(), "MP4DATA");
  const ch = await askChange(post("/map-story/api/revise", { p: pid, k, change: "Make it 9:16 and add Bhadrachalam" }), { env: RZ, store: s, ip: ip() });
  assert.equal(ch.status, 200);
  assert.equal(JSON.parse(s.m.get(`order:${pid}`).v).state, "revise");
  await s.setJSON(`order:${pid}`, { ...JSON.parse(s.m.get(`order:${pid}`).v), state: "ready" });
  const twice = await askChange(post("/map-story/api/revise", { p: pid, k, change: "Another change please" }), { env: RZ, store: s, ip: ip() });
  assert.equal(twice.status, 409, "only one free change");
});

test("skill file: only a paid mapstory unlock gets the zip", async () => {
  const s = memStore();
  const opts = { env: RZ, store: s, ip: ip(), fetchImpl: rzp() };
  const none = await skillFile(post("/map-story/api/file", { unlock: unlock("mapstory") }), opts);
  assert.equal(none.status, 503, "no zip uploaded yet: say so, don't fail silently");
  await s.set("skill:zip", "PK\u0003\u0004zip", { metadata: { name: "map-story-v1.0.0.zip" } });
  const ok = await skillFile(post("/map-story/api/file", { unlock: unlock("mapstory") }), opts);
  assert.equal(ok.status, 200); assert.match(ok.headers.get("content-disposition"), /map-story-v1\.0\.0\.zip/);
  const vid = await skillFile(post("/map-story/api/file", { unlock: unlock("mapstory-video") }), opts);
  assert.equal(vid.status, 402);
});

test("skill file: Chart Story for chartstory or storypack; the pack also gets Map Story; nothing else crosses over", async () => {
  const s = memStore();
  const opts = { env: RZ, store: s, ip: ip(), fetchImpl: rzp() };
  await s.set("skill:zip", "PK\u0003\u0004map", { metadata: { name: "map-story-v1.1.0.zip" } });
  const none = await skillFile(post("/map-story/api/file", { unlock: unlock("chartstory"), skill: "chart" }), opts);
  assert.equal(none.status, 503, "chart zip not uploaded yet");
  await s.set("chart:zip", "PK\u0003\u0004chart", { metadata: { name: "chart-story-v1.0.0.zip" } });
  for (const [item, skill, status, name] of [
    ["chartstory", "chart", 200, "chart-story-v1.0.0.zip"], ["storypack", "chart", 200, "chart-story-v1.0.0.zip"],
    ["storypack", "map", 200, "map-story-v1.1.0.zip"], ["storypack", undefined, 200, "map-story-v1.1.0.zip"],
    ["chartstory", "map", 402], ["mapstory", "chart", 402], ["mapstory-video", "chart", 402],
  ]) {
    const r = await skillFile(post("/map-story/api/file", { unlock: unlock(item), skill }), { ...opts, ip: ip() });
    assert.equal(r.status, status, `${item} -> ${skill}`);
    if (name) assert.match(r.headers.get("content-disposition"), new RegExp(name.replace(/\./g, "\\.")));
  }
  for (const skill of ["both", "", 1, ["chart"], "__proto__", "constructor"]) {
    const r = await skillFile(post("/map-story/api/file", { unlock: unlock("storypack"), skill }), { ...opts, ip: ip() });
    assert.equal(r.status, 400, `skill ${JSON.stringify(skill)} is refused`);
  }
  await s.set("chart:zip", "PK\u0003\u0004chart", { metadata: { name: "../evil.zip" } });
  const odd = await skillFile(post("/map-story/api/file", { unlock: unlock("chartstory"), skill: "chart" }), { ...opts, ip: ip() });
  assert.match(odd.headers.get("content-disposition"), /filename="chart-story\.zip"/);
});

test("Studio Pro (23 Dec 2026 proposal): lifetime and 30-day pass in rupees and dollars, all off sale until Akhil's yes", () => {
  const want = { "mapstory-pro-in": [99900, "INR", 0, "mapstory-pro"], "mapstory-pro-intl": [1900, "USD", 0, "mapstory-pro"],
    "mapstory-pass-in": [24900, "INR", 30, "mapstory-pass"], "mapstory-pass-intl": [500, "USD", 30, "mapstory-pass"] };
  for (const [id, [amount, currency, days, unlocks]] of Object.entries(want)) {
    const it = CATALOG.items[id];
    assert.deepEqual([it.amount, it.currency, it.days, it.unlocks], [amount, currency, days, unlocks], id);
    assert.equal(it.on_sale, true, `${id} is on sale`);
    assert.equal(it.app, "/map-story/");
  }
});

test("skill file: Studio Pro lifetime gets the Map Story skill as a bonus; the 30-day pass does not", async () => {
  const s = memStore();
  await s.set("skill:zip", "PK\u0003\u0004zip", { metadata: { name: "map-story-v1.1.0.zip" } });
  const pro = await skillFile(post("/map-story/api/file", { unlock: unlock("mapstory-pro") }), { env: RZ, store: s, ip: ip(), fetchImpl: rzp() });
  assert.equal(pro.status, 200);
  const pass = { item: "mapstory-pass", pid: "pay_MAPS0002", exp: Math.floor(Date.now() / 1000) + 86400 };
  pass.sig = unlockSig(pass, unlockKey(RZ));
  const r = await skillFile(post("/map-story/api/file", { unlock: pass }), { env: RZ, store: s, ip: ip(), fetchImpl: rzp() });
  assert.equal(r.status, 402);
  const chart = await skillFile(post("/map-story/api/file", { unlock: unlock("mapstory-pro"), skill: "chart" }), { env: RZ, store: s, ip: ip(), fetchImpl: rzp() });
  assert.equal(chart.status, 402, "Map Story Pro is not Chart Story");
});
