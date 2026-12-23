// Kalpa admin console function (A132) against the in-memory Supabase fake. Run: node core/functions/admin.test.js
const assert = require("assert");
const ADMIN = "a".repeat(40);
Object.assign(process.env, { BILLING_ADMIN_KEY: ADMIN });
const now = Date.now(), ago = (h) => new Date(now - h * 3600e3).toISOString();
const { store } = require("./_fake.js")({
  clients: [
    { id: "11111111-1111-4111-8111-111111111111", name: "Glow Studio", niche: "salon", active: true, config: { business: "Glow Studio" }, dashboard_token: "secret-key-never-shown", created_at: "2026-11-20T05:00:00Z" },
    { id: "22222222-2222-4222-8222-222222222222", name: "శ్రీ లక్ష్మి 💇 Beauty Parlour & Spa With A Very Long Name Indeed", niche: "salon", active: true, config: {} },
    { id: "33333333-3333-4333-8333-333333333333", name: "Old Gym", niche: "gym", active: false, config: {} },
  ],
  messages: [
    { client_id: "11111111-1111-4111-8111-111111111111", contact: "919812345678", direction: "in", body: "Haircut tomorrow 5pm?", created_at: ago(2) },
    { client_id: "11111111-1111-4111-8111-111111111111", contact: "919812345678", direction: "out", body: "Booked ✅ 5 PM", created_at: ago(1.9) },
    { client_id: "22222222-2222-4222-8222-222222222222", contact: "919800000001", direction: "in", body: "hi", created_at: ago(24 * 5) },
  ],
  leads: [
    { client_id: "11111111-1111-4111-8111-111111111111", contact: "919812345678", details: { reminders: { r24: ago(20), r2: ago(3), old: ago(24 * 9) } } },
    { client_id: "11111111-1111-4111-8111-111111111111", contact: "919800000009", details: {} },
  ],
  members: [{ client_id: "11111111-1111-4111-8111-111111111111", phone: "919800000002", reminders: { d7: ago(30), d3: "not a date" } }],
  bot_errors: [
    { client_id: "22222222-2222-4222-8222-222222222222", fn: "reminders", detail: "send failed", at: new Date(now - 60e3).toISOString() },
  ],
  sessions: [{ client_id: "11111111-1111-4111-8111-111111111111", contact: "919812345678", status: "bot", state: {} }],
  invoices: [
    { number: "KL/26-27/010", client_id: "11111111-1111-4111-8111-111111111111", period: "Nov 2026", total_paise: 149900, status: "paid", issued_on: "2026-11-30", view_key: "vk-never-shown-1", paid_ref: "UTR123456" },
    { number: "KL/26-27/011", client_id: "11111111-1111-4111-8111-111111111111", period: "Dec 2026", total_paise: 149900, status: "due", issued_on: "2026-12-20", view_key: "vk-never-shown-2" },
    { number: "KL/26-27/012", client_id: "11111111-1111-4111-8111-111111111111", period: "Dec 2026 (typo)", total_paise: 999900, status: "void", issued_on: "2026-12-21", view_key: "vk-never-shown-3" },
  ],
  kalpa_admins: [{ user_id: "aaaaaaaa-0000-4000-8000-000000000001" }],
  audit_log: [],
});
// Supabase Auth stand-in: one good user token for a kalpa admin, one for an ordinary salon owner.
const fakeFetch = global.fetch;
global.fetch = async (url, opts = {}) => {
  if (String(url).endsWith("/auth/v1/user")) {
    const tok = ((opts.headers || {}).Authorization || "").replace(/^Bearer /, "");
    const users = { "h.admin.sig": "aaaaaaaa-0000-4000-8000-000000000001", "h.owner.sig": "bbbbbbbb-0000-4000-8000-000000000002" };
    const id = users[tok];
    return { ok: !!id, status: id ? 200 : 401, text: async () => JSON.stringify(id ? { id } : { msg: "bad jwt" }), json: async () => (id ? { id } : { msg: "bad jwt" }) };
  }
  return fakeFetch(url, opts);
};
const { handler } = require("./admin.js");
const call = (method, body, { key = ADMIN, ip = "1.2.3.4" } = {}) => handler({ httpMethod: method, headers: Object.assign({ "x-nf-client-connection-ip": ip }, key ? { authorization: "Bearer " + key } : {}), body: body ? JSON.stringify(body) : null })
  .then((r) => Object.assign(r, { data: JSON.parse(r.body || "{}") }));
const C1 = "11111111-1111-4111-8111-111111111111", C2 = "22222222-2222-4222-8222-222222222222", C3 = "33333333-3333-4333-8333-333333333333";
let k = 0; const ok = (name) => { k++; console.log("  ✓ " + name); };

(async () => {
  // ---- only a Kalpa admin gets in
  assert.strictEqual((await call("GET", null, { key: null })).statusCode, 401);
  assert.strictEqual((await call("GET", null, { key: "x".repeat(40) })).statusCode, 401);
  assert.strictEqual((await call("GET", null, { key: "h.owner.sig" })).statusCode, 403, "a salon owner's login is not an admin");
  assert.strictEqual((await call("GET", null, { key: "h.bad.sig" })).statusCode, 401);
  assert.strictEqual((await call("GET", null, { key: "h.admin.sig" })).statusCode, 200, "kalpa_admins user gets in");
  const saved = process.env.BILLING_ADMIN_KEY; process.env.BILLING_ADMIN_KEY = "short";
  assert.strictEqual((await call("GET", null, { key: "short" })).statusCode, 401, "a weak admin key is never accepted");
  process.env.BILLING_ADMIN_KEY = saved;
  assert.strictEqual((await call("PUT", {})).statusCode, 405);
  ok("kalpa_admin only: admin key (≥ 32 chars) or a Supabase login listed in kalpa_admins; owners 403, others 401");

  // ---- wrong-key flood is slowed down
  let last; for (let i = 0; i < 25; i++) last = await call("GET", null, { key: "z".repeat(40), ip: "9.9.9.9" });
  assert.strictEqual(last.statusCode, 429);
  ok("20 wrong keys in 10 minutes from one IP → 429");

  // ---- health list
  let r = await call("GET");
  const byId = Object.fromEntries(r.data.clients.map((c) => [c.id, c]));
  assert.strictEqual(r.data.clients.length, 3);
  assert.strictEqual(byId[C1].reminders_week, 3, "2 lead reminders + 1 member reminder in 7 days; old + bad dates ignored");
  assert.strictEqual(byId[C1].errors_today, 0); assert.strictEqual(byId[C1].health, "ok");
  assert.strictEqual(byId[C1].last_message_at, store.messages[1].created_at);
  assert.strictEqual(byId[C2].errors_today, 1); assert.strictEqual(byId[C2].health, "errors");
  assert.strictEqual(byId[C3].health, "paused"); assert.strictEqual(byId[C3].last_message_at, null);
  assert.ok(!JSON.stringify(r.data).includes("secret-key-never-shown") && !/dashboard_key|owner_whatsapp|phone_number_id/.test(r.body), "no keys or numbers leave the server");
  assert.strictEqual(r.headers["Cache-Control"], "no-store");
  ok("health: last message, reminders this week, errors today, paused/errors/quiet/ok; no secrets in the reply");

  // ---- admin page reel (23 Dec 2026): the day they joined and their newest bill (void ones skipped), no invoice keys or UTRs
  assert.strictEqual(byId[C1].joined_at, "2026-11-20T05:00:00Z");
  assert.deepStrictEqual(byId[C1].last_bill, { period: "Dec 2026", rupees: 1499, status: "due" }, "newest non-void bill; the void typo is skipped");
  assert.strictEqual(byId[C2].joined_at, null); assert.strictEqual(byId[C2].last_bill, null, "no bill yet → null, never a guess");
  assert.ok(!/vk-never-shown|UTR123456|KL\/26-27/.test(r.body), "no invoice view keys, payment refs or numbers leave the server");
  ok("joined date + newest bill (period, ₹, due/paid) per salon; void bills skipped; no invoice keys or UTRs in the reply");

  // ---- pause + resume (logged with who did it)
  r = await call("POST", { action: "pause", client_id: C1 });
  assert.strictEqual(r.statusCode, 200, r.body); assert.strictEqual(store.clients[0].active, false);
  assert.ok(store.audit_log.some((a) => a.client_id === C1 && a.action === "admin_pause" && a.detail.by === "admin-key"));
  r = await call("POST", { action: "resume", client_id: C1 }, { key: "h.admin.sig" });
  assert.strictEqual(store.clients[0].active, true);
  assert.ok(store.audit_log.some((a) => a.action === "admin_resume" && a.detail.by === "aaaaaaaa-0000-4000-8000-000000000001"));
  assert.strictEqual((await call("POST", { action: "pause", client_id: "44444444-4444-4444-8444-444444444444" })).statusCode, 404);
  ok("pause / resume flips clients.active (every bot function skips paused salons) and writes who did it to audit_log");

  // ---- read-only support view, logged before anything is shown
  const before = store.audit_log.length;
  r = await call("POST", { action: "view", client_id: C1 });
  assert.strictEqual(r.statusCode, 200, r.body);
  assert.strictEqual(store.audit_log.length, before + 1); assert.strictEqual(store.audit_log.at(-1).action, "support_view");
  assert.strictEqual(r.data.messages.length, 2); assert.strictEqual(r.data.messages[0].contact, "•••• 5678", "numbers masked to the last 4 digits");
  assert.ok(!r.body.includes("919812345678"));
  assert.strictEqual(r.data.read_only, true);
  const msgCount = store.messages.length, sesCopy = JSON.stringify(store.sessions);
  for (const a of ["send", "reply", "delete", "update"]) assert.strictEqual((await call("POST", { action: a, client_id: C1 })).statusCode, 400);
  assert.strictEqual(store.messages.length, msgCount); assert.strictEqual(JSON.stringify(store.sessions), sesCopy);
  ok("support view: logged first, numbers masked, no action can write messages or chats");

  // ---- hostile input
  for (const body of [{ action: "pause", client_id: "c1&active=eq.false" }, { action: "view", client_id: "x".repeat(500) }, { action: "pause" }, { action: "💥", client_id: C1 }])
    assert.strictEqual((await call("POST", body)).statusCode, 400, JSON.stringify(body).slice(0, 60));
  assert.strictEqual((await handler({ httpMethod: "POST", headers: { authorization: "Bearer " + ADMIN }, body: "{not json" })).statusCode, 400);
  assert.strictEqual((await handler({ httpMethod: "POST", headers: { authorization: "Bearer " + ADMIN }, body: "x".repeat(20000) })).statusCode, 413);
  ok("bad ids, missing ids, unknown actions, broken JSON → 400; huge body → 413");

  // ---- if the audit log can't be written, the support view refuses
  const realFetch = global.fetch;
  global.fetch = async (url, opts = {}) => (String(url).includes("/audit_log") && opts.method === "POST" ? { ok: false, status: 500, text: async () => "down", json: async () => ({}) } : realFetch(url, opts));
  assert.strictEqual((await call("POST", { action: "view", client_id: C1 })).statusCode, 503);
  global.fetch = realFetch;
  ok("no log, no look: support view refuses when audit_log is down");

  // ---- erase (audit 17 Dec 2026, row 118): one customer on request, or a stopped salon's customers; invoices kept
  const N = "919812345678";
  store.sessions.push({ client_id: C1, contact: "919800000009", status: "bot", state: {} }); store.members.push({ client_id: C1, phone: N, reminders: {} });
  store.bookings.push({ id: "b1", client_id: C1, contact: N, date_iso: "2026-12-20", slot: "5:00 PM", status: "confirmed" }, { id: "b2", client_id: C1, contact: "919800000009", date_iso: "2026-12-21", slot: "5:00 PM", status: "confirmed" });
  store.invoices.push({ number: "KL/26-27/001", client_id: C3, total_paise: 99900, status: "paid" });
  r = await call("POST", { action: "erase", client_id: C1, contact: "+91 98123 45678" });
  assert.strictEqual(r.statusCode, 400, "needs the typed confirmation"); assert.ok(store.messages.some((m) => m.contact === N));
  r = await call("POST", { action: "erase", client_id: C1, contact: "+91 98123 45678", confirm: "ERASE" });
  assert.strictEqual(r.statusCode, 200, r.body);
  for (const t of ["messages", "leads", "sessions", "bookings"]) assert.ok(!store[t].some((x) => x.client_id === C1 && x.contact === N), t + " still holds the customer");
  assert.ok(!store.members.some((m) => m.client_id === C1 && m.phone === N), "member row");
  assert.ok(store.leads.some((l) => l.contact === "919800000009") && store.bookings.some((b) => b.id === "b2"), "other customers untouched");
  const er = store.audit_log.find((a) => a.action === "erase_contact"); assert.ok(er && er.detail.contact === "•••• 5678" && !JSON.stringify(er).includes(N), "audited, number masked");
  ok("erase one customer: chats, lead, session, bookings and member row gone; others kept; audit row with a masked number");
  assert.strictEqual((await call("POST", { action: "erase", client_id: C1, confirm: "ERASE" })).statusCode, 409, "a live salon can't be wiped");
  assert.strictEqual((await call("POST", { action: "erase", client_id: C1, contact: "drop table", confirm: "ERASE" })).statusCode, 400);
  store.messages.push({ client_id: C3, contact: "919800000003", direction: "in", body: "hi", created_at: new Date().toISOString() });
  store.leads.push({ client_id: C3, contact: "919800000003", details: {} });
  r = await call("POST", { action: "erase", client_id: C3, confirm: "ERASE" }); assert.strictEqual(r.statusCode, 200);
  assert.ok(!store.messages.some((m) => m.client_id === C3) && !store.leads.some((l) => l.client_id === C3));
  assert.ok(store.invoices.some((i) => i.client_id === C3) && store.clients.some((c) => c.id === C3), "invoices and the salon row are kept");
  assert.ok(store.audit_log.some((a) => a.action === "erase_all" && a.client_id === C3));
  ok("erase a paused salon's customers after it stops: all customer rows gone, invoices and salon row kept; live salons refused");
  global.fetch = async (url, opts) => (String(url).includes("/audit_log") ? { ok: false, status: 503, text: async () => "{}" } : realFetch(url, opts));
  store.messages.push({ client_id: C1, contact: "919800000004", direction: "in", body: "x", created_at: new Date().toISOString() });
  r = await call("POST", { action: "erase", client_id: C1, contact: "919800000004", confirm: "ERASE" }); global.fetch = realFetch;
  assert.strictEqual(r.statusCode, 503); assert.ok(store.messages.some((m) => m.contact === "919800000004"), "nothing deleted without the audit row");
  ok("no log, no erase: refused while audit_log is down");

  // ---- bot failures land in bot_errors (what "errors today" counts); logging never throws
  const L = require("./_lib.js"); const n0 = store.bot_errors.length;
  await L.logError(C1, "reminders", new Error("Meta 400 " + "x".repeat(500)));
  assert.strictEqual(store.bot_errors.length, n0 + 1); assert.ok(store.bot_errors.at(-1).detail.length <= 160);
  store.bot_errors.at(-1).at = new Date().toISOString(); // the real table fills `at` with now()
  global.fetch = async () => { throw new Error("offline"); };
  await L.logError(C1, "reminders", "boom"); global.fetch = realFetch;
  assert.strictEqual((await call("GET")).data.clients.find((c) => c.id === C1).errors_today, 1);
  ok("logError writes one short row per bot failure and never throws, even offline");

  console.log(`admin function: ${k} checks passed`);
})().catch((e) => { console.error(e); process.exit(1); });
