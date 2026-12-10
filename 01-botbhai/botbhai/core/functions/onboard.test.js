// Salon onboarding (A133): form → checks → clients row + config → invite → 10 test chats → owner go-live, with 0 hand edits.
// Run: NO_DELAY=1 node core/functions/onboard.test.js   (in-memory Supabase + Supabase Auth + Turnstile fakes, no network)
const assert = require("assert");
const ADMIN = "a".repeat(40);
Object.assign(process.env, { BILLING_ADMIN_KEY: ADMIN, URL: "https://botbhai.example" });
const OWNER = "bbbbbbbb-0000-4000-8000-000000000002", STRANGER = "cccccccc-0000-4000-8000-000000000003";
const { store } = require("./_fake.js")({ kalpa_admins: [{ user_id: "aaaaaaaa-0000-4000-8000-000000000001" }], client_users: [], rate_hits: [] });
const invites = [];
const fakeFetch = global.fetch;
global.fetch = async (url, opts = {}) => {
  const u = String(url), r = (status, data) => ({ ok: status < 300, status, text: async () => JSON.stringify(data), json: async () => data });
  if (u.endsWith("/auth/v1/user")) {
    const id = { "h.admin.sig": "aaaaaaaa-0000-4000-8000-000000000001", "h.owner.sig": OWNER, "h.stranger.sig": STRANGER }[((opts.headers || {}).Authorization || "").replace(/^Bearer /, "")];
    return r(id ? 200 : 401, id ? { id } : { msg: "bad jwt" });
  }
  if (u.includes("/auth/v1/invite")) {
    const body = JSON.parse(opts.body); invites.push({ url: u, body, auth: opts.headers.Authorization });
    return body.email === "taken@example.com" ? r(422, { msg: "already registered" }) : r(200, { id: OWNER, email: body.email });
  }
  return fakeFetch(url, opts);
};
const O = require("../onboard.js");
const { BotBhai: B, SETUPS } = require("../../setups/index.js");
const { handler } = require("./onboard.js");
const call = (body, { key, ip = "1.2.3.4" } = {}) => handler({ httpMethod: "POST", headers: Object.assign({ "x-nf-client-connection-ip": ip }, key ? { authorization: "Bearer " + key } : {}), body: JSON.stringify(body) })
  .then((res) => Object.assign(res, { data: JSON.parse(res.body || "{}") }));
let k = 0, tok = 0; const ok = (name) => { k++; console.log("  ✓ " + name); };
const pass = () => "pass-action-onboard-" + ++tok;
const FORM = () => ({ business: "శ్రీ లక్ష్మి Beauty Parlour 💇", owner_name: "Lakshmi", address: "Plot 4, KPHB Colony, Hyderabad", owner_whatsapp: "+91 98490-12345", owner_email: "Owner@Example.com",
  open: "09:30", close: "19:00", weekly_off: [2], services: [{ name: "Haircut (men)", price: "200", minutes: 30 }, { name: "Threading", price: "₹50", minutes: 10 }, { name: "Bridal makeup", price: "15,000", minutes: 180 }],
  review_link: "https://g.page/r/abc123/review", consent: true });

(async () => {
  // ---- the rules (same file the form page loads)
  const v = O.validate(FORM());
  assert.ok(v.ok, JSON.stringify(v.errors));
  assert.strictEqual(v.clean.owner_whatsapp, "919849012345"); assert.strictEqual(v.clean.owner_email, "owner@example.com");
  assert.deepStrictEqual(v.clean.services.map((s) => s.price), [200, 50, 15000]);
  const fields = (f) => O.validate(f).errors.map((e) => e.field + (e.row !== undefined ? "#" + e.row : ""));
  assert.deepStrictEqual(fields({}), ["business", "owner_name", "address", "owner_whatsapp", "owner_email", "open", "services", "consent"]);
  for (const [k2, bad] of [["owner_whatsapp", "12345"], ["owner_whatsapp", "5849012345"], ["owner_whatsapp", "+1 415 555 0100"], ["owner_email", "a@b"], ["close", "09:45"],
    ["review_link", "http://g.page/x"], ["review_link", "https://g.page.evil.com/x"], ["review_link", "https://www.google.com/search?q=x"], ["review_link", "javascript:alert(1)"]]) {
    const f = Object.assign(FORM(), { [k2]: bad }); assert.ok(fields(f).includes(k2 === "close" ? "close" : k2), `${k2}=${bad} must be refused`);
  }
  assert.deepStrictEqual(fields(Object.assign(FORM(), { weekly_off: [0, 1, 2, 3, 4, 5, 6] })), ["weekly_off"], "never closed all week");
  assert.deepStrictEqual(fields(Object.assign(FORM(), { weekly_off: [1, 1] })), ["weekly_off"]);
  assert.deepStrictEqual(fields(Object.assign(FORM(), { services: [{ name: "Facial", price: 500, minutes: 60 }, { name: "facial", price: 600, minutes: 60 }] })), ["services#1"], "duplicate names");
  assert.deepStrictEqual(fields(Object.assign(FORM(), { services: [{ name: "Facial", price: 0.5, minutes: 60 }, { name: "Spa", price: 500, minutes: 2 }] })), ["services#0", "services#1"]);
  assert.deepStrictEqual(fields(Object.assign(FORM(), { services: Array.from({ length: 61 }, (_, i) => ({ name: "S" + i + "x", price: 1, minutes: 5 })) })), ["services"]);
  assert.deepStrictEqual(fields(Object.assign(FORM(), { consent: "true" })), ["consent"], "consent must be a real tick");
  assert.deepStrictEqual(fields(Object.assign(FORM(), { open: "09:45", close: "11:00" })), ["services#2"], "a 3-hour service can't fit a 75-minute day");
  const hostile = O.validate(Object.assign(FORM(), { business: "<img src=x onerror=alert(1)>\u0000 Salon" }));
  assert.ok(hostile.ok && !/[<>\u0000]/.test(hostile.clean.business), "angle brackets and control characters are stripped");
  assert.ok(O.validate(Object.assign(FORM(), { review_link: "" })).ok, "review link is optional");
  assert.ok(O.validate(FORM()).errors.every((e) => e.te && /[ఀ-౿]/.test(e.te)));
  assert.ok(O.validate({}).errors.every((e) => e.en && /[ఀ-౿]/.test(e.te)), "every error has English + Telugu words");
  ok("form rules: required fields, Indian mobile, email, hours, weekly off, 1–60 unique services, Google-only review link, consent; EN + Telugu errors");

  // ---- config is built from the form with no hand edits, and the slot times fit any opening hours
  const cfg = O.buildConfig(v.clean, SETUPS.salon);
  assert.strictEqual(cfg.hours, "9:30 AM – 7:00 PM (closed Tuesday)"); assert.strictEqual(cfg.phone, "+91 98490 12345");
  assert.deepStrictEqual(cfg.closed_weekdays, [2]); assert.strictEqual(cfg.catalog[2].price, "₹15,000");
  assert.ok(cfg.catalog[0].aliases.includes("gents cut"), "a known service keeps the setup's customer words");
  for (const [o, c] of [["06:00", "10:00"], ["17:00", "21:00"], ["10:00", "21:00"], ["09:45", "11:00"]]) {
    const vv = O.validate(Object.assign(FORM(), { open: o, close: c, weekly_off: [], services: FORM().services.slice(0, 2) })); const cc = O.buildConfig(vv.clean, SETUPS.salon);
    const r = O.testChats(B.createBot("salon", cc), cc, { engine: B, now: "2026-12-09T04:30:00Z" });
    assert.deepStrictEqual(r.filter((x) => !x.pass).map((x) => x.id + " " + x.why), [], `${o}–${c}`);
    assert.ok(cc.steps.find((s) => s.field === "slot").choices.length <= 8);
  }
  const big = O.validate(Object.assign(FORM(), { services: Array.from({ length: 60 }, (_, i) => ({ name: `Service ${i + 1} ✨ శ్రీ కేశ సౌందర్యం extra long name`.slice(0, 60), price: 100 + i, minutes: 30 })) }));
  const bigCfg = O.buildConfig(big.clean, SETUPS.salon);
  assert.strictEqual(O.testChats(B.createBot("salon", bigCfg), bigCfg, { engine: B, now: "2026-12-09T04:30:00Z" }).filter((x) => x.pass).length, 10, "60 long Telugu+emoji services");
  ok("config from the form: hours text, phone, weekly off, ₹ prices, setup words kept; early, late, short-day and 60-service salons pass 10/10");

  // ---- the 10 test chats really catch a broken bot (mutations)
  const broken = (patch) => { const c = Object.assign(JSON.parse(JSON.stringify(cfg)), patch); return O.testChats(B.createBot("salon", c), c, { engine: B, now: "2026-12-09T04:30:00Z" }).filter((x) => !x.pass).map((x) => x.id); };
  assert.ok(broken({ steps: SETUPS.salon.steps, schedule: { hours: { default: [["06:00", "10:00"]] } } }).includes("slots-in-hours"), "the old fixed 11 AM–7 PM times fail an early salon");
  assert.ok(broken({ closed_weekdays: [], schedule: Object.assign({}, cfg.schedule, { weekly_off: [] }) }).includes("closed-day") === false, "no off day: falls back to a past date, still refused");
  const lying = JSON.parse(JSON.stringify(cfg)); lying.closed_weekdays = [2];
  const liar = O.testChats(B.createBot("salon", Object.assign({}, lying, { closed_weekdays: [], schedule: Object.assign({}, cfg.schedule, { weekly_off: [] }) })), lying, { engine: B, now: "2026-12-09T04:30:00Z" });
  assert.ok(!liar.find((x) => x.id === "closed-day").pass, "a bot that books on the weekly off day fails");
  const fake = { handle: () => { throw new Error("boom"); } };
  const crashed = O.testChats(fake, cfg, { engine: B, now: "2026-12-09T04:30:00Z" });
  assert.ok(crashed.every((x) => !x.pass && /crashed/.test(x.why)), "a crashing bot fails all 10, the run does not crash");
  ok("the 10 test chats fail a bot with wrong times, one that books on the off day, and one that crashes");

  // ---- submit: Turnstile, rate limit, validation, duplicate, then a clients row with the bot OFF
  assert.strictEqual((await call({ action: "submit", form: FORM(), turnstile: "fail-x" })).statusCode, 403);
  assert.strictEqual((await call({ action: "submit", form: FORM(), turnstile: "pass-action-booking-1" })).statusCode, 403, "a booking-widget token is not an onboarding token");
  const badForm = await call({ action: "submit", form: Object.assign(FORM(), { owner_whatsapp: "123" }), turnstile: pass() });
  assert.strictEqual(badForm.statusCode, 400); assert.strictEqual(badForm.data.errors[0].field, "owner_whatsapp");
  assert.strictEqual(store.clients.length, 0, "nothing saved on a bad form");
  const sub = await call({ action: "submit", form: FORM(), turnstile: pass() });
  assert.strictEqual(sub.statusCode, 201, JSON.stringify(sub.data));
  const C = sub.data.client_id; const row = store.clients.find((c) => c.id === C);
  assert.ok(row && row.active === false && row.niche === "salon" && row.owner_whatsapp === "919849012345");
  assert.deepStrictEqual(row.config, cfg, "saved config = buildConfig(form): 0 hand edits");
  assert.ok(row.onboarding.consent_at && row.onboarding.owner_email === "owner@example.com" && !("onboarding" in row.config) && !JSON.stringify(row.config).includes("@"), "email stays out of the bot config");
  assert.strictEqual((await call({ action: "submit", form: FORM(), turnstile: pass() })).statusCode, 409, "same WhatsApp number twice");
  let last; for (let i = 0; i < 6; i++) last = await call({ action: "submit", form: FORM(), turnstile: pass() }, { ip: "7.7.7.7" });
  assert.strictEqual(last.statusCode, 429, "5 forms a day per IP");
  assert.strictEqual((await handler({ httpMethod: "POST", headers: {}, body: "x".repeat(20001) })).statusCode, 413);
  assert.strictEqual((await handler({ httpMethod: "POST", headers: {}, body: "{bad" })).statusCode, 400);
  assert.strictEqual((await handler({ httpMethod: "GET", headers: {} })).statusCode, 405);
  ok("submit: Turnstile (onboard action only), 5/day per IP, field errors, duplicate number; saves the salon with the bot OFF");

  // ---- who may do what
  assert.strictEqual((await call({ action: "test", client_id: C })).statusCode, 401);
  assert.strictEqual((await call({ action: "test", client_id: C }, { key: "h.owner.sig" })).statusCode, 404, "owner not linked yet: salon looks unknown");
  assert.strictEqual((await call({ action: "status", client_id: "not-a-uuid" }, { key: ADMIN })).statusCode, 400);
  assert.strictEqual((await call({ action: "nuke", client_id: C }, { key: ADMIN })).statusCode, 400);
  assert.strictEqual((await call({ action: "go_live", client_id: C }, { key: ADMIN })).statusCode, 403, "Kalpa can't flip a salon live; the owner taps it");
  ok("admin key / kalpa_admins for invite + test; owners only see their own salon; admins can't go live for the owner");

  // ---- invite → owner login linked to this salon
  const inv = await call({ action: "invite", client_id: C }, { key: "h.admin.sig" });
  assert.strictEqual(inv.statusCode, 200, JSON.stringify(inv.data));
  assert.strictEqual(invites[0].body.email, "owner@example.com");
  assert.ok(invites[0].url.includes("redirect_to=" + encodeURIComponent(`https://botbhai.example/onboard.html?c=${C}`)));
  assert.deepStrictEqual(store.client_users.map(({ client_id, user_id, role }) => ({ client_id, user_id, role })), [{ client_id: C, user_id: OWNER, role: "owner" }]);
  assert.strictEqual(store.clients.find((c) => c.id === C).onboarding.status, "invited");
  await call({ action: "invite", client_id: C }, { key: ADMIN });
  assert.strictEqual(store.client_users.length, 1, "a second invite does not double the owner row");
  ok("invite: Supabase Auth invite to the form's email, lands on onboard.html, owner row in client_users");

  // ---- go live is refused until 10/10 on the current config
  let g = await call({ action: "go_live", client_id: C }, { key: "h.owner.sig" });
  assert.strictEqual(g.statusCode, 409); assert.strictEqual(store.clients.find((c) => c.id === C).active, false);
  assert.strictEqual((await call({ action: "status", client_id: C }, { key: "h.stranger.sig" })).statusCode, 404, "another login can't see this salon");
  const t = await call({ action: "test", client_id: C }, { key: ADMIN });
  assert.strictEqual(t.statusCode, 200); assert.strictEqual(t.data.tests.passed, 10); assert.strictEqual(t.data.tests.total, 10);
  assert.strictEqual(t.data.status, "tested"); assert.ok(t.data.tests.current);
  store.clients.find((c) => c.id === C).config.hours = "edited by hand later";
  g = await call({ action: "go_live", client_id: C }, { key: "h.owner.sig" });
  assert.strictEqual(g.statusCode, 409, "config changed after the test: test again first"); assert.strictEqual(g.data.status.tests.current, false);
  store.clients.find((c) => c.id === C).config.hours = cfg.hours;
  const st = await call({ action: "status", client_id: C }, { key: "h.owner.sig" });
  assert.strictEqual(st.statusCode, 200); assert.strictEqual(st.data.tests.results.length, 10); assert.ok(!JSON.stringify(st.data).includes("@"), "status never echoes the email");
  g = await call({ action: "go_live", client_id: C }, { key: "h.owner.sig" });
  assert.strictEqual(g.statusCode, 200); assert.strictEqual(g.data.status, "live");
  const live = store.clients.find((c) => c.id === C);
  assert.strictEqual(live.active, true); assert.strictEqual(live.onboarding.status, "live");
  assert.ok(store.audit_log.some((a) => a.action === "onboard_go_live" && a.detail.by === OWNER) && store.audit_log.some((a) => a.action === "onboard_test"));
  assert.strictEqual((await call({ action: "test", client_id: C }, { key: ADMIN })).statusCode, 409, "a live salon is not re-tested from here");
  ok("go live: refused before 10/10 and after a later config change; owner's tap turns the bot on, audited");

  // ---- the live bot answers from the form's data
  const bot = B.createBot("salon", live.config); let s = B.newState(), out;
  for (const l of ["book", "bridal makeup", "18/12", "1", "Priya"]) { out = bot.handle(s, l, { now: "2026-12-09T04:30:00Z", contact: "+919800000001" }); s = out.state; }
  const bk = out.events.find((e) => e.type === "booking");
  assert.ok(bk && bk.booking.service === "Bridal makeup" && bk.booking.minutes === 180, "sample salon books its own 3-hour bridal slot");
  ok("sample salon: form → working bot with 0 hand edits (books 'Bridal makeup', 180 min, from the owner's own list)");

  // ---- an existing email login
  const sub2 = await call({ action: "submit", form: Object.assign(FORM(), { owner_whatsapp: "9000000001", owner_email: "taken@example.com" }), turnstile: pass() }, { ip: "8.8.8.8" });
  assert.strictEqual((await call({ action: "invite", client_id: sub2.data.client_id }, { key: ADMIN })).statusCode, 409);
  ok("an email that already has a login gets a clear 409, no half-made owner row");

  console.log(`onboard: ${k} checks passed`);
})().catch((e) => { console.error(e); process.exit(1); });
