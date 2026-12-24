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
const { store, graph } = require("./_fake.js")({ clients: [client("m1", "106540352242922"), client("d1", "551146733492"), client("t1", "14155238886"), client("s1", "d360-test-line")] });
const WA = require("../waprovider.js");
const { handler } = require("./whatsapp.js");
const fx = (f) => fs.readFileSync(path.join(__dirname, "..", "fixtures", "wa", f), "utf8");

// Fake 360dialog and Twilio APIs on top of the Supabase/Meta fake
const out = { d360: [], twilio: [], hooks: [] };
const baseFetch = global.fetch;
global.fetch = async (url, opts = {}) => {
  const ok = (data) => ({ ok: true, status: 200, text: async () => JSON.stringify(data), json: async () => data });
  if (/^https:\/\/waba-(sandbox|v2)\.360dialog\.io\//.test(url)) {
    if (/\/configs\/webhook$/.test(url)) { out.hooks.push({ url, headers: opts.headers, body: JSON.parse(opts.body) }); return out.hookFails ? { ok: false, status: 401, json: async () => ({}), text: async () => "" } : ok({ url: "set" }); }
    out.d360.push({ url, headers: opts.headers, body: JSON.parse(opts.body) }); return ok({ messages: [{ id: "wamid.out" }] });
  }
  if (url.startsWith("https://api.twilio.com/")) { out.twilio.push({ url, headers: opts.headers, form: Object.fromEntries(new URLSearchParams(opts.body)) }); return ok({ sid: "SMout" }); }
  return baseFetch(url, opts);
};
const metaSent = () => graph.sent.filter((m) => m.type);
const use = (env) => { for (const k of ["WA_PROVIDER", "D360_API_KEY", "D360_WEBHOOK_KEY", "D360_BASE", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_WEBHOOK_URL", "TWILIO_CONTENT_SIDS"]) delete process.env[k]; Object.assign(process.env, env); };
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
  use({ WA_PROVIDER: "d360", D360_API_KEY: "test-key", D360_WEBHOOK_KEY: dkey, D360_BASE: "https://waba-v2.360dialog.io/" });
  const db_ = fx("d360-text.json").trim();
  r = await handler({ httpMethod: "POST", headers: { Authorization: `Bearer ${dkey}` }, body: db_ });
  assert.strictEqual(r.statusCode, 200);
  const dmsg = out.d360.filter((c) => c.body.type);
  assert.strictEqual(dmsg.length > 0, true); assert.strictEqual(dmsg[0].url, "https://waba-v2.360dialog.io/messages");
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
  delete process.env.D360_WEBHOOK_KEY; delete process.env.D360_API_KEY; assert.strictEqual(WA.webhookKey(), "");
  assert.strictEqual((await handler({ httpMethod: "POST", headers: { Authorization: "Bearer " }, body: fresh(db_, "wamid.unset") })).statusCode, 401);
  assert.strictEqual(out.d360.length, nD); console.log("  ✓ 360dialog: refused without our shared key, with a wrong or short key, and when no key is set at all");
  process.env.D360_API_KEY = "test-key"; const derived = WA.webhookKey(); // no D360_WEBHOOK_KEY: worked out from the API key, so one secret is enough
  assert.match(derived, /^[0-9a-f]{64}$/); assert.notStrictEqual(derived, WA.webhookKey({ D360_API_KEY: "another-key" }));
  assert.strictEqual((await handler({ httpMethod: "POST", headers: {}, queryStringParameters: { k: "0".repeat(64) }, body: fresh(db_, "wamid.derived-bad") })).statusCode, 401);
  r = await handler({ httpMethod: "POST", headers: {}, queryStringParameters: { k: derived }, body: fresh(db_, "wamid.derived-ok") });
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(out.d360.length > nD, true); console.log("  ✓ 360dialog: with only the API key set, the webhook key is worked out from it and checked the same way");
  const nD2 = out.d360.length;
  process.env.D360_WEBHOOK_KEY = dkey;
  r = await handler({ httpMethod: "POST", headers: {}, queryStringParameters: { k: dkey }, body: fresh(db_, "wamid.query-key") });
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(out.d360.length > nD2, true); console.log("  ✓ 360dialog: the key is also accepted on the webhook address, for the test line");

  // ---------- 360dialog's free test line: 25 requests in all and no tap lists of our own
  process.env.D360_BASE = "https://waba-sandbox.360dialog.io/v1/"; const nS = out.d360.length;
  r = await handler({ httpMethod: "POST", headers: {}, queryStringParameters: { k: dkey }, body: fresh(db_, "wamid.test-line") });
  const sb = out.d360.slice(nS);
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(sb.length, 1); assert.strictEqual(sb[0].url, "https://waba-sandbox.360dialog.io/v1/messages");
  assert.strictEqual(sb[0].body.type, "text"); assert.match(sb[0].body.text.body, /• Book a service/); assert.strictEqual(sb[0].body.to, "919812345678");
  assert.strictEqual(WA.capabilities().tapButtons, false); assert.strictEqual(WA.capabilities().testLine, true); assert.strictEqual(WA.capabilities({ WA_PROVIDER: "d360" }).tapButtons, true);
  const flat = JSON.stringify({ contacts: [{ profile: { name: "Ravi K" }, wa_id: "919812345678" }], messages: [{ from: "919812345678", id: "wamid.test-line-flat", timestamp: "1798150060", type: "text", text: { body: "hi" } }] });
  const nF = out.d360.length; r = await handler({ httpMethod: "POST", headers: {}, queryStringParameters: { k: dkey }, body: flat });
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(out.d360.length, nF + 1); assert.strictEqual(out.d360[nF].body.to, "919812345678");
  assert.strictEqual(store.sessions.some((x) => x.client_id === "s1"), true); assert.strictEqual(WA.inbound({ body: db_ }).entry[0].changes[0].value.metadata.phone_number_id, "d360-test-line");
  console.log("  ✓ 360dialog test line: one request per reply (no read receipt), choices listed as lines to type; filed under the fixed test id, wrapped or unwrapped");

  // ---------- setup check (wasetup.js): registers the 360dialog webhook with the key already in settings, and never shows it
  const setup = require("./wasetup.js").handler;
  process.env.URL = "https://botbhai.example"; process.env.SITE_NAME = "botbhai-site"; delete process.env.D360_WEBHOOK_KEY;
  const get = async (headers = {}, extra = {}) => { const res = await setup(Object.assign({ httpMethod: "GET", headers }, extra)); return { res, j: JSON.parse(res.body) }; };
  const dbUrl = process.env.SUPABASE_URL; delete process.env.SUPABASE_URL;                       // no database yet: says so, and calls nobody
  let g = await get(); assert.strictEqual(g.res.statusCode, 200); assert.strictEqual(g.j.ok, false); assert.match(g.j.database, /^not set/); assert.match(g.j.webhook, /^not set: waiting/); assert.strictEqual(out.hooks.length, 0);
  process.env.SUPABASE_URL = dbUrl;
  g = await get(); r = g.res;                                                                    // test line, opened on the live address
  assert.strictEqual(r.statusCode, 200); assert.strictEqual(g.j.webhook, "registered for botbhai.example"); assert.strictEqual(g.j.provider, "d360"); assert.strictEqual(g.j.ok, true); assert.strictEqual(g.j.database, "set");
  assert.strictEqual(out.hooks[0].url, "https://waba-sandbox.360dialog.io/v1/configs/webhook"); assert.strictEqual(out.hooks[0].headers["D360-API-KEY"], "test-key");
  assert.strictEqual(out.hooks[0].body.url, "https://botbhai.example/.netlify/functions/whatsapp?k=" + derived);
  assert.ok(!r.body.includes(derived) && !r.body.includes("test-key")); assert.strictEqual(r.headers["Cache-Control"], "no-store");
  g = await get({ host: "6af776420b1a6c97f00c2889--botbhai-site.netlify.app" });               // opened on a test deploy of this same site: that deploy is registered
  assert.strictEqual(out.hooks[1].body.url, "https://6af776420b1a6c97f00c2889--botbhai-site.netlify.app/.netlify/functions/whatsapp?k=" + derived); assert.match(g.j.webhook, /^registered for 6af7/);
  const so = require("./wasetup.js")._siteOrigin;                                                // a made-up host never becomes the webhook address
  for (const host of ["evil.example", "x--other-site.netlify.app", "botbhai-site.netlify.app.evil.example", "a--botbhai-site.netlify.app:8443", ""]) assert.strictEqual(so({ headers: { host } }), "https://botbhai.example", host);
  assert.strictEqual(so({ headers: { host: "evil.example" } }, { SITE_NAME: "botbhai-site" }), "");
  process.env.D360_BASE = "https://waba-v2.360dialog.io"; await get();                           // a real number: key as a header
  assert.strictEqual(out.hooks[2].url, "https://waba-v2.360dialog.io/v1/configs/webhook"); assert.strictEqual(out.hooks[2].body.url, "https://botbhai.example/.netlify/functions/whatsapp");
  assert.strictEqual(out.hooks[2].body.headers.Authorization, "Bearer " + derived);
  out.hookFails = true; g = await get(); assert.strictEqual(g.j.webhook, "failed: 360dialog answered 401"); assert.strictEqual(g.j.ok, false); out.hookFails = false;
  assert.strictEqual((await get()).res.statusCode, 429); assert.strictEqual(out.hooks.length, 4);                                 // 4 a day, then no more calls go out
  assert.strictEqual((await setup({ httpMethod: "POST", headers: {} })).statusCode, 405);
  assert.strictEqual((await get({}, { rawQuery: "x=".padEnd(300, "y") })).res.statusCode, 414);
  delete process.env.D360_API_KEY; assert.strictEqual(WA.webhookKey(), "");
  console.log("  ✓ setup check: registers this deploy's own address with 360dialog (key on the address for the test line, as a header for a real number), shows no key, waits for the database, 4 a day");
  delete process.env.SITE_NAME;
  process.env.D360_API_KEY = "test-key"; process.env.D360_BASE = "https://waba-sandbox.360dialog.io/v1/"; process.env.D360_WEBHOOK_KEY = dkey;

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
  const tpl = { name: "salon_reminder_24h", language: { code: "te" }, components: [{ type: "header", parameters: [{ type: "image", image: { link: "https://botbhai.example/cards/demo/r.png" } }] }, { type: "body", parameters: [{ type: "text", text: "Ravi" }, { type: "text", text: "7:00 PM" }] }, { type: "button", sub_type: "quick_reply", index: "0", parameters: [{ type: "payload", payload: "confirm" }] }] };
  await assert.rejects(WA.send("14155238886", { to: "919812345678", type: "template", template: tpl }), /no Content SID for template salon_reminder_24h \(te\)/);
  assert.match(WA.capabilities().templates, /^off/); assert.strictEqual(WA.capabilities().tapButtons, false);
  const HX = "HX" + "a".repeat(32), HX2 = "HX" + "b".repeat(32);
  process.env.TWILIO_CONTENT_SIDS = JSON.stringify({ salon_reminder_24h: HX, "salon_reminder_24h:te": HX2, broken: "not-a-sid" });
  const nTpl = out.twilio.length;
  await WA.send("14155238886", { to: "919812345678", type: "template", template: tpl }, { lastInboundAt: "2026-12-01T00:00:00Z", nowMs: now }); // templates are not bound by the window
  const tf = out.twilio[nTpl].form; assert.strictEqual(tf.ContentSid, HX2); assert.strictEqual(tf.Body, undefined); assert.strictEqual(tf.MediaUrl, undefined);
  assert.deepStrictEqual(JSON.parse(tf.ContentVariables), { 1: "Ravi", 2: "7:00 PM", 3: "https://botbhai.example/cards/demo/r.png", 4: "confirm" });
  await WA.send("14155238886", { to: "919812345678", type: "template", template: { name: "salon_reminder_24h", language: { code: "hi" } } });
  assert.strictEqual(out.twilio[nTpl + 1].form.ContentSid, HX); assert.strictEqual(out.twilio[nTpl + 1].form.ContentVariables, undefined);
  await assert.rejects(WA.send("14155238886", { to: "919812345678", type: "template", template: { name: "broken" } }), /no Content SID/);
  assert.match(WA.capabilities().templates, /^on for 3 template/); delete process.env.TWILIO_CONTENT_SIDS;
  console.log("  ✓ Twilio templates: sent by Content SID with numbered values, language-specific first; refused with a clear error when no SID is set");
  const img = WA._twilioText({ type: "image", image: { link: "https://botbhai.example/cards/demo/a.png", caption: "" } }); assert.strictEqual(img, "");
  const nImg = out.twilio.length;
  await WA.send("14155238886", { to: "919812345678", type: "image", image: { link: "https://botbhai.example/cards/demo/a.png", caption: "" } });
  assert.strictEqual(out.twilio[nImg].form.MediaUrl, "https://botbhai.example/cards/demo/a.png"); assert.strictEqual(out.twilio[nImg].form.Body, undefined);
  assert.deepStrictEqual(await WA.send("14155238886", { messaging_product: "whatsapp", status: "read", message_id: "x" }), { skipped: "read receipt" });
  console.log("  ✓ Twilio sends: text inside the window, picture by link, read receipts skipped");
  use({ WA_PROVIDER: "d360", D360_WEBHOOK_KEY: dkey }); await assert.rejects(WA.send("551146733492", { to: "919812345678", type: "text", text: { body: "x" } }), /D360_API_KEY/);
  use({ WA_PROVIDER: "twilio" }); await assert.rejects(WA.send("14155238886", { to: "919812345678", type: "text", text: { body: "x" } }), /TWILIO_ACCOUNT_SID/);
  console.log("  ✓ a missing provider key is a clear error, never a silent send elsewhere");
  assert.ok(store.processed.length >= 3);
  console.log("\nwaprovider tests passed");
})().catch((e) => { console.error(e); process.exit(1); });
