// Provider layer (core/waprovider.js): the same webhook handler, driven through Meta direct, 360dialog and Twilio
// with the sample messages in core/fixtures/wa/. Supabase and every provider API are in-memory fakes.
// Run: node 01-botbhai/botbhai/core/functions/waprovider.test.js
const assert = require("assert");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
process.env.NO_DELAY = "1";
process.env.SITE_URL = "https://botbhai.example";
const client = (id, pnid) => ({ id, name: "Glow Studio", niche: "salon", phone_number_id: pnid, owner_whatsapp: "919000000000", active: true, config: { capacity: 1 }, dashboard_token: id.repeat(18) });
const { store, graph } = require("./_fake.js")({ clients: [client("m1", "106540352242922"), client("d1", "551146733492"), client("t1", "14155238886")] });
const WA = require("../waprovider.js");
const { handler } = require("./whatsapp.js");
const fx = (f) => fs.readFileSync(path.join(__dirname, "..", "fixtures", "wa", f), "utf8");

// Fake 360dialog and Twilio APIs on top of the Supabase/Meta fake
const out = { d360: [], twilio: [] };
const baseFetch = global.fetch;
global.fetch = async (url, opts = {}) => {
  const ok = (data) => ({ ok: true, status: 200, text: async () => JSON.stringify(data), json: async () => data });
  if (/^https:\/\/waba-(sandbox|v2)\.360dialog\.io\//.test(url)) { out.d360.push({ url, headers: opts.headers, body: JSON.parse(opts.body) }); return ok({ messages: [{ id: "wamid.out" }] }); }
  if (url.startsWith("https://api.twilio.com/")) { out.twilio.push({ url, headers: opts.headers, form: Object.fromEntries(new URLSearchParams(opts.body)) }); return ok({ sid: "SMout" }); }
  return baseFetch(url, opts);
};
const metaSent = () => graph.sent.filter((m) => m.type);
const use = (env) => { for (const k of ["WA_PROVIDER", "D360_API_KEY", "D360_WEBHOOK_KEY", "D360_BASE", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WEBHOOK_URL"]) delete process.env[k]; Object.assign(process.env, env); };
const SID = "AC" + "0".repeat(32); // built here so no secret scanner mistakes a sample for a real account id
const withId = (body, id) => body.replace(/SM00000000000000000000000000000001/g, id);

(async () => {
  // ---------- names and the 24-hour window
  assert.strictEqual(WA.providerName({}), "meta"); assert.strictEqual(WA.providerName({ WA_PROVIDER: " Twilio " }), "twilio");
  assert.strictEqual(WA.providerName({ WA_PROVIDER: "baileys" }), "meta"); console.log("  ✓ Meta direct is the default; an unknown provider name is never trusted");
  const now = Date.parse("2026-12-25T10:00:00Z");
  assert.strictEqual(WA.windowOpen("2026-12-24T10:00:01Z", now), true);  // 23 h 59 m 59 s ago
  assert.strictEqual(WA.windowOpen("2026-12-24T10:00:00Z", now), false); // exactly 24 h: shut
  assert.strictEqual(WA.windowOpen(null, now), false); assert.strictEqual(WA.windowOpen("not a date", now), false);
  assert.strictEqual(WA.windowOpen("2026-12-25T10:05:00Z", now), false); console.log("  ✓ 24-hour window: open under 24 h, shut at 24 h, shut when unknown or in the future");

  // ---------- Meta direct: unchanged
  use({});
  const mb = fx("meta-text.json").trim();
  const sign = (b) => "sha256=" + crypto.createHmac("sha256", "appsecret").update(b).digest("hex");
  let r = await handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(mb) }, body: mb });
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(JSON.parse(r.body).ok, true);
  assert.strictEqual(metaSent().length > 0, true); assert.strictEqual(metaSent()[0].to, "919812345678");
  assert.strictEqual(out.d360.length + out.twilio.length, 0); console.log("  ✓ Meta direct: sample message answered through the Graph API, as before");
  assert.strictEqual((await handler({ httpMethod: "POST", headers: { "x-hub-signature-256": "sha256=00" }, body: mb })).statusCode, 401);
  const nMeta = metaSent().length;
  await handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(mb) }, body: mb });
  assert.strictEqual(metaSent().length, nMeta); console.log("  ✓ Meta direct: forged signature refused, repeat ignored");

  // ---------- 360dialog
  const dkey = "d".repeat(32);
  use({ WA_PROVIDER: "d360", D360_API_KEY: "test-key", D360_WEBHOOK_KEY: dkey, D360_BASE: "https://waba-sandbox.360dialog.io/v1/" });
  const db_ = fx("d360-text.json").trim();
  r = await handler({ httpMethod: "POST", headers: { Authorization: `Bearer ${dkey}` }, body: db_ });
  assert.strictEqual(r.statusCode, 200);
  const dmsg = out.d360.filter((c) => c.body.type);
  assert.strictEqual(dmsg.length > 0, true); assert.strictEqual(dmsg[0].url, "https://waba-sandbox.360dialog.io/v1/messages");
  assert.strictEqual(dmsg[0].headers["D360-API-KEY"], "test-key"); assert.strictEqual(dmsg[0].body.to, "919812345678");
  assert.strictEqual(dmsg[0].body.messaging_product, "whatsapp"); assert.strictEqual(dmsg[0].body.interactive.type, "list");
  assert.strictEqual(metaSent().length, nMeta); console.log("  ✓ 360dialog: sample message answered at its own address with its key header; tap list kept; nothing sent to Meta");
  const nD = out.d360.length;
  await handler({ httpMethod: "POST", headers: { authorization: `Bearer ${dkey}` }, body: db_ });
  assert.strictEqual(out.d360.length, nD); console.log("  ✓ 360dialog: repeat ignored");
  const fresh = (b, id) => b.replace("wamid.SAMPLE-D360-0001", id);
  for (const [why, ev] of [["no key sent", { headers: {} }], ["wrong key", { headers: { Authorization: "Bearer " + "x".repeat(32) } }], ["Meta-style signature only", { headers: { "x-hub-signature-256": sign(db_) } }]]) {
    assert.strictEqual((await handler(Object.assign({ httpMethod: "POST", body: fresh(db_, "wamid.bad-" + why) }, ev))).statusCode, 401, why);
  }
  process.env.D360_WEBHOOK_KEY = "short"; assert.strictEqual((await handler({ httpMethod: "POST", headers: { Authorization: "Bearer short" }, body: fresh(db_, "wamid.short") })).statusCode, 401);
  delete process.env.D360_WEBHOOK_KEY; assert.strictEqual((await handler({ httpMethod: "POST", headers: { Authorization: "Bearer " }, body: fresh(db_, "wamid.unset") })).statusCode, 401);
  assert.strictEqual(out.d360.length, nD); console.log("  ✓ 360dialog: refused without our shared key, with a wrong or short key, and when the key is not set");
  process.env.D360_WEBHOOK_KEY = dkey;
  r = await handler({ httpMethod: "POST", headers: {}, queryStringParameters: { k: dkey }, body: fresh(db_, "wamid.query-key") });
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(out.d360.length > nD, true); console.log("  ✓ 360dialog: the key is also accepted on the webhook address, for the test line");

  // ---------- Twilio
  const turl = "https://botbhai.example/.netlify/functions/whatsapp";
  use({ WA_PROVIDER: "twilio", TWILIO_ACCOUNT_SID: SID, TWILIO_AUTH_TOKEN: "twilio-token", TWILIO_WEBHOOK_URL: turl });
  const tb = fx("twilio-text.form");
  const tsign = (b, url = turl, tok = "twilio-token") => WA.twilioSignature(url, Object.fromEntries(new URLSearchParams(b)), tok);
  // the signature code agrees with Twilio's long-published example (checked against Twilio's own library on 25 Dec 2026)
  assert.strictEqual(WA.twilioSignature("https://mycompany.com/myapp.php?foo=1&bar=2", { CallSid: "CA1234567890ABCDE", Caller: "+12349013030", Digits: "1234", From: "+12349013030", To: "+18005551212" }, "12345"), "0/KCTR6DLpKmkAf8muzZqo1nDgQ=");
  r = await handler({ httpMethod: "POST", headers: { "X-Twilio-Signature": tsign(tb), "content-type": "application/x-www-form-urlencoded" }, body: tb });
  assert.strictEqual(r.statusCode, 200); assert.match(r.headers["Content-Type"], /^text\/xml/); assert.strictEqual(r.body, "<Response></Response>");
  assert.strictEqual(out.twilio.length > 0, true);
  const t0 = out.twilio[0];
  assert.strictEqual(t0.url, `https://api.twilio.com/2010-04-01/Accounts/${SID}/Messages.json`);
  assert.strictEqual(t0.form.From, "whatsapp:+14155238886"); assert.strictEqual(t0.form.To, "whatsapp:+919812345678");
  assert.strictEqual(t0.headers.Authorization, "Basic " + Buffer.from(`${SID}:twilio-token`).toString("base64"));
  assert.match(t0.form.Body, /I'm Meera/); assert.match(t0.form.Body, /• Book a service/); assert.ok(t0.form.Body.length <= 1600);
  assert.strictEqual(metaSent().length, nMeta); console.log("  ✓ Twilio: sample message answered through Twilio's API as plain text with the choices listed; empty TwiML returned");
  const nT = out.twilio.length;
  await handler({ httpMethod: "POST", headers: { "x-twilio-signature": tsign(tb) }, body: tb });
  assert.strictEqual(out.twilio.length, nT); console.log("  ✓ Twilio: repeat ignored");
  const tb2 = withId(tb, "SM" + "2".repeat(32));
  assert.strictEqual((await handler({ httpMethod: "POST", headers: { "x-twilio-signature": tsign(tb) }, body: tb2 })).statusCode, 401);           // signature of another body
  assert.strictEqual((await handler({ httpMethod: "POST", headers: {}, body: tb2 })).statusCode, 401);                                              // none
  assert.strictEqual((await handler({ httpMethod: "POST", headers: { "x-twilio-signature": tsign(tb2, turl + "?x=1") }, body: tb2 })).statusCode, 401); // signed for another address
  assert.strictEqual((await handler({ httpMethod: "POST", headers: { "x-twilio-signature": tsign(tb2, turl, "other") }, body: tb2 })).statusCode, 401); // another account's token
  delete process.env.TWILIO_WEBHOOK_URL; assert.strictEqual((await handler({ httpMethod: "POST", headers: { "x-twilio-signature": tsign(tb2) }, body: tb2 })).statusCode, 401);
  process.env.TWILIO_WEBHOOK_URL = turl; delete process.env.TWILIO_AUTH_TOKEN; assert.strictEqual((await handler({ httpMethod: "POST", headers: { "x-twilio-signature": tsign(tb2) }, body: tb2 })).statusCode, 401);
  process.env.TWILIO_AUTH_TOKEN = "twilio-token";
  assert.strictEqual(out.twilio.length, nT); console.log("  ✓ Twilio: refused on a wrong, missing or misaddressed signature, and when the address or token is not set");
  const ts = fx("twilio-status.form");
  r = await handler({ httpMethod: "POST", headers: { "x-twilio-signature": tsign(ts) }, body: ts });
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(out.twilio.length, nT); console.log("  ✓ Twilio: a delivery report gets no bot reply");
  const media = withId(tb, "SM" + "3".repeat(32)).replace("Body=hi", "Body=").replace("NumMedia=0", "NumMedia=1") + "&MediaUrl0=https%3A%2F%2Fapi.twilio.com%2Fmedia%2FME1&MediaContentType0=image%2Fjpeg";
  r = await handler({ httpMethod: "POST", headers: { "x-twilio-signature": tsign(media) }, body: media });
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(out.twilio.length, nT); console.log("  ✓ Twilio: a photo with no words is skipped, like a reaction");

  // ---------- sending rules
  await assert.rejects(WA.send("14155238886", { messaging_product: "whatsapp", to: "919812345678", type: "text", text: { body: "hello" } }, { lastInboundAt: "2026-12-23T00:00:00Z", nowMs: now }), /window closed/);
  assert.strictEqual(out.twilio.length, nT); console.log("  ✓ free text is refused before any provider is called when the 24-hour window is shut");
  await WA.send("14155238886", { messaging_product: "whatsapp", to: "919812345678", type: "text", text: { body: "hello" } }, { lastInboundAt: "2026-12-25T09:00:00Z", nowMs: now });
  assert.strictEqual(out.twilio.length, nT + 1); assert.strictEqual(out.twilio[nT].form.Body, "hello");
  await assert.rejects(WA.send("14155238886", { to: "919812345678", type: "template", template: { name: "x" } }), /Content SID/);
  const img = WA._twilioText({ type: "image", image: { link: "https://botbhai.example/cards/demo/a.png", caption: "" } }); assert.strictEqual(img, "");
  await WA.send("14155238886", { to: "919812345678", type: "image", image: { link: "https://botbhai.example/cards/demo/a.png", caption: "" } });
  assert.strictEqual(out.twilio[nT + 1].form.MediaUrl, "https://botbhai.example/cards/demo/a.png"); assert.strictEqual(out.twilio[nT + 1].form.Body, undefined);
  assert.deepStrictEqual(await WA.send("14155238886", { messaging_product: "whatsapp", status: "read", message_id: "x" }), { skipped: "read receipt" });
  console.log("  ✓ Twilio sends: text inside the window, picture by link, read receipts skipped, templates refused until wired");
  use({ WA_PROVIDER: "d360", D360_WEBHOOK_KEY: dkey }); await assert.rejects(WA.send("551146733492", { to: "919812345678", type: "text", text: { body: "x" } }), /D360_API_KEY/);
  use({ WA_PROVIDER: "twilio" }); await assert.rejects(WA.send("14155238886", { to: "919812345678", type: "text", text: { body: "x" } }), /TWILIO_ACCOUNT_SID/);
  console.log("  ✓ a missing provider key is a clear error, never a silent send elsewhere");
  assert.ok(store.processed.length >= 3);
  console.log("\nwaprovider tests passed");
})().catch((e) => { console.error(e); process.exit(1); });
