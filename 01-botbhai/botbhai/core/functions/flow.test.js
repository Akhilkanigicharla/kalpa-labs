// A285: WhatsApp Flows booking form. Plays Meta's side (RSA-OAEP + AES-128-GCM, signed requests) against the real
// endpoint, validates flow.json, then books through the form via the real webhook on the in-memory fake.
// Run: NO_DELAY=1 node core/functions/flow.test.js
const assert = require("assert");
const crypto = require("crypto");
process.env.NO_DELAY = "1";
process.env.SITE_URL = "https://botbhai.example";
const { store, graph } = require("./_fake.js")({ clients: [
  { id: "c1", name: "Glow Studio", niche: "salon", phone_number_id: "PNID", owner_whatsapp: "919000000000", active: true, config: { capacity: 1, flow_id: "123456", closed_weekdays: [0] }, dashboard_token: "a".repeat(36) },
  { id: "c2", name: "Homes", niche: "realestate", phone_number_id: "PNID2", owner_whatsapp: "919000000001", active: true, config: {}, dashboard_token: "b".repeat(36) }] });
const { privateKey, publicKey } = crypto.generateKeyPairSync("rsa", { modulusLength: 2048, privateKeyEncoding: { type: "pkcs8", format: "pem" }, publicKeyEncoding: { type: "spki", format: "pem" } });
process.env.FLOW_PRIVATE_KEY = privateKey.replace(/\n/g, "\\n"); // Netlify stores it on one line
const F = require("../flowform.js");
const flow = require("./flow.js");
const wa = require("./whatsapp.js");
const sign = (b) => "sha256=" + crypto.createHmac("sha256", "appsecret").update(b).digest("hex");
const CUST = "919812345678";
let n = 0; const ok = (m) => { n++; console.log("  ✓ " + m); };

// What WhatsApp does: fresh AES key + IV per request, key wrapped with our public key, reply decrypted with flipped IV.
async function call(payload, { badSig = false, tamper = false } = {}) {
  const key = crypto.randomBytes(16), iv = crypto.randomBytes(16);
  const c = crypto.createCipheriv("aes-128-gcm", key, iv);
  let data = Buffer.concat([c.update(JSON.stringify(payload)), c.final(), c.getAuthTag()]);
  if (tamper) data[0] ^= 1;
  const body = JSON.stringify({ encrypted_flow_data: data.toString("base64"), initial_vector: iv.toString("base64"),
    encrypted_aes_key: crypto.publicEncrypt({ key: publicKey, padding: crypto.constants.RSA_PKCS1_OAEP_PADDING, oaepHash: "sha256" }, key).toString("base64") });
  const res = await flow.handler({ httpMethod: "POST", headers: { "x-hub-signature-256": badSig ? "sha256=00" : sign(body) }, body });
  if (res.statusCode !== 200) return res;
  const buf = Buffer.from(res.body, "base64");
  const d = crypto.createDecipheriv("aes-128-gcm", key, Buffer.from(iv.map((b) => ~b & 0xff))); d.setAuthTag(buf.subarray(-16));
  return Object.assign(res, { json: JSON.parse(Buffer.concat([d.update(buf.subarray(0, -16)), d.final()]).toString()) });
}
let mid = 0;
const inbound = (msg, from = CUST, pnid = "PNID") => {
  const body = JSON.stringify({ entry: [{ changes: [{ value: { metadata: { phone_number_id: pnid }, contacts: [{ profile: { name: "Ravi" } }], messages: [Object.assign({ from, id: "wamid.f" + (++mid) }, msg)] } }] }] });
  return wa.handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign(body) }, body });
};
const nfm = (resp) => ({ type: "interactive", interactive: { type: "nfm_reply", nfm_reply: { name: "flow", body: "Sent", response_json: JSON.stringify(resp) } } });

(async () => {
  // 1. flow.json: every screen reachable, routes valid, every ${data.x} declared, ${form.x} names exist on that screen
  const fj = F.flowJson();
  const ids = fj.screens.map((s) => s.id);
  assert.deepStrictEqual(ids, F.SCREENS); assert.strictEqual(fj.version, "7.3"); assert.strictEqual(fj.data_api_version, "3.0");
  for (const [from, tos] of Object.entries(fj.routing_model)) { assert.ok(ids.includes(from)); for (const t of tos) assert.ok(ids.includes(t)); }
  assert.ok(fj.screens.some((s) => s.terminal && s.success));
  for (const s of fj.screens) {
    const txt = JSON.stringify(s.layout); const names = s.layout.children.map((c) => c.name).filter(Boolean);
    for (const [, v] of txt.matchAll(/\$\{data\.(\w+)\}/g)) assert.ok(s.data[v], `${s.id} uses undeclared data.${v}`);
    for (const [, v] of txt.matchAll(/\$\{form\.(\w+)\}/g)) assert.ok(names.includes(v), `${s.id} uses missing form.${v}`);
    for (const k of Object.keys(s.data)) assert.ok("__example__" in s.data[k], `${s.id}.${k} needs __example__`);
    const foot = s.layout.children.filter((c) => c.type === "Footer"); assert.strictEqual(foot.length, 1, `${s.id} needs one Footer`);
    const a = foot[0]["on-click-action"];
    if (a.name === "navigate") { assert.ok(fj.routing_model[s.id].includes(a.next.name)); for (const k of Object.keys(a.payload)) assert.ok(fj.screens.find((x) => x.id === a.next.name).data[k]); }
    if (a.name === "complete") assert.ok(s.terminal);
  }
  ok("flow.json: v7.3, routes, data fields, form names, one footer per screen, terminal success screen");

  // 2. which setups get the form
  const { SETUPS } = require("../../setups/index.js");
  assert.ok(F.supports(SETUPS.salon) && F.supports(SETUPS.gym)); assert.ok(!F.supports(SETUPS.realestate) && !F.supports(SETUPS.examkits));
  ok("form for salon + gym; real estate + exam kits stay in chat");

  // 3. endpoint security
  assert.strictEqual((await call({ version: "3.0", action: "ping" }, { badSig: true })).statusCode, 432); ok("bad signature → 432");
  assert.strictEqual((await call({ version: "3.0", action: "ping" }, { tamper: true })).statusCode, 421); ok("tampered body → 421 (WhatsApp refetches the key)");
  const junk = await flow.handler({ httpMethod: "POST", headers: { "x-hub-signature-256": sign("{\"a\":1}") }, body: "{\"a\":1}" });
  assert.strictEqual(junk.statusCode, 421); assert.strictEqual((await flow.handler({ httpMethod: "GET", headers: {} })).statusCode, 405); ok("junk body → 421, GET → 405");
  const ping = await call({ version: "3.0", action: "ping" }); assert.deepStrictEqual(ping.json, { data: { status: "active" } });
  assert.strictEqual(ping.headers["Content-Type"], "text/plain"); ok("health-check ping → encrypted {status: active}");
  const now = Date.now();
  const token = F.makeToken("c1", CUST, "appsecret", now);
  assert.deepStrictEqual((await call({ version: "3.0", action: "data_exchange", screen: "CHOOSE", flow_token: token, data: { error: "x" } })).json, { data: { acknowledged: true } });
  ok("client error notification → acknowledged");
  assert.strictEqual((await call({ version: "3.0", action: "INIT", flow_token: token.slice(0, -2) + "zz" })).statusCode, 427);
  assert.strictEqual((await call({ version: "3.0", action: "INIT", flow_token: F.makeToken("c1", CUST, "appsecret", now - 8 * 864e5) })).statusCode, 427);
  assert.strictEqual((await call({ version: "3.0", action: "INIT", flow_token: F.makeToken("c1", CUST, "other", now) })).statusCode, 427);
  assert.strictEqual((await call({ version: "3.0", action: "INIT", flow_token: F.makeToken("c2", CUST, "appsecret", now) })).statusCode, 427);
  ok("forged / expired / other-secret tokens → 427; real-estate client → 427 (chat only)");
  assert.ok(!token.includes(CUST)); ok("token carries a hash, never the phone number");

  // 4. the screens come from the real engine
  const init = await call({ version: "3.0", action: "INIT", flow_token: token });
  assert.strictEqual(init.json.screen, "CHOOSE"); const opts = init.json.data.options.map((o) => o.id);
  assert.deepStrictEqual(opts, ["Haircut (men)", "Haircut & styling (women)", "Beard trim", "Hair spa", "Facial (fruit / gold)", "Bridal makeup"]);
  assert.ok(init.json.data.options.every((o) => o.title.length <= 30)); ok("INIT → CHOOSE with the salon's 6 services");
  const bad = await call({ version: "3.0", action: "data_exchange", screen: "CHOOSE", flow_token: token, data: { choice: "<script>x</script>" } });
  assert.strictEqual(bad.json.screen, "CHOOSE"); assert.ok(bad.json.data.error_message); ok("unknown choice → back to CHOOSE with an error");
  const day = await call({ version: "3.0", action: "data_exchange", screen: "CHOOSE", flow_token: token, data: { choice: "Hair spa" } });
  assert.strictEqual(day.json.screen, "DAY"); const days = day.json.data.days;
  assert.ok(days.length >= 8 && days.length <= 14, String(days.length));
  for (const d of days) { assert.match(d.id, /^\d{4}-\d{2}-\d{2}$/); assert.ok(new Date(d.id + "T12:00:00+05:30").getUTCDay() !== 0, "this test salon is closed on Sunday"); }
  ok(`DAY lists ${days.length} open days in the next 2 weeks, never the closed Sunday`);
  const pick = days[1].id;
  const tm = await call({ version: "3.0", action: "data_exchange", screen: "DAY", flow_token: token, data: { choice: "Hair spa", day: pick } });
  assert.strictEqual(tm.json.screen, "TIME"); const slots = tm.json.data.times.map((t) => t.id); assert.ok(slots.includes("7:00 PM"), slots.join());
  ok(`TIME lists free times for ${pick}: ${slots.join(", ")}`);
  const odd = await call({ version: "3.0", action: "data_exchange", screen: "DAY", flow_token: token, data: { choice: "Hair spa", day: "2099-99-99" } });
  assert.strictEqual(odd.json.screen, "DAY"); assert.ok(odd.json.data.error_message); ok("bad day → DAY again with an error");

  // 5. the chat offers the form when a booking starts (question stays as fallback)
  await inbound({ type: "text", text: { body: "I want to book" } });
  const fm = graph.sent.find((m) => m.interactive && m.interactive.type === "flow");
  assert.ok(fm, "flow message sent"); const p = fm.interactive.action.parameters;
  assert.strictEqual(p.flow_message_version, "3"); assert.strictEqual(p.flow_id, "123456"); assert.strictEqual(p.flow_action, "data_exchange");
  assert.ok(p.flow_cta.length <= 20 && !/\p{Extended_Pictographic}/u.test(p.flow_cta)); assert.ok(F.readToken(p.flow_token, "appsecret", Date.now(), CUST));
  assert.ok(graph.sent.some((m) => m.interactive && m.interactive.type === "list" && /service/i.test(m.interactive.body.text))); ok("booking start → chat question + one Flow button (token bound to this customer)");

  // 6. the finished form books through the webhook (atomic book_slot, owner alert, confirmation)
  const before = graph.sent.length;
  await inbound(nfm({ flow_token: p.flow_token, choice: "Hair spa", day: pick, slot: "7:00 PM", name: "Ravi Teja" }));
  assert.strictEqual(store.bookings.length, 1); assert.deepStrictEqual([store.bookings[0].date_iso, store.bookings[0].slot, store.bookings[0].service], [pick, "7:00 PM", "Hair spa"]);
  const after = graph.sent.slice(before);
  assert.ok(after.some((m) => m.text && /Booking confirmed/.test(m.text.body) && /7:00 PM/.test(m.text.body)));
  assert.ok(after.some((m) => m.to === "919000000000" && m.text && /New appointment: Ravi Teja/.test(m.text.body)));
  assert.ok(!after.some((m) => m.interactive && m.interactive.type === "flow"));
  const svc = after.filter((m) => m.to === CUST && m.type !== "image" && !m.status).length; assert.ok(svc <= 3, `service messages ${svc}`);
  ok(`form → booking written, confirmation + owner alert, ${svc} service message(s) (≤ 3, PLAN P1-M2-01)`);
  assert.strictEqual(store.leads[0].details.customer_name || store.leads[0].name, "Ravi Teja"); ok("lead saved with the form name");

  // 7. the slot is now full: the endpoint hides it, and a second form for it falls back to the chat question
  const tm2 = await call({ version: "3.0", action: "data_exchange", screen: "DAY", flow_token: token, data: { choice: "Hair spa", day: pick } });
  assert.ok(!(tm2.json.data.times || []).some((t) => t.id === "7:00 PM")); ok("booked time disappears from TIME (capacity 1)");
  const B = "919811111111"; const tB = F.makeToken("c1", B, "appsecret", Date.now()); const s0 = graph.sent.length;
  await inbound(nfm({ flow_token: tB, choice: "Hair spa", day: pick, slot: "7:00 PM", name: "Sita" }), B);
  assert.strictEqual(store.bookings.length, 1); const back = graph.sent.slice(s0).filter((m) => m.to === B);
  assert.ok(back.some((m) => m.interactive && /time/i.test(m.interactive.body.text)), JSON.stringify(back).slice(0, 300)); ok("race lost → no double booking, chat asks for another time");

  // 8. forged or someone else's form is never booked
  const s1 = store.bookings.length;
  await inbound(nfm({ flow_token: p.flow_token, choice: "Beard trim", day: pick, slot: "1:00 PM", name: "Mallory" }), "919800000000");
  await inbound(nfm({ flow_token: "bb1.c1.x.9999999999999.forged", choice: "Beard trim", day: pick, slot: "1:00 PM", name: "Mallory" }), "919800000001");
  await inbound(nfm({ flow_token: p.flow_token, choice: "Beard trim", day: "tomorrow", slot: "1:00 PM", name: "Ravi" }));
  assert.strictEqual(store.bookings.length, s1); ok("another number's token, forged token and malformed answers → never booked");
  assert.strictEqual(F.answers("{not json"), null); assert.strictEqual(F.answers({ choice: "a", day: "2026-12-10", slot: "1", name: "   " }), null); ok("answers() rejects bad JSON and blank names");

  // 9. no form offer without a flow_id (feature is off by default)
  delete store.clients[0].config.flow_id; const s2 = graph.sent.length;
  await inbound({ type: "text", text: { body: "book" } }, "919822222222");
  assert.ok(!graph.sent.slice(s2).some((m) => m.interactive && m.interactive.type === "flow")); ok("no flow_id → chat only (off switch)");
  console.log(`flow.test.js: ${n} passed`);
})().catch((e) => { console.error(e); process.exit(1); });
