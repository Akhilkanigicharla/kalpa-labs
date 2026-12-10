// Kalpa admin console function (A132) against the in-memory Supabase fake. Run: node core/functions/admin.test.js
const assert = require("assert");
const ADMIN = "a".repeat(40);
Object.assign(process.env, { BILLING_ADMIN_KEY: ADMIN });
const now = Date.now(), ago = (h) => new Date(now - h * 3600e3).toISOString();
const { store } = require("./_fake.js")({
  clients: [
    { id: "11111111-1111-4111-8111-111111111111", name: "Glow Studio", niche: "salon", active: true, config: { business: "Glow Studio" }, dashboard_token: "secret-key-never-shown" },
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
