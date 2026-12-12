// A122 "Paid" button against the in-memory Supabase + Meta fake. Run: NO_DELAY=1 node core/functions/paid.test.js
const assert = require("assert");
const KEY = "11111111-2222-3333-4444-555555555555", KEY2 = "66666666-7777-8888-9999-000000000000";
const now = Date.now(), hAgo = (h) => new Date(now - h * 3.6e6).toISOString();
const catalog = [{ name: "Haircut (men)", price: "₹250" }, { name: "Bridal makeup", price: "from ₹15,000" }];
const { store, graph } = require("./_fake.js")({
  clients: [
    { id: "c1", name: "Glow Studio", phone_number_id: "PNID", dashboard_token: KEY, active: true, config: { business: "Glow Studio", catalog } },
    { id: "c2", name: "Shine", phone_number_id: "PNID2", dashboard_token: KEY2, active: true, config: {} },
  ],
  bookings: [
    { id: "b1", client_id: "c1", contact: "919800000001", name: "Ravi", service: "Haircut (men)", date_iso: "2026-12-08", slot: "10:00 AM", status: "confirmed" },
    { id: "b2", client_id: "c1", contact: "919800000002", name: "Sita", service: "Bridal makeup", date_iso: "2026-12-08", slot: "11:00 AM", status: "confirmed" },
    { id: "b3", client_id: "c1", contact: "web:abcdef12", name: "Web guest", service: "Haircut (men)", date_iso: "2026-12-08", slot: "12:00 PM", status: "confirmed" },
    { id: "b4", client_id: "c1", contact: "919800000004", name: "Old", service: "Haircut (men)", date_iso: "2026-12-08", slot: "1:00 PM", status: "confirmed" },
    { id: "b5", client_id: "c1", contact: "919800000005", name: "Gone", service: "Haircut (men)", date_iso: "2026-12-08", slot: "2:00 PM", status: "cancelled" },
    { id: "b6", client_id: "c1", contact: "919800000006", name: "Stop", service: "Haircut (men)", date_iso: "2026-12-08", slot: "3:00 PM", status: "confirmed" },
    { id: "x1", client_id: "c2", contact: "919800000009", name: "Other", service: "Cut", date_iso: "2026-12-08", slot: "10:00 AM", status: "confirmed" },
  ],
  sessions: [
    { client_id: "c1", contact: "919800000001", state: { lang: "te" }, last_inbound_at: hAgo(2) },
    { client_id: "c1", contact: "919800000002", state: { lang: "hg" }, last_inbound_at: hAgo(1) },
    { client_id: "c1", contact: "919800000004", state: {}, last_inbound_at: hAgo(30) },
    { client_id: "c1", contact: "919800000006", state: { optedOut: true }, last_inbound_at: hAgo(1) },
    { client_id: "c1", contact: "919800000003", state: {}, last_inbound_at: hAgo(1) }, // a different person who must get nothing
  ],
});
const { handler, _test } = require("./paid.js");
let ipn = 0;
const call = (method, body, key = KEY) => handler({ httpMethod: method, headers: Object.assign({ "x-nf-client-connection-ip": "9.9.9." + (ipn++ % 200) }, key ? { authorization: "Bearer " + key } : {}), body: body ? JSON.stringify(body) : null })
  .then((r) => Object.assign(r, { data: JSON.parse(r.body) }));
const sentTo = (n) => graph.sent.filter((m) => m.to === n);
let k = 0; const ok = (name) => { k++; console.log("  ✓ " + name); };

(async () => {
  assert.strictEqual((await call("POST", { action: "paid", booking_id: "b1", method: "cash" }, null)).statusCode, 401);
  assert.strictEqual((await call("POST", { action: "paid", booking_id: "b1", method: "cash" }, "00000000-0000-0000-0000-000000000000")).statusCode, 401);
  assert.strictEqual((await call("DELETE")).statusCode, 405);
  ok("needs the shop's dashboard key; other methods refused");

  // the check: marks paid → one receipt, serial +1, no receipt to anyone else
  let r = await call("POST", { action: "paid", booking_id: "b1", method: "cash" });
  assert.strictEqual(r.statusCode, 200, r.body);
  assert.match(r.data.serial, /^KB\/\d{4}\/0001$/); assert.strictEqual(r.data.total, 25000); assert.strictEqual(r.data.sent, true);
  assert.strictEqual(graph.sent.length, 1); assert.strictEqual(sentTo("919800000001").length, 1);
  assert.match(graph.sent[0].text.body, /^చెల్లింపు అందింది/); assert.match(graph.sent[0].text.body, /Total paid: ₹250\.00/);
  assert.strictEqual(store.bookings.find((b) => b.id === "b1").status, "completed");
  ok("Paid (cash, price from the menu) → receipt 0001 to that customer only, in her language (Telugu), booking completed");

  r = await call("POST", { action: "paid", booking_id: "b1", method: "upi", amount: 999 });
  assert.strictEqual(r.data.already, true); assert.strictEqual(r.data.serial.slice(-4), "0001"); assert.strictEqual(r.data.total, 25000);
  assert.strictEqual(graph.sent.length, 1, "a second tap must not send a second receipt");
  ok("second tap: same number back, nothing sent, amount unchanged");

  r = await call("POST", { action: "paid", booking_id: "b2", method: "upi" });
  assert.strictEqual(r.statusCode, 400); assert.strictEqual(r.data.error, "amount");
  assert.strictEqual(store.receipt_counters.find((c) => c.client_id === "c1").last, 1, "a refused tap must not use a number");
  r = await call("POST", { action: "paid", booking_id: "b2", method: "upi", amount: 15500 });
  assert.strictEqual(r.data.serial.slice(-4), "0002"); assert.strictEqual(r.data.sent, true);
  assert.match(sentTo("919800000002")[0].text.body, /^Payment mil gaya/); assert.match(r.data.text, /₹15,500\.00/);
  ok("price range → owner types the amount; serial +1 (0002); Hinglish first line");

  for (const [id, why] of [["b3", "web_visitor"], ["b4", "outside_24h"], ["b6", "opted_out"]]) {
    r = await call("POST", { action: "paid", booking_id: id, method: "cash" });
    assert.strictEqual(r.statusCode, 200); assert.strictEqual(r.data.sent, false); assert.strictEqual(r.data.reason, why);
    assert.match(r.data.text, /Tax|Receipt/); // the owner gets the text to share
  }
  assert.strictEqual(graph.sent.length, 2); assert.strictEqual(sentTo("919800000003").length, 0);
  assert.strictEqual(store.receipt_counters.find((c) => c.client_id === "c1").last, 5);
  ok("website visitor / over 24 h / STOP → numbered, not sent, text shown for the owner to share");

  r = await call("POST", { action: "paid", booking_id: "b5", method: "cash" });
  assert.strictEqual(r.statusCode, 409); assert.strictEqual(r.data.error, "not_payable");
  r = await call("POST", { action: "paid", booking_id: "x1", method: "cash", amount: 100 });
  assert.strictEqual(r.statusCode, 404, "another shop's booking");
  for (const bad of [{ method: "card" }, { amount: -5 }, { amount: "1e9" }, { amount: 10.555 }, { booking_id: "b1'; drop" }, { booking_id: "" }]) {
    r = await call("POST", Object.assign({ action: "paid", booking_id: "b2", method: "cash" }, bad));
    assert.strictEqual(r.statusCode, 400, JSON.stringify(bad));
  }
  assert.strictEqual((await call("POST", null)).statusCode, 400);
  assert.strictEqual((await call("POST", { action: "paid", booking_id: "b2", method: "cash", pad: "x".repeat(5000) })).statusCode, 413);
  assert.strictEqual(graph.sent.length, 2);
  ok("cancelled booking, other shop's booking, bad method/amount/id all refused; nothing sent");

  // GST settings in Setup
  assert.deepStrictEqual((await call("GET")).data.gst, { mode: "none" });
  r = await call("POST", { action: "gst", gst: { mode: "regular", gstin: "36ABCDE1234F1Z5", sac: "999722", rate: 18, state: "Telangana", prefix: "gs" } });
  assert.strictEqual(r.statusCode, 200, r.body); assert.strictEqual(r.data.gst.prefix, "GS");
  assert.strictEqual(store.clients[0].config.gst.rate, 18); assert.strictEqual(store.clients[0].config.catalog.length, 2, "other settings kept");
  for (const bad of [{ mode: "regular", gstin: "36ABCDE1234F1Z5", sac: "999722", rate: 7 }, { mode: "regular", gstin: "bad", sac: "999722", rate: 18 },
    { mode: "composition" }, { mode: "vat" }, { mode: "none", prefix: "<script>" }, { mode: "regular", gstin: "36ABCDE1234F1Z5", sac: "12", rate: 18 }]) {
    r = await call("POST", { action: "gst", gst: bad });
    assert.strictEqual(r.statusCode, 400, JSON.stringify(bad)); assert.ok(r.data.message.length > 5);
  }
  assert.strictEqual(store.clients[0].config.gst.rate, 18, "bad settings never saved");
  store.bookings.push({ id: "b7", client_id: "c1", contact: "919800000001", name: "Ravi", service: "Haircut (men)", date_iso: "2026-12-09", slot: "10:00 AM", status: "confirmed" });
  r = await call("POST", { action: "paid", booking_id: "b7", method: "upi" });
  assert.match(r.data.serial, /^GS\/\d{4}\/0006$/); assert.match(r.data.text, /Tax Invoice/); assert.match(r.data.text, /CGST 9%: ₹19\.07/);
  ok("Setup saves checked GST settings (bad ones refused with a reason); next receipt is a GS tax invoice, 0006");

  // another shop has its own series
  r = await call("POST", { action: "paid", booking_id: "x1", method: "cash", amount: 100 }, KEY2);
  assert.match(r.data.serial, /\/0001$/);
  ok("each shop has its own receipt series");

  assert.strictEqual(_test.priceFor({ catalog }, "haircut (MEN)"), 25000); assert.strictEqual(_test.priceFor({ catalog }, "Bridal makeup"), null);
  ok("menu price lookup ignores case; 'from ₹…' is never guessed");
  // the receipt went out but the inbox log failed: still "sent", so the owner doesn't send it twice
  store.bookings.push({ id: "b8", client_id: "c1", contact: "919800000002", name: "Sita", service: "Haircut (men)", date_iso: "2026-12-09", slot: "11:00 AM", status: "confirmed" });
  const real = global.fetch; let failed = 0;
  global.fetch = async (url, opts = {}) => {
    if (!failed && opts.method === "POST" && /\/rest\/v1\/messages$/.test(url)) { failed++; return { ok: false, status: 503, text: async () => "{}" }; }
    return real(url, opts);
  };
  try { r = await call("POST", { action: "paid", booking_id: "b8", method: "cash" }); } finally { global.fetch = real; }
  assert.strictEqual(failed, 1); assert.strictEqual(r.statusCode, 200); assert.strictEqual(r.data.sent, true); assert.ok(!r.data.reason, r.body);
  ok("receipt sent but the inbox log failed → still reported as sent");
  console.log(`paid.test.js: ${k} checks passed`);
})().catch((e) => { console.error(e); process.exit(1); });
