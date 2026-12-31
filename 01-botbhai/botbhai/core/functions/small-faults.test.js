// Faults found by the 155 code checks (25 Dec 2026), each one kept fixed. Run: NO_DELAY=1 node core/functions/small-faults.test.js
const assert = require("assert");
const KEY = "ab12".repeat(9), ADMIN = "k".repeat(40), CID = "11111111-1111-4111-8111-111111111111", V = "visitor-123456";
Object.assign(process.env, { NO_DELAY: "1", SITE_URL: "https://botbhai.example", BILLING_ADMIN_KEY: ADMIN, BILLING_UPI_ID: "kalpalabs@ybl" });
const { store, graph } = require("./_fake.js")({
  clients: [{ id: CID, name: "Glow Studio", niche: "salon", phone_number_id: "PNID", owner_whatsapp: "919000000000", active: true, dashboard_token: KEY, config: { business: "Glow Studio" } }],
  leads: [{ client_id: CID, contact: "tg:777", name: "Ravi" }, { client_id: CID, contact: "919812345678", name: "Sita" }],
  jobs: [{ client_id: CID, type: "voice_call", payload: { to: "919812345678" } }, { client_id: CID, type: "voice_call", payload: { to: "919800000001" } }],
  bookings: [{ id: "b1", client_id: CID, contact: "919800000001", name: "Asha", service: "Facial", date_iso: "2026-12-25", slot: "10:00 AM", status: "confirmed" }],
});
const H = require("../humanize.js");
const ask = (fn, body, auth, query) => require(fn).handler({ httpMethod: "POST", headers: Object.assign({ "x-nf-client-connection-ip": "1.2.3.4" }, auth ? { authorization: "Bearer " + auth } : {}), queryStringParameters: query || {}, body: JSON.stringify(body) })
  .then((r) => Object.assign(r, { data: JSON.parse(r.body || "{}") }));
const owner = () => graph.sent.filter((m) => m.to === "919000000000").map((m) => JSON.stringify(m));
const ok = (name) => console.log("  ✓ " + name);

(async () => {
  let r = await ask("./chat.js", { client: CID, visitor: V, text: "worst service, my hair is ruined, I am very angry" });
  assert.strictEqual(r.statusCode, 200);
  assert.ok(owner().some((t) => /Unhappy visitor/.test(t)), "the owner hears of a complaint made on the website");
  ok("a complaint on the website reaches the owner, as the visitor is told");

  r = await ask("./chat.js", { client: CID, visitor: V, text: "a".repeat(501) });
  assert.ok(r.statusCode === 200 && /shorter/.test(r.data.replies[0].text)); ok("a very long message gets an answer, not silence");

  const bill = { action: "create", client_id: CID, items: [{ desc: "Monthly plan", amount: 1499 }], period: "Dec 2026" };
  const one = await ask("./billing.js", bill, ADMIN), two = await ask("./billing.js", bill, ADMIN);
  assert.strictEqual(store.invoices.length, 1); assert.strictEqual(two.data.invoice.number, one.data.invoice.number); assert.ok(two.data.already);
  await ask("./billing.js", Object.assign({}, bill, { period: "Jan 2027" }), ADMIN);
  await ask("./billing.js", Object.assign({}, bill, { again: true }), ADMIN);
  assert.strictEqual(store.invoices.length, 3); ok("a second tap shows the same invoice; another month, or again: true, makes a new one");

  r = await ask("./paid.js", { action: "paid", booking_id: "b1", method: "cash", amount: 1150.1 }, KEY);
  assert.strictEqual(r.statusCode, 200, r.body); assert.strictEqual(store.bookings[0].amount_paise, 115010);
  assert.strictEqual((await ask("./paid.js", { action: "paid", booking_id: "b1", method: "cash", amount: 10.005 }, KEY)).statusCode, 400);
  ok("₹1,150.10 is a real amount; half a paisa is not");

  const erase = (contact) => ask("./admin.js", { action: "erase", client_id: CID, contact, confirm: "ERASE" }, ADMIN);
  assert.strictEqual((await erase("tg:777")).statusCode, 200); assert.ok(!store.leads.some((l) => l.contact === "tg:777"));
  assert.strictEqual((await erase("98123 45678")).statusCode, 200);
  assert.ok(!store.leads.some((l) => l.contact === "919812345678") && store.jobs.length === 1 && store.jobs[0].payload.to === "919800000001");
  ok("erase works for a Telegram customer and for a number typed without 91, queued calls included");

  r = await require("./activity.js").handler({ httpMethod: "GET", headers: { authorization: "Bearer " + KEY }, queryStringParameters: {} });
  assert.notStrictEqual(r.statusCode, 401, "the dashboard key opens the owner's activity feed"); ok("the owner's own key opens the activity feed");

  const src = "Haircut ₹300, Spa ₹1,200";
  assert.ok(H.translationIsSafe(src, "హెయిర్‌కట్ ₹300, స్పా ₹1,200"));
  assert.ok(!H.translationIsSafe(src, "హెయిర్‌కట్ ₹1,200, స్పా ₹300"), "swapped prices"); assert.ok(!H.translationIsSafe("Thank you!", " "), "empty answer");
  ok("a translation with swapped prices, or an empty one, is thrown away");

  const E = require("../engine.js"), S = require("../../setups/salon/bot.config.js"); const bot = E.createBot(S);
  let st = E.newState(); const say = (t, now) => { const o = bot.handle(st, t, { now, contact: "x", busy: [] }); st = o.state; return o; };
  say("book haircut", "2026-12-24T05:00:00Z");
  for (let i = 0; i < 6 && !st.data.slot; i++) say(st.data.date_iso || !st.data.service ? "1" : "tomorrow", "2026-12-24T05:00:00Z");
  assert.ok(st.data.date_iso === "2026-12-25" && st.data.slot, JSON.stringify(st.data));
  const late = say("Ravi", "2027-01-10T05:00:00Z");
  assert.ok(!late.events.some((e) => e.type === "booking") && !st.data.date_iso && late.replies.length); ok("a name typed two weeks later does not book a day that is over");

  const O = require("../onboard.js"), form = { business: "Glow Studio", owner_name: "Lakshmi", address: "Road 36, Hyderabad", owner_whatsapp: "9849012345", owner_email: "o@example.com", open: "10:00", close: "21:00", weekly_off: [2], services: [{ name: "Haircut", price: 300, minutes: 30 }], consent: true };
  const cap = (chairs) => { const v = O.validate(Object.assign({}, form, chairs === undefined ? {} : { chairs })); return v.ok ? O.buildConfig(v.clean, S).capacity : v.errors[0].field; };
  assert.deepStrictEqual([cap("3"), cap(), cap("0"), cap("2.5")], [3, 1, "chairs", "chairs"]); ok("the sign-up form asks how many customers fit at one time, and the calendar uses it");
})().catch((e) => { console.error(e); process.exit(1); });
