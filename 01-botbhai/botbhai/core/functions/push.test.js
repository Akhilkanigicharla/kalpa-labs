// A134 owner app Web Push: core/webpush.js (VAPID + aes128gcm) and functions/push.js against the in-memory fake.
// Run: NO_DELAY=1 node core/functions/push.test.js
const assert = require("assert");
const crypto = require("crypto");
const WP = require("../webpush.js");
const DS = require("../daysummary.js");

// ---------- 1. encryption is byte-identical to http_ece (MIT, by RFC 8188's author), fixed keys + salt.
// Golden made once on 2026-12-09 with http_ece 1.2.0 encrypt({version:"aes128gcm", rs:4096}); see the log.
const fixed = (n, v) => Buffer.alloc(n, v);
const ua = crypto.createECDH("prime256v1"); ua.setPrivateKey(fixed(32, 7));
const SUBX = { endpoint: "https://fcm.googleapis.com/x", keys: { p256dh: WP.b64u(ua.getPublicKey()), auth: WP.b64u(fixed(16, 5)) } };
const GOLDEN = "AwMDAwMDAwMDAwMDAwMDAwAAEABBBHE1-k_ZOgnc6Yu_aBtL_PUOfA1jVOYq-wv_KjQpYXhl7UwfAt25Aj7lalV-UV1qncZsEfIglg3llDNN9Yh3ZyTwbpTb_NRkajaUZ1MgXjIOTH3kTVKxiZPkYjDe_j4M";
assert.strictEqual(WP.b64u(WP.encrypt("Ravi needs you", SUBX, { salt: fixed(16, 3), ephemeral: fixed(32, 9) })), GOLDEN);
console.log("  ✓ aes128gcm output matches the http_ece golden vector byte for byte");

// Receiver side (what the phone's browser does), written from RFC 8291 §3.4 independently of webpush.js's sender code.
function decrypt(buf, uaEcdh, authSecret) {
  const salt = buf.subarray(0, 16), idlen = buf[20], asPub = buf.subarray(21, 21 + idlen), ct = buf.subarray(21 + idlen);
  const h = (k, d) => crypto.createHmac("sha256", k).update(d).digest();
  const ikm = h(h(authSecret, uaEcdh.computeSecret(asPub)), Buffer.concat([Buffer.from("WebPush: info\0"), uaEcdh.getPublicKey(), asPub, Buffer.from([1])]));
  const prk = h(salt, ikm);
  const d = crypto.createDecipheriv("aes-128-gcm", h(prk, Buffer.from("Content-Encoding: aes128gcm\0\x01")).subarray(0, 16), h(prk, Buffer.from("Content-Encoding: nonce\0\x01")).subarray(0, 12));
  d.setAuthTag(ct.subarray(ct.length - 16));
  const pt = Buffer.concat([d.update(ct.subarray(0, ct.length - 16)), d.final()]);
  assert.strictEqual(pt[pt.length - 1], 2, "last-record delimiter");
  return JSON.parse(pt.subarray(0, pt.length - 1).toString());
}
function phone() { // a fake phone: its own keys, as the browser's PushManager would make
  const e = crypto.createECDH("prime256v1"); e.generateKeys(); const auth = crypto.randomBytes(16);
  return { e, auth, sub: (host = "https://fcm.googleapis.com/fcm/send/") => ({ endpoint: host + crypto.randomBytes(9).toString("hex"), keys: { p256dh: WP.b64u(e.getPublicKey()), auth: WP.b64u(auth) } }) };
}

// ---------- 2. subscriptions we refuse (SSRF: only real push services; key sizes)
const p0 = phone(), ok = p0.sub();
assert.ok(WP.validSubscription(ok));
for (const bad of [null, {}, { ...ok, endpoint: "http://fcm.googleapis.com/x" }, { ...ok, endpoint: "https://169.254.169.254/latest" },
  { ...ok, endpoint: "https://evil.example/fcm.googleapis.com" }, { ...ok, endpoint: "https://fcm.googleapis.com.evil.example/x" },
  { ...ok, endpoint: "https://user:pw@fcm.googleapis.com/x" }, { ...ok, endpoint: "https://fcm.googleapis.com:8443/x" },
  { ...ok, keys: { p256dh: ok.keys.p256dh.slice(4), auth: ok.keys.auth } }, { ...ok, keys: { p256dh: ok.keys.p256dh, auth: "AAAA" } },
  { ...ok, endpoint: "https://fcm.googleapis.com/" + "x".repeat(1000) }])
  assert.ok(!WP.validSubscription(bad), JSON.stringify(bad).slice(0, 80));
for (const good of ["https://updates.push.services.mozilla.com/wpush/v2/x", "https://wns2-pn1p.notify.windows.com/w/?token=x", "https://web.push.apple.com/QOx"])
  assert.ok(WP.validSubscription({ ...ok, endpoint: good }), good);
console.log("  ✓ only https endpoints on Google/Mozilla/Microsoft/Apple push services, right key sizes");

// ---------- 3. VAPID: ES256 JWT that verifies with the public key, aud = push service origin, exp ≤ 24 h
const keys = WP.vapidKeys();
const hdr = WP.vapidAuth(ok.endpoint, { ...keys, subject: "mailto:a@b.in" }, 1_000_000);
const [, jwt, k] = hdr.match(/^vapid t=([^,]+), k=(.+)$/);
const [h64, b64, s64] = jwt.split("."); const claims = JSON.parse(WP.unb64u(b64));
const pub = WP.unb64u(keys.publicKey);
const pk = crypto.createPublicKey({ format: "jwk", key: { kty: "EC", crv: "P-256", x: WP.b64u(pub.subarray(1, 33)), y: WP.b64u(pub.subarray(33)) } });
assert.ok(crypto.verify("sha256", Buffer.from(h64 + "." + b64), { key: pk, dsaEncoding: "ieee-p1363" }, WP.unb64u(s64)));
assert.deepStrictEqual([JSON.parse(WP.unb64u(h64)).alg, claims.aud, claims.sub, k], ["ES256", "https://fcm.googleapis.com", "mailto:a@b.in", keys.publicKey]);
assert.ok(claims.exp - 1_000_000 <= 24 * 3600);
console.log("  ✓ VAPID JWT verifies, aud is the push service origin, expires within 24 h");

// ---------- 4. functions/push.js
const KEY = "11111111-2222-3333-4444-555555555555", KEY2 = "66666666-7777-8888-9999-000000000000";
const { store, graph } = require("./_fake.js")({
  clients: [{ id: "c1", name: "Glow Studio", niche: "salon", phone_number_id: "PNID", owner_whatsapp: "919000000001", dashboard_token: KEY, active: true, config: { business: "Glow Studio" } },
            { id: "c2", name: "Shine", niche: "salon", dashboard_token: KEY2, active: true, config: {} }],
  bookings: [
    { id: "b1", client_id: "c1", contact: "9198", date_iso: "2026-12-09", slot: "10:00 AM", status: "completed", paid_at: "2026-12-09T05:00:00Z", amount_paise: 25000 },
    { id: "b2", client_id: "c1", contact: "9197", date_iso: "2026-12-09", slot: "11:00 AM", status: "completed", paid_at: "2026-12-09T06:00:00Z", amount_paise: 150000 },
    { id: "b3", client_id: "c1", contact: "9196", date_iso: "2026-12-09", slot: "12:00 PM", status: "no_show" },
    { id: "b4", client_id: "c1", contact: "9195", date_iso: "2026-12-09", slot: "1:00 PM", status: "confirmed" },
    { id: "b5", client_id: "c1", contact: "9194", date_iso: "2026-12-09", slot: "2:00 PM", status: "cancelled" },
    { id: "x1", client_id: "c2", contact: "9193", date_iso: "2026-12-09", slot: "10:00 AM", status: "completed", paid_at: "2026-12-09T05:00:00Z", amount_paise: 99900 },
  ],
});
const P = require("./push.js");
let ipn = 0;
const call = (method, body, key = KEY) => P.handler({ httpMethod: method, headers: Object.assign({ "x-nf-client-connection-ip": "8.8.8." + (ipn++ % 200) }, key ? { authorization: "Bearer " + key } : {}), body: body == null ? undefined : typeof body === "string" ? body : JSON.stringify(body) });
const out = (r) => JSON.parse(r.body);
const opened = (i, ph) => decrypt(Buffer.from(graph.pushes[i].body), ph.e, ph.auth);

(async () => {
  assert.strictEqual(out(await call("GET")).public_key, null);
  Object.assign(process.env, { VAPID_PUBLIC_KEY: keys.publicKey, VAPID_PRIVATE_KEY: keys.privateKey, VAPID_SUBJECT: "mailto:a@b.in" });
  assert.strictEqual(out(await call("GET")).public_key, keys.publicKey);
  console.log("  ✓ GET gives the VAPID public key (null until Akhil sets it)");

  const A = phone(), B = phone(), subA = A.sub(), subB = B.sub();
  assert.strictEqual((await call("POST", { action: "subscribe", subscription: subA }, null)).statusCode, 401);
  assert.strictEqual((await call("POST", { action: "subscribe", subscription: subA }, "99999999-2222-3333-4444-555555555555")).statusCode, 401);
  assert.strictEqual((await call("POST", "{oops")).statusCode, 400);
  assert.strictEqual((await call("POST", "x".repeat(5000))).statusCode, 413);
  assert.strictEqual((await call("POST", { action: "subscribe", subscription: { ...subA, endpoint: "https://169.254.169.254/x" } })).statusCode, 400);
  assert.strictEqual((await call("POST", { action: "nope" })).statusCode, 400);
  assert.strictEqual((await call("POST", { action: "subscribe", subscription: subA })).statusCode, 200);
  assert.strictEqual((await call("POST", { action: "subscribe", subscription: subA })).statusCode, 200); // same phone again → still one row
  assert.strictEqual((await call("POST", { action: "subscribe", subscription: subB, lang: "en" })).statusCode, 200);
  assert.deepStrictEqual(store.push_subs.map((s) => [s.client_id, s.lang]), [["c1", "te"], ["c1", "en"]]);
  console.log("  ✓ subscribe: needs the dashboard key, refuses bad JSON/size/endpoints, one row per phone, Telugu by default");

  let r = out(await call("POST", { action: "test" }));
  assert.strictEqual(r.sent, 2);
  const byUrl = (u) => graph.pushes.findIndex((p) => p.url === u);
  const tA = opened(byUrl(subA.endpoint), A), tB = opened(byUrl(subB.endpoint), B);
  assert.strictEqual(tA.title, "BotBhai పని చేస్తోంది"); assert.strictEqual(tB.title, "BotBhai is on");
  const h0 = graph.pushes[0].headers;
  assert.ok(/^vapid t=/.test(h0.Authorization) && h0["Content-Encoding"] === "aes128gcm" && h0.TTL && h0.Urgency === "high");
  console.log("  ✓ test push reaches both phones, encrypted, each in its own language");

  graph.pushes = [];
  await P.handoff(store.clients[0], "919811112222", "⚠️ Unhappy customer Ravi: \"where is my booking\" — bot paused");
  const hA = opened(graph.pushes.findIndex((p) => p.url === subA.endpoint), A);
  assert.strictEqual(hA.title, "కస్టమర్ మీ కోసం ఎదురుచూస్తున్నారు"); assert.ok(hA.title.length <= 60);
  assert.strictEqual(hA.url, "/inbox.html?open=919811112222"); assert.ok(hA.body.includes("Ravi"));
  console.log("  ✓ hand-over push opens that chat in the inbox; Telugu title under 60 characters");

  // other salon: its key can't remove salon 1's phone; salon 2 pushes never reach salon 1's phones
  await call("POST", { action: "unsubscribe", endpoint: subA.endpoint }, KEY2);
  assert.strictEqual(store.push_subs.filter((s) => s.client_id === "c1").length, 2);
  graph.pushes = []; await P.pushClient("c2", () => ({ title: "x" }));
  assert.strictEqual(graph.pushes.length, 0);
  console.log("  ✓ one salon can't touch another salon's phones");

  // a phone that uninstalled the app: push service says 410 → row deleted
  graph.pushStatus = { [subB.endpoint]: 410 };
  r = out(await call("POST", { action: "test" }));
  assert.strictEqual(r.sent, 1); assert.deepStrictEqual(store.push_subs.map((s) => s.endpoint), [subA.endpoint]);
  console.log("  ✓ 410 from the push service removes that phone");

  // 9 PM summary (dayclose), Telugu
  graph.pushes = [];
  const s = DS.summary(store.bookings.filter((b) => b.client_id === "c1"), "2026-12-09");
  assert.deepStrictEqual(s, { bookings: 4, came: 2, no_show: 1, open: 1, collected_paise: 175000 });
  assert.strictEqual(await P.daySummaries("2026-12-09"), 1);
  const sum = opened(0, A);
  assert.strictEqual(sum.title, "ఈరోజు లెక్క");
  assert.strictEqual(sum.body, "బుకింగ్‌లు 4 · వచ్చినవారు 2 · రానివారు 1 · వసూలు ₹1,750 · ఇంకా గుర్తించనివి 1");
  assert.strictEqual(DS.text(s, "en").body, "4 bookings · 2 came · 1 didn't come · ₹1,750 collected · 1 not marked yet");
  assert.strictEqual(DS.text(DS.summary([], "2026-12-09"), "te").body, "ఈరోజు బుకింగ్‌లు లేవు.");
  assert.strictEqual(DS.summary([{ date_iso: "2026-12-09", status: "completed", paid_at: "x", amount_paise: "1e20" }, null, { date_iso: "2026-12-09", status: "completed", paid_at: "x", amount_paise: -5 }], "2026-12-09").collected_paise, 0);
  console.log("  ✓ daily summary: bookings, came, didn't come, ₹ collected; bad amounts ignored");

  // the 9 PM job sends it too
  graph.pushes = [];
  const dc = await require("./dayclose.js").handler({ queryStringParameters: { date: "2026-12-09" } });
  assert.ok(/summary pushes 1/.test(dc.body), dc.body);
  console.log("  ✓ dayclose (9 PM) pushes the summary");

  // max 10 phones per salon: the oldest drops off
  for (let i = 0; i < 11; i++) { await call("POST", { action: "subscribe", subscription: phone().sub() }); await new Promise((r) => setTimeout(r, 2)); }
  assert.strictEqual(store.push_subs.filter((x) => x.client_id === "c1").length, 10);
  assert.ok(!store.push_subs.some((x) => x.endpoint === subA.endpoint));
  console.log("  ✓ max 10 phones per salon");

  // no keys set → nothing sent, nothing thrown
  delete process.env.VAPID_PRIVATE_KEY; graph.pushes = [];
  assert.strictEqual(await P.handoff(store.clients[0], "9198", "x"), 0);
  console.log("push tests passed");
})().catch((e) => { console.error(e); process.exit(1); });
