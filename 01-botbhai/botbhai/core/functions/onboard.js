// Salon onboarding (A133): form → checks → clients row + config → owner login invite → 10 test chats → owner taps go live.
// No hand edits: the config is built from the form by core/onboard.js, the same rules the form page shows.
//
//   POST { action: "submit", form, turnstile }       anyone (Turnstile + 5 a day per IP) → new salon, bot OFF
//   POST { action: "invite", client_id }             Kalpa admin → Supabase Auth invite email + client_users owner row
//   POST { action: "test",   client_id }             Kalpa admin → runs the 10 test chats on the saved config
//   POST { action: "status", client_id }             Kalpa admin or that salon's owner login → progress + test results
//   POST { action: "go_live", client_id }            that salon's OWNER login only, and only after 10/10 on the current config
//
// The "n8n validation" step of the plan is this same check run here: n8n (when its connector is back) can POST the
// form to action "submit" exactly like the page does, so there is one set of rules, not two.
const crypto = require("crypto");
const L = require("./_lib.js");
const A = require("./admin.js");
const O = require("../onboard.js");
const { BotBhai, SETUPS } = require("../../setups/index.js");

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const send = (status, body) => { const r = L.json(status, body, false); r.headers["Cache-Control"] = "no-store"; return r; };
const ipOf = (e) => (e.headers && (e.headers["x-nf-client-connection-ip"] || String(e.headers["x-forwarded-for"] || "").split(",")[0].trim())) || "unknown";
const bearer = (e) => ((((e.headers && (e.headers.authorization || e.headers.Authorization)) || "").match(/^Bearer\s+(\S{8,7000})$/)) || [])[1] || "";
const hashOf = (cfg) => crypto.createHash("sha256").update(JSON.stringify(cfg || {})).digest("hex").slice(0, 16);
const audit = (client_id, action, detail) => L.db("audit_log", { method: "POST", prefer: "return=minimal", body: { client_id, action, detail } });

function testRun(client) {
  const bot = BotBhai.createBot(client.niche, client.config);
  const results = O.testChats(bot, Object.assign({}, SETUPS[client.niche], client.config), { engine: BotBhai, now: new Date().toISOString() });
  return { at: new Date().toISOString(), config_hash: hashOf(client.config), passed: results.filter((r) => r.pass).length, total: results.length, results };
}
const view = (c) => {
  const ob = c.onboarding || {}, t = ob.tests || null;
  return { client_id: c.id, business: (c.config && c.config.business) || c.name, status: c.active ? "live" : ob.status || "submitted",
    invited: !!ob.invited_at, whatsapp_connected: !!c.phone_number_id,
    tests: t && { at: t.at, passed: t.passed, total: t.total, current: t.config_hash === hashOf(c.config), results: t.results } };
};

async function submit(event, b) {
  const ip = ipOf(event);
  if (!(await L.rateHit(`onboard:${ip}`, 86400, 5))) return send(429, { error: "Too many forms from here today. Try tomorrow or call us." });
  const ts = await L.turnstileOk(b.turnstile, ip, undefined, "onboard");
  if (!ts.ok) return send(403, { error: "Please tick the 'I am human' check again.", sitekey: ts.sitekey || null });
  const v = O.validate(b.form);
  if (!v.ok) return send(400, { error: "Some answers need a fix.", errors: v.errors });
  const c = v.clean;
  const [dup] = await L.db(`clients?owner_whatsapp=eq.${L.enc(c.owner_whatsapp)}&select=id&limit=1`);
  if (dup) return send(409, { error: "This WhatsApp number already has a salon with us. We will call you." });
  const id = crypto.randomUUID();
  const config = O.buildConfig(c, SETUPS.salon);
  await L.db("clients", { method: "POST", prefer: "return=minimal", body: { id, name: c.business, niche: "salon", owner_whatsapp: c.owner_whatsapp, config, active: false,
    onboarding: { status: "submitted", owner_name: c.owner_name, owner_email: c.owner_email, consent_at: new Date().toISOString(), form_at: new Date().toISOString() } } });
  return send(201, { client_id: id, status: "submitted" });
}

async function invite(client, by) {
  const ob = client.onboarding || {};
  if (!ob.owner_email) return send(409, { error: "No owner email on this salon." });
  const site = String(process.env.URL || "").replace(/\/$/, "");
  const redirect = site ? `?redirect_to=${encodeURIComponent(`${site}/onboard.html?c=${client.id}`)}` : "";
  const res = await fetch(`${process.env.SUPABASE_URL}/auth/v1/invite${redirect}`, { method: "POST",
    headers: { apikey: process.env.SUPABASE_SERVICE_ROLE_KEY, Authorization: `Bearer ${process.env.SUPABASE_SERVICE_ROLE_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({ email: ob.owner_email, data: { client_id: client.id } }), signal: AbortSignal.timeout(10000) });
  if (res.status === 422) return send(409, { error: "That email already has a login. Add it from the Supabase dashboard." });
  if (!res.ok) throw new Error(`invite ${res.status}`);
  const uid = ((await res.json()) || {}).id;
  if (!UUID.test(uid || "")) throw new Error("invite: no user id");
  await L.db("client_users?on_conflict=client_id,user_id", { method: "POST", prefer: "resolution=merge-duplicates,return=minimal", body: { client_id: client.id, user_id: uid, role: "owner" } });
  await L.db(`clients?id=eq.${L.enc(client.id)}`, { method: "PATCH", prefer: "return=minimal", body: { onboarding: Object.assign({}, ob, { status: ob.status === "submitted" ? "invited" : ob.status, invited_at: new Date().toISOString() }) } });
  await audit(client.id, "onboard_invite", { by });
  return send(200, { client_id: client.id, invited: true });
}

exports.handler = async (event) => {
  if (event.httpMethod !== "POST") return send(405, { error: "POST only" });
  if ((event.body || "").length > 20000) return send(413, { error: "Too big." });
  let b; try { b = JSON.parse(event.body || "{}"); } catch (e) { return send(400, { error: "Bad JSON." }); }
  if (!b || typeof b !== "object" || !["submit", "invite", "test", "status", "go_live"].includes(b.action)) return send(400, { error: "Unknown action." });
  try {
    if (b.action === "submit") return await submit(event, b);

    const ip = ipOf(event);
    const who = await A.whoIs(event); // { by } admin · "owner" any other login · null
    const uid = who === "owner" ? await A.authUser(bearer(event)) : null;
    if (!who) {
      if (!(await L.rateHit(`onboardfail:${ip}`, 600, 20))) return send(429, { error: "Too many tries. Wait 10 minutes." });
      return send(401, { error: "Sign in first." });
    }
    if (!UUID.test(String(b.client_id || ""))) return send(400, { error: "Bad client id." });
    const id = L.enc(b.client_id);
    const [client] = await L.db(`clients?id=eq.${id}&select=id,name,niche,config,active,phone_number_id,onboarding&limit=1`);
    let owner = false;
    if (uid && client) { const [m] = await L.db(`client_users?client_id=eq.${id}&user_id=eq.${L.enc(uid)}&role=eq.owner&select=user_id&limit=1`); owner = !!m; }
    if (!client || (who === "owner" && !owner)) return send(404, { error: "No such salon." }); // owners never learn other salons exist

    if (b.action === "status") return send(200, view(client));
    if (b.action === "go_live") {
      if (!owner) return send(403, { error: "Only the salon owner can turn the bot on." });
      if (client.active) return send(200, view(client));
      const t = (client.onboarding || {}).tests;
      if (!t || t.passed !== t.total || t.total < 10 || t.config_hash !== hashOf(client.config)) return send(409, { error: "Test chats must pass 10 of 10 on the current setup first.", status: view(client) });
      await L.db(`clients?id=eq.${id}`, { method: "PATCH", prefer: "return=minimal", body: { active: true, onboarding: Object.assign({}, client.onboarding, { status: "live", live_at: new Date().toISOString() }) } });
      await audit(client.id, "onboard_go_live", { by: uid });
      return send(200, Object.assign(view(client), { status: "live" }));
    }
    if (who === "owner") return send(403, { error: "Kalpa admins only." });
    if (client.active) return send(409, { error: "This salon is already live." });
    if (b.action === "invite") return await invite(client, who.by);
    // test
    const tests = testRun(client);
    const ob = Object.assign({}, client.onboarding, { tests, status: tests.passed === tests.total ? "tested" : (client.onboarding || {}).status || "submitted" });
    await L.db(`clients?id=eq.${id}`, { method: "PATCH", prefer: "return=minimal", body: { onboarding: ob } });
    await audit(client.id, "onboard_test", { by: who.by, passed: tests.passed });
    return send(200, view(Object.assign({}, client, { onboarding: ob })));
  } catch (e) {
    console.error("onboard", String(e.message).slice(0, 120)); await L.opsAlert("onboard", e);
    return send(500, { error: "Something broke. Try again." });
  }
};
exports._test = { hashOf };
