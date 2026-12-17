// Server-side regression tests for the review agent's findings. Run: NO_DELAY=1 node core/functions/hardening.test.js
process.env.NO_DELAY = "1"; process.env.SITE_URL = "https://botbhai.example";
// A218: fixed clock (Friday 13 Nov 2026, 10:00 IST, still ticking) so "next monday" never lands on the
// day the A50 tests book (today + 4 / + 5 days). Before this, every Thursday run failed.
{ const RealDate = Date, t0 = RealDate.now(), base = RealDate.parse("2026-11-13T04:30:00Z");
  global.Date = class extends RealDate { constructor(...a) { if (a.length) super(...a); else super(base + RealDate.now() - t0); } static now() { return base + RealDate.now() - t0; } }; }
const assert = require("assert");
const crypto = require("crypto");
const { store, graph } = require("./_fake.js")({
  clients: [
    { id: "s1", name: "Glow", niche: "salon", phone_number_id: "PN1", owner_whatsapp: "919000000001", meta_page_id: "100200300", active: true, config: { capacity: 1, business: "Glow Studio", review_link: "https://search.google.com/local/writereview?placeid=ChIJN1t_tDeuEmsRUsoyG83frY4" } },
    { id: "11111111-2222-3333-4444-555555555555", name: "Web Salon", niche: "salon", phone_number_id: "PN2", active: true, config: { capacity: 1 } },
  ],
  vault: [{ name: "client:s1:meta_page", secret: "pt" }],
});
const wa = require("./whatsapp.js"), chat = require("./chat.js"), reminders = require("./reminders.js"), metaleads = require("./metaleads.js");
const L = require("./_lib.js");
const sign = (b) => "sha256=" + crypto.createHmac("sha256", "appsecret").update(b).digest("hex");
const post = (h, payload) => { const body = JSON.stringify(payload); return h({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(body) }, body }); };
let mid = 0, tok = 0;
const pass = () => "pass-" + (++tok); // fake Turnstile: tokens starting "pass-" verify once (like Cloudflare's single-use tokens)
const msgFrom = (from, m, id) => ({ entry: [{ changes: [{ value: { metadata: { phone_number_id: "PN1" }, contacts: [{ profile: { name: "C" } }], messages: [Object.assign({ from, id: id || "wamid." + (++mid) }, m)] } }] }] });
const say = (from, text, id) => post(wa.handler, msgFrom(from, { type: "text", text: { body: text } }, id));
const tap = (from, title) => post(wa.handler, msgFrom(from, { type: "interactive", interactive: { list_reply: { id: "t:" + title, title } } }));
const toCustomer = (to) => graph.sent.filter((m) => m.to === to && m.type);
let n = 0; const ok = async (name, fn) => { await fn(); n++; console.log("  ✓", name); };

(async () => {
  console.log("BotBhai hardening tests (server)");
  await ok("#2 Meta retries the same message: handled once, one booking, one confirmation", async () => {
    for (const t of ["book", "facial", "next monday", "4 pm"]) await say("919811100001", t);
    const id = "wamid.DUP";
    await Promise.all([say("919811100001", "Asha", id), say("919811100001", "Asha", id)]);
    assert.strictEqual(store.bookings.filter((b) => b.contact === "919811100001").length, 1);
    assert.strictEqual(toCustomer("919811100001").filter((m) => m.text && /Booking confirmed/.test(m.text.body)).length, 1);
  });
  await ok("#2 two customers race for the last chair: one wins, the other is offered other slots", async () => {
    for (const c of ["912222222222", "913333333333"]) for (const t of ["book", "facial", "next monday", "7 pm"]) await say(c, t);
    await Promise.all([say("912222222222", "Ravi"), say("913333333333", "Kiran")]);
    const at7 = store.bookings.filter((b) => b.date_iso && b.slot === "7:00 PM" && b.status === "confirmed");
    assert.strictEqual(at7.length, 1);
    const loser = at7[0].contact === "912222222222" ? "913333333333" : "912222222222";
    const last = toCustomer(loser).slice(-2).map((m) => (m.text && m.text.body) || (m.interactive && m.interactive.body.text)).join(" | ");
    assert.match(last, /someone grabbed 7:00 PM/); assert.doesNotMatch(last, /Booking confirmed/);
  });
  await ok("#4 a customer reply after a reminder keeps the 'already sent' flag (no duplicate reminder)", async () => {
    const lead = store.leads.find((l) => l.contact === "919811100001");
    lead.details = Object.assign({}, lead.details, { reminders: { day_before: "2026-10-12T05:00:00Z" } });
    await say("919811100001", "ok thanks");
    assert.ok(store.leads.find((l) => l.contact === "919811100001").details.reminders.day_before);
  });
  await ok("#14 reactions and stickers from an opted-out customer get no reply", async () => {
    await say("914444444444", "hi"); await say("914444444444", "STOP");
    const before = toCustomer("914444444444").length;
    await post(wa.handler, msgFrom("914444444444", { type: "reaction", reaction: { emoji: "👍" } }));
    await post(wa.handler, msgFrom("914444444444", { type: "sticker", sticker: { id: "x" } }));
    await say("914444444444", "worst service ever");
    assert.strictEqual(toCustomer("914444444444").length, before);
  });
  await ok("#3 website-chat bookings reach the same calendar and respect capacity", async () => {
    const c = "11111111-2222-3333-4444-555555555555";
    const web = (visitor, text) => chat.handler({ httpMethod: "POST", body: JSON.stringify({ client: c, visitor, text, turnstile: pass() }) }).then((r) => JSON.parse(r.body));
    for (const t of ["book", "facial", "next monday", "4 pm"]) await web("visitor-aaa", t);
    await web("visitor-aaa", "Meena");
    assert.strictEqual(store.bookings.filter((b) => b.client_id === c && b.source === "web").length, 1);
    for (const t of ["book", "facial", "next monday"]) var r = await web("visitor-bbb", t);
    assert.ok(!r.replies.at(-1).options.includes("4:00 PM"));
  });
  await ok("#9 a Meta lead form from a booked customer keeps their booking", async () => {
    graph.responses["900800700"] = { field_data: [{ name: "full_name", values: ["Asha"] }, { name: "phone_number", values: ["+91 98111 00001"] }, { name: "service", values: ["Bridal"] }] };
    const res = await post(metaleads.handler, { object: "page", entry: [{ changes: [{ field: "leadgen", value: { leadgen_id: "900800700", page_id: "100200300" } }] }] });
    if (process.env.DEBUG) console.log("res", res, store.processed);
    if (process.env.DEBUG) console.log(store.leads.filter((l) => l.contact === "919811100001"), graph.calls.filter((c) => c.path.startsWith("900800700")));
    const lead = store.leads.find((l) => l.contact === "919811100001");
    assert.strictEqual(lead.status, "booked"); assert.ok(lead.details.slot); assert.strictEqual(lead.details.meta_form.service, "Bridal");
  });
  await ok("#13 review links are never cut; template params lose newlines", async () => {
    const link = store.clients[0].config.review_link;
    assert.strictEqual(L.tplParam(link), link); assert.strictEqual(L.tplParam("a\nb\tc     d"), "a b c   d");
  });
  await ok("a long alert that ends in a link keeps the whole link in a template (inbox hand-off)", async () => {
    const url = "https://botbhai-glow-studio-ameerpet-hyderabad.netlify.app/inbox.html";
    const text = "🙋 Ravi Teja (919812345678) asked for bridal makeup on Sat, 14 Dec, a date you marked full. The bot is paused for 2 h for this chat; open the inbox to reply: " + url;
    const p = L.tplParam(text);
    assert.ok(p.length <= 200, String(p.length)); assert.ok(p.endsWith(url), p); assert.match(p, /^🙋 Ravi Teja/); assert.match(p, /… https/);
    assert.strictEqual(L.tplParam("short note https://x.y/z"), "short note https://x.y/z");
  });
  await ok("consent: promotional reminders (referral) skip customers without OFFERS opt-in", async () => {
    const appt = Date.now() - 75 * 3.6e6; const d = new Date(appt + 330 * 60000); const iso = d.toISOString().slice(0, 10);
    const h = d.getUTCHours(), mm = d.getUTCMinutes(); const slot = `${((h + 11) % 12) + 1}:${String(mm).padStart(2, "0")} ${h >= 12 ? "PM" : "AM"}`;
    store.leads.push({ id: "R1", client_id: "s1", contact: "915555555555", name: "No Consent", status: "booked", marketing_opt_in: false, details: { date_iso: iso, slot, reminders: { after_visit: "x" } } });
    store.leads.push({ id: "R2", client_id: "s1", contact: "916666666666", name: "Said Yes", status: "booked", marketing_opt_in: true, details: { date_iso: iso, slot, reminders: { after_visit: "x" } } });
    for (const c of ["915555555555", "916666666666"]) store.bookings.push({ id: "RB" + c, client_id: "s1", contact: c, date_iso: iso, slot, status: "completed" }); // both came (M10)
    await reminders.handler();
    assert.ok(!graph.sent.some((m) => m.to === "915555555555" && m.template && /refer/.test(m.template.name)));
    assert.ok(graph.sent.some((m) => m.to === "916666666666" && m.template && /refer/.test(m.template.name)));
  });
  await ok("owner alert falls back to the approved template when plain text is refused (owner silent for 24 h)", async () => {
    graph.failNextTextTo = "919000000001";
    await L.alertOwner(store.clients[0], "🔔 test alert");
    assert.ok(graph.sent.some((m) => m.to === "919000000001" && m.template && m.template.name === "bb_owner_alert"));
  });
  // ---- REA audit fixes (16 Oct 2026)
  await ok("audit: Meta Lead Ads webhook refuses unsigned posts when the app secret is missing, and non-POST calls", async () => {
    const saved = process.env.WA_APP_SECRET; delete process.env.WA_APP_SECRET;
    const body = JSON.stringify({ object: "page", entry: [] });
    assert.strictEqual((await metaleads.handler({ httpMethod: "POST", headers: {}, body })).statusCode, 401);
    process.env.WA_APP_SECRET = saved;
    assert.strictEqual((await metaleads.handler({ httpMethod: "PUT", headers: {}, body })).statusCode, 405);
  });
  await ok("live check 14 Nov: Meta Lead Ads webhook refuses an oversize body (413) and signed broken JSON (400), before any database call", async () => {
    const big = JSON.stringify({ object: "page", entry: [], pad: "x".repeat(300_000) });
    assert.strictEqual((await metaleads.handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(big) }, body: big })).statusCode, 413);
    const broken = "{not json";
    assert.strictEqual((await metaleads.handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(broken) }, body: broken })).statusCode, 400);
  });
  await ok("audit: forged non-numeric page ids never reach the database query", async () => {
    const before = store.leads.length;
    await post(metaleads.handler, { object: "page", entry: [{ changes: [{ field: "leadgen", value: { leadgen_id: "1", page_id: "1&active=eq.false" } }] }] });
    assert.strictEqual(store.leads.length, before);
  });
  await ok("audit: website chat is rate limited per visitor (31st message in 10 min gets 429)", async () => {
    const c = "11111111-2222-3333-4444-555555555555";
    let last;
    for (let i = 0; i < 31; i++) last = await chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": "10.0.0." + i }, body: JSON.stringify({ client: c, visitor: "flooder-1", text: "hi" }) });
    assert.strictEqual(last.statusCode, 429);
  });
  await ok("audit: website chat is rate limited per IP across many visitor ids", async () => {
    const c = "11111111-2222-3333-4444-555555555555";
    let last;
    for (let i = 0; i < 121; i++) last = await chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": "203.0.113.9" }, body: JSON.stringify({ client: c, visitor: "rot-" + String(i).padStart(4, "0"), text: "hi" }) });
    assert.strictEqual(last.statusCode, 429);
  });
  await ok("audit 13 Dec: database down → website chat answers 503 with a polite reply in the visitor's language, never a raw crash", async () => {
    const c = "11111111-2222-3333-4444-555555555555"; const real = global.fetch;
    global.fetch = async (url, opts) => (String(url).includes("/rest/v1/") ? { ok: false, status: 503, text: async () => "{}" } : real(url, opts));
    let en, te;
    try {
      en = await chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": "198.51.100.7" }, body: JSON.stringify({ client: c, visitor: "down-001", text: "hi" }) });
      te = await chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": "198.51.100.7" }, body: JSON.stringify({ client: c, visitor: "down-002", text: "రేపు స్లాట్ ఉందా?" }) });
    } finally { global.fetch = real; }
    assert.strictEqual(en.statusCode, 503); assert.strictEqual(te.statusCode, 503);
    const enText = JSON.parse(en.body).replies[0].text, teText = JSON.parse(te.body).replies[0].text;
    assert.match(enText, /try again/i); assert.match(teText, /[ఀ-౿]/, "Telugu visitor gets Telugu");
    assert.doesNotMatch(en.body, /Supabase|rest\/v1|stack/i, "no internal detail in the reply");
  });
  await ok("audit: one open booking per website visitor (a second booking moves the first)", async () => {
    const c = "11111111-2222-3333-4444-555555555555";
    const web = (text) => chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": "198.51.100.7" }, body: JSON.stringify({ client: c, visitor: "two-bookings", text, turnstile: pass() }) }).then((r) => JSON.parse(r.body));
    const pick = async (service) => { // book the first free slot tomorrow, whatever earlier tests left
      await web("book"); await web(service); const r = await web("next monday");
      await web(r.replies.at(-1).options[0]); await web("Rani");
    };
    await pick("facial"); await pick("hair spa");
    const open = store.bookings.filter((b) => b.client_id === c && b.contact === "web:two-bookings" && b.status === "confirmed");
    const all = store.bookings.filter((b) => b.client_id === c && b.contact === "web:two-bookings");
    assert.strictEqual(open.length, 1, `open bookings: ${open.length}`); assert.ok(all.length >= 2 && all.some((b) => b.status === "rescheduled"), JSON.stringify(all));
  });
  await ok("A50: website booking without a Turnstile token is not saved and the page is asked to show the check", async () => {
    const c = "11111111-2222-3333-4444-555555555555";
    const call = (visitor, text, turnstile) => chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": "198.51.100.50" }, body: JSON.stringify({ client: c, visitor, text, turnstile }) });
    const web = (visitor, text, turnstile) => call(visitor, text, turnstile).then((r) => JSON.parse(r.body));
    const before = graph.turnstile.length;
    await web("ts-visitor", "book"); await web("ts-visitor", "facial"); const r = await web("ts-visitor", "next monday");
    assert.strictEqual(graph.turnstile.length, before, "chatting without booking never calls Cloudflare");
    const slot = r.replies.at(-1).options[0];
    await web("ts-visitor", slot);
    const sessBefore = JSON.stringify(store.sessions.find((x) => x.contact === "web:ts-visitor").state);
    const no = await web("ts-visitor", "Kavya"); // the message that saves the booking
    assert.ok(no.check && no.check.sitekey === "1x00000000000000000000AA", JSON.stringify(no));
    assert.match(no.replies[0].text, /not booked yet/i);
    assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-visitor").length, 0);
    assert.strictEqual(JSON.stringify(store.sessions.find((x) => x.contact === "web:ts-visitor").state), sessBefore, "state unchanged, so resending replays the booking");
    const bad = await web("ts-visitor", "Kavya", "forged-token");
    assert.ok(bad.check); assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-visitor").length, 0);
    const t = pass(); const yes = await web("ts-visitor", "Kavya", t);
    assert.ok(!yes.check, JSON.stringify(yes));
    assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-visitor" && b.status === "confirmed").length, 1);
    const v = graph.turnstile.at(-1);
    assert.deepStrictEqual([v.secret, v.response, v.remoteip], ["ts-secret", t, "198.51.100.50"]);
  });
  await ok("A50: a used Turnstile token cannot book again, and a missing secret fails closed", async () => {
    const c = "11111111-2222-3333-4444-555555555555";
    const web = (visitor, text, turnstile) => chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": "198.51.100.51" }, body: JSON.stringify({ client: c, visitor, text, turnstile }) }).then((r) => JSON.parse(r.body));
    const d = new Date(Date.now() + 330 * 60000 + 4 * 864e5), day4 = `${d.getUTCDate()}/${d.getUTCMonth() + 1}`; // a day earlier tests left free
    const flow = async (visitor, token) => { await web(visitor, "book"); await web(visitor, "hair spa"); const r = await web(visitor, day4); await web(visitor, r.replies.at(-1).options[0]); return web(visitor, "Latha", token); };
    const t = pass(); await flow("ts-reuse-1", t);
    const again = await flow("ts-reuse-2", t);
    assert.ok(again.check); assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-reuse-2").length, 0);
    const secret = process.env.TURNSTILE_SECRET_KEY; delete process.env.TURNSTILE_SECRET_KEY;
    const errs = []; const log = console.error; console.error = (...a) => errs.push(a.join(" "));
    try {
      const off = await flow("ts-nosecret", pass());
      assert.match(off.replies[0].text, /WhatsApp/); assert.ok(!off.check);
      assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-nosecret").length, 0);
      assert.ok(errs.some((e) => /turnstile: off \(no secret\)/.test(e) && /TURNSTILE_SECRET_KEY/.test(e)), errs.join("\n"));
      // Demo/preview deploy only: BOTBHAI_DEMO=1 with no secret lets the test booking through, still logged loudly.
      process.env.BOTBHAI_DEMO = "1"; errs.length = 0;
      const demo = await flow("ts-demo", undefined);
      assert.ok(!demo.check, JSON.stringify(demo));
      assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-demo" && b.status === "confirmed").length, 1);
      assert.ok(errs.some((e) => /turnstile: off \(no secret\)/.test(e)), errs.join("\n"));
      // The demo switch never weakens a real setup: with the secret set, a missing token is still refused.
      process.env.TURNSTILE_SECRET_KEY = secret;
      const real = await flow("ts-demo-real", undefined);
      assert.ok(real.check); assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-demo-real").length, 0);
    } finally { console.error = log; process.env.TURNSTILE_SECRET_KEY = secret; delete process.env.BOTBHAI_DEMO; }
  });
  await ok("A50: the verifier is injectable; a fake verifier that says no blocks the booking, one that says yes saves it", async () => {
    const c = "11111111-2222-3333-4444-555555555555";
    const web = (visitor, text, turnstile) => chat.handler({ httpMethod: "POST", headers: { "x-nf-client-connection-ip": "198.51.100.52" }, body: JSON.stringify({ client: c, visitor, text, turnstile }) }).then((r) => JSON.parse(r.body));
    const d = new Date(Date.now() + 330 * 60000 + 5 * 864e5), day5 = `${d.getUTCDate()}/${d.getUTCMonth() + 1}`;
    const flow = async (visitor, token) => { await web(visitor, "book"); await web(visitor, "facial"); const r = await web(visitor, day5); await web(visitor, r.replies.at(-1).options[0]); return web(visitor, "Ravi", token); };
    const seen = []; const cloud = graph.turnstile.length;
    chat.siteverify = async (f) => { seen.push(f); return { success: f.response === "fake-good", action: "booking" }; };
    try {
      const no = await flow("ts-inject-no", "fake-bad");
      assert.ok(no.check); assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-inject-no").length, 0);
      const yes = await flow("ts-inject-yes", "fake-good");
      assert.ok(!yes.check, JSON.stringify(yes)); assert.strictEqual(store.bookings.filter((b) => b.contact === "web:ts-inject-yes").length, 1);
      assert.deepStrictEqual(seen.map((f) => [f.secret, f.response, f.remoteip]), [["ts-secret", "fake-bad", "198.51.100.52"], ["ts-secret", "fake-good", "198.51.100.52"]]);
      assert.strictEqual(graph.turnstile.length, cloud, "the injected verifier replaces the Cloudflare call");
    } finally { delete chat.siteverify; }
  });
  await ok("A50: secret set but no site key → the page is never sent an empty widget; bookings go to WhatsApp", async () => {
    const key = process.env.TURNSTILE_SITE_KEY; delete process.env.TURNSTILE_SITE_KEY;
    const errs = []; const log = console.error; console.error = (...a) => errs.push(a.join(" "));
    try {
      const t = await L.turnstileOk(pass(), "1.2.3.4");
      assert.deepStrictEqual([t.ok, t.setup], [false, false]); assert.ok(errs.some((e) => /TURNSTILE_SITE_KEY/.test(e)));
    } finally { console.error = log; process.env.TURNSTILE_SITE_KEY = key; }
  });
  await ok("A50: Cloudflare down or a token for another action also fails closed", async () => {
    assert.strictEqual((await L.turnstileOk("pass-action-login", "1.2.3.4")).ok, false);
    assert.strictEqual((await L.turnstileOk("x".repeat(2049), "1.2.3.4")).ok, false);
    const real = global.fetch; global.fetch = async () => { throw new Error("network down"); };
    try { assert.strictEqual((await L.turnstileOk(pass(), "1.2.3.4")).ok, false); } finally { global.fetch = real; }
  });
  await ok("A51: Meta tokens come from the Vault function only, and a client without a page token never gets the WhatsApp token", async () => {
    const reads = []; const real = global.fetch;
    global.fetch = (url, opts) => { if (!String(url).startsWith("https://graph")) reads.push(new URL(url).pathname); return real(url, opts); };
    try {
      graph.responses["900800711"] = { field_data: [{ name: "full_name", values: ["Divya"] }, { name: "phone_number", values: ["+91 98111 00011"] }] };
      await post(metaleads.handler, { object: "page", entry: [{ changes: [{ field: "leadgen", value: { leadgen_id: "900800711", page_id: "100200300" } }] }] });
      assert.strictEqual(graph.calls.filter((c) => c.path.startsWith("900800711")).at(-1).auth, "Bearer pt");
      assert.ok(reads.includes("/rest/v1/rpc/client_token") && !reads.some((r) => /client_secrets/.test(r)), reads.join(" "));
      store.clients.push({ id: "s9", name: "No Token", niche: "salon", meta_page_id: "100200399", active: true, config: {} });
      const before = graph.calls.length;
      await post(metaleads.handler, { object: "page", entry: [{ changes: [{ field: "leadgen", value: { leadgen_id: "900800712", page_id: "100200399" } }] }] });
      assert.ok(!graph.calls.slice(before).some((c) => c.path.startsWith("900800712")), "no Graph call without the client's own token");
    } finally { global.fetch = real; }
  });
  await ok("A51: schema.sql keeps Meta tokens only in the Vault, read by a service_role-only function (static, no Postgres needed)", async () => {
    const fs = require("fs"), path = require("path");
    const sql = fs.readFileSync(path.join(__dirname, "../../supabase/schema.sql"), "utf8").replace(/--.*$/gm, "");
    assert.ok(!/create\s+table[^;]*client_secrets/i.test(sql), "schema creates a plain client_secrets table");
    assert.ok(!/^\s*(meta_page_token|meta_ads_token|page_token|ads_token)\s+text/im.test(sql), "plain-text token column");
    const fn = sql.match(/create or replace function client_token\(p_client uuid, p_kind text\)[\s\S]*?\$\$([\s\S]*?)\$\$/i);
    assert.ok(fn && /security definer/i.test(fn[0]) && /from vault\.decrypted_secrets/i.test(fn[1]), "client_token must read vault.decrypted_secrets as SECURITY DEFINER");
    assert.match(sql, /revoke execute on function client_token\(uuid, text\) from public, anon, authenticated;/);
    assert.match(sql, /grant execute on function client_token\(uuid, text\) to service_role;/);
    assert.ok(!/grant[^;]*(set_client_token|migrate_client_secrets)[^;]*to/i.test(sql), "token writer granted to an API role");
    assert.ok(!/grant[^;]*on[^;]*vault/i.test(sql), "direct Vault access granted");
    for (const f of fs.readdirSync(__dirname).filter((f) => f.endsWith(".js") && !f.includes(".test.") && f !== "_fake.js")) {
      const src = fs.readFileSync(path.join(__dirname, f), "utf8");
      assert.ok(!/client_secrets|decrypted_secrets|meta_(page|ads)_token/.test(src), f + " reads tokens outside rpc/client_token");
    }
  });
  await ok("audit: dashboard token only works in the Authorization header, and the reply has no wildcard CORS", async () => {
    const leads = require("./leads.js");
    store.clients[0].dashboard_token = "c".repeat(36);
    assert.strictEqual((await leads.handler({ queryStringParameters: { token: "c".repeat(36) }, headers: {} })).statusCode, 401);
    const r = await leads.handler({ headers: { authorization: "Bearer " + "c".repeat(36) } });
    assert.strictEqual(r.statusCode, 200); assert.ok(!("Access-Control-Allow-Origin" in r.headers));
  });
  await ok("audit 17 Dec: ALLOW_UNSIGNED never opens a deployed webhook (production context or any cloud run)", async () => {
    assert.strictEqual(L.unsignedAllowed({ ALLOW_UNSIGNED: "1" }), true, "local first test still works");
    assert.strictEqual(L.unsignedAllowed({ ALLOW_UNSIGNED: "1", CONTEXT: "production" }), false);
    assert.strictEqual(L.unsignedAllowed({ ALLOW_UNSIGNED: "1", CONTEXT: "deploy-preview", AWS_LAMBDA_FUNCTION_NAME: "whatsapp" }), false);
    assert.strictEqual(L.unsignedAllowed({}), false);
    const saved = process.env.WA_APP_SECRET; delete process.env.WA_APP_SECRET;
    Object.assign(process.env, { ALLOW_UNSIGNED: "1", CONTEXT: "production" });
    try {
      const r = await wa.handler({ httpMethod: "POST", headers: {}, body: JSON.stringify(msgFrom("919811177777", { type: "text", text: { body: "hi" } })) });
      assert.strictEqual(r.statusCode, 401, "unsigned webhook refused in production");
    } finally { process.env.WA_APP_SECRET = saved; delete process.env.ALLOW_UNSIGNED; delete process.env.CONTEXT; }
  });
  await ok("audit 17 Dec: dashboard API rate limit lives in the database (30 a minute per IP) and the reply is never cached", async () => {
    const leads = require("./leads.js"); const ip = { "x-nf-client-connection-ip": "203.0.113.77" };
    const r = await leads.handler({ headers: Object.assign({ authorization: "Bearer " + "c".repeat(36) }, ip) });
    assert.strictEqual(r.headers["Cache-Control"], "no-store", "names and numbers must not sit in a cache");
    for (let i = 0; i < 29; i++) await leads.handler({ headers: Object.assign({ authorization: "Bearer " + "d".repeat(36) }, ip) });
    const last = await leads.handler({ headers: Object.assign({ authorization: "Bearer " + "c".repeat(36) }, ip) });
    assert.strictEqual(last.statusCode, 429, "31st try in a minute is refused");
    assert.ok(store.rate_hits.some((h) => h.key === "leads:ip:203.0.113.77"), "counted through rpc/rate_hit, not in memory");
    assert.ok(!/new Map\(/.test(require("fs").readFileSync(require("path").join(__dirname, "leads.js"), "utf8")), "no in-memory limiter");
  });
  await ok("audit: database errors never carry the response body (customer text) into logs", async () => {
    const real = global.fetch;
    global.fetch = async () => ({ ok: false, status: 400, text: async () => JSON.stringify({ code: "22P02", message: "invalid input: Asha's phone 9811100001" }) });
    try { await L.db("leads?x=1"); assert.fail("should throw"); } catch (e) { assert.match(e.message, /Supabase 400 22P02 on leads/); assert.doesNotMatch(e.message, /9811100001/); }
    global.fetch = real;
  });
  // ---------- review findings, 11 Dec 2026
  const { dueReminders, appointmentUtc } = require("../automations.js");
  store.clients.push({ id: "s9", name: "Nine", niche: "salon", phone_number_id: "PN9", owner_whatsapp: "919000000009", active: true, config: { business: "Nine Salon" } });
  const OWNER9 = "919000000009";
  const sayTo = (pnid, from, text, id) => post(wa.handler, { entry: [{ changes: [{ value: { metadata: { phone_number_id: pnid }, contacts: [{ profile: { name: "C" } }], messages: [{ from, id: id || "wamid." + (++mid), type: "text", text: { body: text } }] } }] }] });
  const errs9 = () => store.bot_errors.filter((e) => e.client_id === "s9").length;
  await ok("9 PM list to an owner with no chat yet: their next 'hi' gets a reply, no bot error", async () => {
    store.bookings.push({ id: "N1", client_id: "s9", contact: "919877700101", name: "Lata", service: "Facial", date_iso: "2026-11-20", slot: "11:00 AM", status: "confirmed" });
    await require("./dayclose.js").handler({ queryStringParameters: { date: "2026-11-20" } });
    assert.ok(store.sessions.find((x) => x.contact === OWNER9).state.dayclose, "list saved for the owner");
    const before = toCustomer(OWNER9).length;
    const r = await sayTo("PN9", OWNER9, "hi");
    assert.strictEqual(r.statusCode, 200); assert.ok(toCustomer(OWNER9).length > before, "owner got a reply"); assert.strictEqual(errs9(), 0);
  });
  await ok("9 PM list sent as a template (24 h closed): the owner's next message gets the numbered list, then 'all done' closes it", async () => {
    store.bookings.push({ id: "N2", client_id: "s9", contact: "919877700102", name: "Mona", service: "Facial", date_iso: "2026-11-21", slot: "11:00 AM", status: "confirmed" });
    graph.failNextTextTo = OWNER9;
    await require("./dayclose.js").handler({ queryStringParameters: { date: "2026-11-21" } });
    assert.ok(graph.sent.some((m) => m.to === OWNER9 && m.template && m.template.name === "bb_owner_report"), "template went out");
    await sayTo("PN9", OWNER9, "hello");
    const list = graph.sent.filter((m) => m.to === OWNER9 && m.text).pop();
    assert.ok(list && /Close the day/.test(list.text.body) && /1\. .*Mona/.test(list.text.body), JSON.stringify(list));
    await sayTo("PN9", OWNER9, "all done");
    assert.strictEqual(store.bookings.find((b) => b.id === "N2").status, "completed"); assert.strictEqual(errs9(), 0);
  });
  await ok("a rebooked customer gets the new booking's 24 h reminder (old 'sent' flags dropped)", async () => {
    const prev = { details: { service: "Facial", date_iso: "2026-11-14", slot: "4:00 PM", reminders: { day_before: "x", two_hours: "x" } } };
    await L.saveLead(store.clients[0], "919877700002", { status: "booked", service: "Facial", date_iso: "2026-11-20", slot: "11:00 AM", name: "Asha" }, prev);
    const d = store.leads.find((l) => l.contact === "919877700002").details;
    assert.deepStrictEqual(dueReminders({ status: "booked", details: d }, appointmentUtc("2026-11-20", "11:00 AM") - 24 * 3.6e6, "unmarked"), ["day_before"]);
    await L.saveLead(store.clients[0], "919877700002", { status: "booked", service: "Facial", date_iso: "2026-11-20", slot: "11:00 AM", name: "Asha" }, { details: Object.assign({}, d, { reminders: { day_before: "y" } }) });
    assert.strictEqual(store.leads.find((l) => l.contact === "919877700002").details.reminders.day_before, "y", "same booking keeps its flags");
  });
  await ok("the same last answer sent twice at once: one booking, no 'someone grabbed'", async () => {
    const c = "919877700003";
    for (const t of ["book", "facial", "next monday", "11 am"]) await say(c, t);
    await Promise.all([say(c, "Meena"), say(c, "Meena")]);
    assert.strictEqual(store.bookings.filter((b) => b.contact === c && b.status === "confirmed").length, 1);
    const texts = toCustomer(c).map((m) => (m.text && m.text.body) || (m.interactive && m.interactive.body.text)).join(" | ");
    assert.doesNotMatch(texts, /grabbed/); assert.match(texts, /Booking confirmed/);
  });
  await ok("a reminder whose 'sent' save fails is not sent again next hour (claim first, then send)", async () => {
    const appt = Date.now() + 24 * 3.6e6, dd = new Date(appt + 330 * 60000), hh = dd.getUTCHours(), mm = dd.getUTCMinutes();
    const slot = `${((hh + 11) % 12) + 1}:${String(mm).padStart(2, "0")} ${hh >= 12 ? "PM" : "AM"}`;
    store.leads.push({ id: "LR5", client_id: "s1", contact: "919877700005", name: "Rita", status: "booked", marketing_opt_in: true, details: { service: "Facial", date_iso: dd.toISOString().slice(0, 10), slot } });
    const real = global.fetch; let failed = 0;
    global.fetch = async (url, opts = {}) => {
      if (!failed && opts.method === "PATCH" && /\/rest\/v1\/leads\?id=eq\.LR5/.test(url)) { failed++; return { ok: false, status: 503, text: async () => "{}" }; }
      return real(url, opts);
    };
    try { await reminders.handler(); await reminders.handler(); } finally { global.fetch = real; }
    assert.strictEqual(failed, 1);
    assert.strictEqual(graph.sent.filter((m) => m.to === "919877700005" && m.template).length, 1);
    assert.ok(store.leads.find((l) => l.id === "LR5").details.reminders.day_before);
  });
  await ok("database down before any reply: 500 and the message is not marked handled, so Meta's retry gets an answer", async () => {
    const c = "919877700006", id = "wamid.RETRY1"; const real = global.fetch; let failed = 0;
    global.fetch = async (url, opts = {}) => {
      if (!failed && (opts.method || "GET") === "GET" && url.includes("/rest/v1/sessions?") && url.includes(c)) { failed++; return { ok: false, status: 503, text: async () => "{}" }; }
      return real(url, opts);
    };
    let r; try { r = await say(c, "hi", id); } finally { global.fetch = real; }
    assert.strictEqual(r.statusCode, 500); assert.ok(!store.processed.some((p) => p.wamid === id), "processed row removed");
    assert.strictEqual(toCustomer(c).length, 0);
    r = await say(c, "hi", id);
    assert.strictEqual(r.statusCode, 200); assert.ok(toCustomer(c).length > 0, "the retry is answered");
  });
  await ok("database down after the reply went out: 200 and the message stays handled (no double reply)", async () => {
    const c = "919877700007", id = "wamid.RETRY2"; const real = global.fetch; let failed = 0;
    global.fetch = async (url, opts = {}) => {
      if (!failed && opts.method === "POST" && /\/rest\/v1\/messages$/.test(url) && String(opts.body).includes(c)) { failed++; return { ok: false, status: 503, text: async () => "{}" }; }
      return real(url, opts);
    };
    let r; try { r = await say(c, "hi", id); } finally { global.fetch = real; }
    assert.strictEqual(failed, 1); assert.strictEqual(r.statusCode, 200); assert.ok(store.processed.some((p) => p.wamid === id));
  });
  await ok("Meta lead: database down before the welcome → 500 and the lead id is not marked, so Meta's retry saves it", async () => {
    graph.responses["420099"] = { ad_id: "AD1", form_id: "F1", created_time: "2026-11-13T04:00:00+0000", field_data: [{ name: "full_name", values: ["Sunil"] }, { name: "phone_number", values: ["+91 98777 00008"] }] };
    const lead = { object: "page", entry: [{ changes: [{ field: "leadgen", value: { leadgen_id: "420099", page_id: "100200300", form_id: "F1", ad_id: "AD1" } }] }] };
    const real = global.fetch; let failed = 0;
    global.fetch = async (url, opts = {}) => {
      if (!failed && opts.method === "POST" && /\/rest\/v1\/leads$/.test(url)) { failed++; return { ok: false, status: 503, text: async () => "{}" }; }
      return real(url, opts);
    };
    let r; try { r = await post(metaleads.handler, lead); } finally { global.fetch = real; }
    assert.strictEqual(r.statusCode, 500); assert.ok(!store.processed.some((p) => p.wamid === "lead:420099"));
    r = await post(metaleads.handler, lead);
    assert.strictEqual(r.statusCode, 200); assert.ok(store.leads.some((l) => l.contact === "919877700008"));
  });
  console.log(`\n${n} tests passed`);
})().catch((e) => { console.error(e); process.exit(1); });
