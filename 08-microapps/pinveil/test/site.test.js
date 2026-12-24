// The PinVeil v2 site in a simulated browser (jsdom) against an in-memory fake of the API (test/fake-api.js):
// the landing sandbox in all three modes, the "what a camera sees" panel, the dashboard from sign-up to keys,
// origins and confirms, the status page and the phone page, plus page-wide rules (CSP, no third parties, honest copy).
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { ROOT, read, tick, until, load, padReady, tapDigit, createFake } = require("./helpers.js");

const PAGES = ["index.html", "privacy.html", "phone.html", "404.html", "dashboard/index.html", "status/index.html",
  ...fs.readdirSync(path.join(ROOT, "docs")).filter((f) => f.endsWith(".html")).map((f) => "docs/" + f)];

// ---------------- page-wide rules ----------------
test("every page: strict CSP (connect-src 'self'), no third-party scripts or fonts, one h1, no repo link, no street address", () => {
  for (const f of PAGES) {
    const html = read(f);
    const csp = /http-equiv="Content-Security-Policy" content="([^"]+)"/.exec(html);
    assert.ok(csp, f + ": CSP meta");
    assert.match(csp[1], /connect-src 'self'/, f);
    assert.doesNotMatch(csp[1], /unsafe-inline|unsafe-eval|https?:\/\//, f + ": CSP allows nothing remote or inline");
    for (const m of html.matchAll(/<(script|link)[^>]+(src|href)="([^"]+)"/g)) {
      if (m[1] === "link" && !/stylesheet|icon/.test(m[0])) continue;
      assert.doesNotMatch(m[3], /^https?:\/\//, `${f}: loads ${m[3]} from another site`);
    }
    assert.strictEqual((html.match(/<h1[\s>]/g) || []).length, 1, f + ": one h1");
    assert.doesNotMatch(html, /github\.com\/[^"]*kalpa|gitlab\.com/i, f + ": no code repository link");
    assert.doesNotMatch(html, /\b(road|street|nagar|colony|plot no|flat no)\b/i, f + ": no street address");
    assert.doesNotMatch(html, /\bstyle="/, f + ": no inline style attributes (CSP style-src 'self')");
  }
});

test("dashboard and phone pages are noindex; public pages are in the sitemap; robots keeps the private ones out", () => {
  for (const f of ["dashboard/index.html", "phone.html", "404.html"]) assert.match(read(f), /name="robots" content="noindex/, f);
  const sm = read("sitemap.xml");
  for (const u of ["/docs/", "/docs/api", "/docs/security", "/status/", "/privacy"]) assert.ok(sm.includes("https://pinveil.netlify.app" + u), u);
  assert.match(read("robots.txt"), /Disallow: \/dashboard\//);
});

test("prices and limits on the landing page match the API contract (spec/API.md)", () => {
  const api = read("spec/API.md"), html = read("index.html");
  for (const n of ["1,000", "50,000", "250,000"]) { assert.ok(api.includes(n), "contract " + n); assert.ok(html.includes(n), "page " + n); }
  assert.match(api, /Starter \$19/); assert.match(api, /Pro \$49/);
  assert.match(html, /data-month="\$19" data-year="\$190"/); assert.match(html, /data-month="\$49" data-year="\$490"/);
  assert.match(html, /₹999/); assert.match(html, /₹2,999/);
  assert.match(html, /The price shown is the price you pay/);
  assert.match(html, /href="dashboard\/#signup">Start free/);
  assert.match(html, /mailto:aakhiil51458@gmail\.com[^"]*">Talk to us/);
  assert.match(html, /© 2026 Kalpa Labs/);
  for (const l of ["privacy", "https://kalpalabs.dpdns.org/terms", "https://kalpalabs.dpdns.org/cookies", "https://kalpalabs.dpdns.org/refunds"]) assert.ok(html.includes(`href="${l}"`), l);
});

test("honest copy: the security page lists what PinVeil does not protect against; no 'AI-proof' or card-PIN claims", () => {
  const sec = read("docs/security.html");
  const limits = sec.slice(sec.indexOf('id="not"'), sec.indexOf('id="report"'));
  assert.ok((limits.match(/<li>/g) || []).length >= 9, "nine plain limits");
  for (const w of ["Card PINs", "compromised", "Coercion", "AI-proof", "Phishing"]) assert.ok(limits.includes(w), w);
  for (const f of PAGES) {
    const text = read(f).replace(/<[^>]+>/g, " ");
    assert.doesNotMatch(text, /\b(unhackable|100% secure|bank-grade|PCI compliant|military-grade)\b/i, f);
    assert.doesNotMatch(text, /cameras and AI can't read/i, f + ": the old overclaim");
  }
  assert.match(read("index.html"), /not for bank card PINs/i);
  assert.match(read("docs/ai.html"), /isn't on the npm registry yet/);
});

test("code: no Math.random, no innerHTML, and only src/api.js talks to the network", () => {
  for (const f of fs.readdirSync(path.join(ROOT, "src"))) {
    const code = read("src/" + f);
    assert.doesNotMatch(code, /Math\.random/, f);
    assert.doesNotMatch(code, /\.innerHTML\s*=|insertAdjacentHTML|document\.write|eval\(/, f);
    assert.doesNotMatch(code, /XMLHttpRequest|sendBeacon|WebSocket\(/, f);
    if (f !== "api.js") assert.doesNotMatch(code, /\bfetch\(/, f + " must call the API through src/api.js");
  }
  assert.match(read("src/api.js"), /var BASE = "\/pinveil\/api\/v1"/, "relative base: same origin only");
});

// ---------------- src/api.js ----------------
test("api.js: CSRF header on changes, GET retries a 503 then succeeds, POST never retries, errors read as plain messages", async () => {
  const t = load("status/index.html");
  const calls = [];
  let n = 0;
  t.w.fetch = async (u, init) => {
    calls.push({ u, init }); n++;
    if (/health/.test(u) || (/projects/.test(u) && n < 3)) return { status: 503, ok: false, text: async () => '{"error":{"code":"busy","message":"Busy, try again."}}' };
    if (/fail/.test(u)) return { status: 400, ok: false, text: async () => '{"error":{"code":"weak_pin","message":"Too easy."}}' };
    return { status: 200, ok: true, text: async () => '{"data":[]}' };
  };
  const A = t.w.PVApi;
  calls.length = 0; n = 0;
  const r = await A.dash.projects();
  assert.strictEqual(JSON.stringify(r), '{"data":[]}');
  assert.strictEqual(calls.length, 3, "two retries");
  assert.strictEqual(calls[0].init.headers["x-pinveil-csrf"], undefined, "no CSRF header on GET");
  calls.length = 0; n = 0;
  await assert.rejects(A.dash.createProject("x"), (e) => e.status === 503 && e.code === "busy" && e.message === "Busy, try again.");
  assert.strictEqual(calls.length, 1, "a POST is sent once");
  assert.strictEqual(calls[0].init.headers["x-pinveil-csrf"], "1");
  await assert.rejects(A.request("POST", "/fail", { body: {} }), (e) => e.code === "weak_pin" && e.message === "Too easy.");
  t.w.fetch = async () => { throw new TypeError("offline"); };
  await assert.rejects(A.request("POST", "/x", { body: {} }), (e) => e.status === 0 && /Can't reach PinVeil/.test(e.message));
  t.close();
});

// ---------------- landing sandbox ----------------
test("sandbox: weak or malformed test PINs are caught before anything is sent", async () => {
  const t = load("index.html");
  for (const [pin, re] of [["", /Type a test PIN/], ["12", /4 to 8/], ["1234", /first PINs a thief tries/], ["7777", /first PINs/], ["1212", /Repeating/]]) {
    t.$("sbPin").value = pin;
    t.$("sbForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
    assert.match(t.$("sbPinErr").textContent, re, pin);
    assert.strictEqual(t.$("sbPin").getAttribute("aria-invalid"), "true");
  }
  assert.ok(!t.fake.state.calls.some((c) => c.route === "demo/enrol"), "nothing sent");
  t.close();
});

test("sandbox: when the server is resting (503) the page says so calmly and keeps working", async () => {
  const t = load("index.html", { fakeOpts: { demoDown: true } });
  t.$("sbPin").value = "4071";
  t.$("sbForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => !t.$("sbResting").classList.contains("hidden"), "resting state");
  assert.match(t.$("sbResting").textContent, /sandbox is resting/);
  assert.match(t.$("sbRestWhy").textContent, /Nothing you typed was kept/);
  t.$("sbRetryRest").click();
  assert.ok(!t.$("sbForm").classList.contains("hidden"));
  t.close();
});

test("sandbox, Shuffle: set a PIN, unlock through the server pad, the camera panel shows positions only, verify says match", async () => {
  const t = load("index.html");
  t.$("sbPin").value = "4071";
  t.$("sbForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await padReady(t.d, 0);
  assert.strictEqual(t.fake.state.accounts.get("demo").pin, "4071");
  const keys = [...t.d.querySelectorAll("#device .key[data-slot]")];
  assert.strictEqual(keys.length, 10);
  assert.ok(keys.every((k) => k.textContent === "" && /^Key in row \d, column \d$/.test(k.getAttribute("aria-label"))), "no digit is ever in the page");
  for (const dgt of "4071") await tapDigit(t, dgt);
  await until(() => !t.$("sbAnswer").classList.contains("hidden"), "verify answer");
  assert.strictEqual(t.$("sbVerdict").textContent, "Unlocked");
  assert.strictEqual(JSON.parse(t.$("sbJson").textContent).result, "match");
  assert.strictEqual(t.$("camPos").textContent.split(" · ").length, 4, "four positions recorded");
  assert.strictEqual(t.$("camHand").textContent, "10,000");
  assert.strictEqual(t.$("camScreen").textContent, "1", "shuffle alone: hand + screen gives the PIN away, and the page says so");
  const taps = t.fake.state.calls.filter((c) => c.route === "tap");
  assert.ok(taps.every((c) => Object.keys(c.body).sort().join() === "i,s,slot,t"), "a tap sends only session, token, position and step number");
  // a wrong PIN counts down
  t.$("sbStart").click();
  await padReady(t.d, 0);
  for (const dgt of "9999") await tapDigit(t, dgt);
  await until(() => t.$("sbVerdict").textContent === "Wrong PIN", "wrong PIN");
  assert.match(t.$("sbVerdictNote").textContent, /9 tries left/);
  t.close();
});

test("sandbox, Earphones: asks for earphones first, speaks a number each step, digit + number unlocks", async () => {
  const t = load("index.html");
  t.d.querySelector('#sbModes [data-mode="shift"]').click();
  assert.ok(!t.$("sbEars").classList.contains("hidden"));
  t.$("sbPin").value = "5820";
  t.$("sbForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => /earphones are in/.test(t.$("sbMsg").textContent), "earphones prompt");
  assert.ok(!t.fake.state.calls.some((c) => c.route === "sessions"), "no session before earphones");
  t.$("sbEarsOk").checked = true; t.$("sbEarsOk").dispatchEvent(new t.w.Event("change"));
  await padReady(t.d, 0);
  for (const dgt of "5820") await tapDigit(t, dgt);
  await until(() => t.$("sbVerdict").textContent === "Unlocked", "unlock");
  const ses = [...t.fake.state.sessions.values()].pop();
  assert.deepStrictEqual(t.w.spoken.slice(-4), ses.shifts.map(String), "one spoken number per step");
  assert.strictEqual(t.$("camScreen").textContent, "10,000", "offsets 0-9 (pen test F3): the camera learns nothing, said honestly");
  t.close();
});

test("sandbox, Phone Veil: QR code, match code, blank keys after confirming, unlock", async () => {
  const t = load("index.html");
  t.d.querySelector('#sbModes [data-mode="veil"]').click();
  t.$("sbPin").value = "3906";
  t.$("sbForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => t.d.querySelector("#device .qr svg"), "QR code");
  const ses = [...t.fake.state.sessions.values()].pop();
  t.fake.handle("POST", "/pinveil/api/v1/pair", {}, JSON.stringify({ s: ses.id, p: ses.pair.p }));   // the phone scans
  await until(() => t.d.querySelector("#device .sas"), "match code", 6000);
  assert.strictEqual(t.d.querySelector("#device .sas").textContent, ses.pair.sas);
  [...t.d.querySelectorAll("#device button")].find((b) => b.textContent === "Codes match").click();
  await until(() => t.d.querySelector("#device .key[data-slot]:not([disabled])"), "keys");
  assert.ok(!t.d.querySelector("#device img.digits"), "no picture of the keys on the big screen");
  assert.ok(t.d.querySelector("#device .face.veiled"));
  for (const dgt of "3906") await tapDigit(t, dgt);
  await until(() => t.$("sbVerdict").textContent === "Unlocked", "unlock");
  assert.strictEqual(t.$("camDigits").textContent, "none: the keys are blank");
  t.close();
});

// ---------------- dashboard ----------------
test("dashboard signed out: sign-in and sign-up forms; a business name is required; passkey sign-up posts only the credential", async () => {
  const t = load("dashboard/index.html", { passkeys: true });
  await until(() => !t.$("auth").classList.contains("hidden"), "auth view");
  assert.ok(t.$("app").classList.contains("hidden"));
  assert.ok(t.$("noPasskey").classList.contains("hidden"), "passkeys supported here");
  t.$("signupForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  assert.match(t.$("bizErr").textContent, /Give your business a name/);
  t.$("bizName").value = "Corner Gym";
  t.$("signupForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => !t.$("app").classList.contains("hidden"), "signed in");
  const reg = t.fake.state.calls.find((c) => c.route === "dash/register/options");
  assert.deepStrictEqual(reg.body, { name: "Corner Gym" });
  assert.ok(t.w.lastCreate.publicKey.challenge instanceof t.w.ArrayBuffer || t.w.lastCreate.publicKey.challenge.byteLength > 0, "challenge turned into bytes");
  const ver = t.fake.state.calls.find((c) => c.route === "dash/register/verify");
  assert.strictEqual(ver.body.response.id, "cred_new");
  assert.ok(t.fake.state.calls.filter((c) => c.method !== "GET").every((c) => c.headers["x-pinveil-csrf"] === "1"), "CSRF header on every change");
  t.close();
});

test("dashboard without passkey support says so plainly", async () => {
  const t = load("dashboard/index.html");
  await until(() => !t.$("auth").classList.contains("hidden"), "auth view");
  assert.ok(!t.$("noPasskey").classList.contains("hidden"));
  t.close();
});

test("dashboard: empty state, first project, keys shown once behind a 'stored it' tick, roll and revoke need a named confirm", async () => {
  const t = load("dashboard/index.html", { passkeys: true, fakeOpts: { signedIn: true } });
  await until(() => !t.$("empty").classList.contains("hidden"), "empty state");
  assert.match(t.$("empty").textContent, /Create your first project/);
  t.$("emptyForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  assert.match(t.$("projName0Err").textContent, /name/);
  t.$("projName0").value = "Front desk";
  t.$("emptyForm").dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => !t.$("v-keys").hidden, "keys view");
  assert.strictEqual(t.$("projSel").value, t.fake.state.projects[0].id);
  // create test keys -> secret dialog
  [...t.$("keysBox").querySelectorAll("button")].find((b) => b.textContent === "Create test keys").click();
  await until(() => t.$("dlgSecret").hasAttribute("open"), "secret dialog");
  const shown = [...t.$("secRows").querySelectorAll("input")].map((i) => i.value);
  assert.strictEqual(shown[0], t.fake.state.projects[0].keys.test, "the full secret, once");
  assert.ok(t.$("secDone").disabled, "Done waits for the tick");
  t.$("secOk").checked = true; t.$("secOk").dispatchEvent(new t.w.Event("change"));
  assert.ok(!t.$("secDone").disabled);
  t.$("secDone").click();
  assert.strictEqual(t.$("secRows").textContent, "", "the secret is wiped from the page");
  await until(() => /pv_secret_test_…/.test(t.$("keysBox").textContent), "hint only after");
  assert.ok(!t.$("keysBox").textContent.includes(t.fake.state.projects[0].keys.test), "the full key never shows again");
  // live keys, then revoke needs the project name typed
  [...t.$("keysBox").querySelectorAll("button")].find((b) => b.textContent === "Create live keys").click();
  await until(() => t.$("dlgSecret").hasAttribute("open"), "live secret");
  t.$("secOk").checked = true; t.$("secOk").dispatchEvent(new t.w.Event("change")); t.$("secDone").click();
  await until(() => t.$("keysBox").querySelectorAll("button.danger").length === 2, "two revoke buttons");
  t.$("keysBox").querySelectorAll("button.danger")[1].click();
  await until(() => t.$("dlgConfirm").hasAttribute("open"), "confirm");
  assert.match(t.$("cfText").textContent, /Front desk/);
  assert.ok(t.$("cfGo").disabled, "typed name needed for live keys");
  t.$("cfType").value = "Front desk"; t.$("cfType").dispatchEvent(new t.w.Event("input"));
  assert.ok(!t.$("cfGo").disabled);
  t.$("cfGo").click();
  await until(() => !t.fake.state.projects[0].keys.live, "live keys revoked");
  t.close();
});

test("dashboard settings: origin rules explained inline, optimistic add, webhook secret shown once, live webhooks marked as Starter", async () => {
  const fake = createFake({ signedIn: true });
  fake.handle("POST", "/pinveil/api/v1/dash/projects", { "x-pinveil-csrf": "1" }, '{"name":"Shop"}');
  const t = load("dashboard/index.html", { passkeys: true, fake, hash: "#settings" });
  await until(() => !t.$("v-settings").hidden && t.$("originList").children.length, "settings view");
  const tryOrigin = (v) => { t.$("originIn").value = v; t.$("originForm").dispatchEvent(new t.w.Event("submit", { cancelable: true })); return t.$("originErr").textContent; };
  assert.match(tryOrigin("http://localhost:3000"), /test keys already allow/);
  assert.match(tryOrigin("http://shop.example.com"), /Only https/);
  assert.match(tryOrigin("https://shop.example.com/pay"), /no path/);
  assert.match(tryOrigin("not a url"), /isn't a web address/);
  tryOrigin("https://shop.example.com");
  await until(() => t.$("originSaved").textContent === "Saved", "saved");
  assert.deepStrictEqual(fake.state.projects[0].origins, ["https://shop.example.com"]);
  assert.match(t.$("originList").textContent, /https:\/\/shop\.example\.com/);
  const forms = t.$("hooksBox").querySelectorAll("form");
  assert.match(forms[1].textContent, /Starter plan/);
  assert.ok(forms[1].querySelector("input").disabled, "live webhooks locked on Free");
  forms[0].querySelector("input").value = "https://hooks.example.com/pinveil";
  forms[0].dispatchEvent(new t.w.Event("submit", { cancelable: true }));
  await until(() => t.$("dlgSecret").hasAttribute("open"), "signing secret");
  assert.match(t.$("secRows").querySelector("input").value, /^pv_hook_/);
  t.close();
});

test("dashboard: a lost session sends you back to sign in with a reason", async () => {
  const fake = createFake({ signedIn: true });
  fake.handle("POST", "/pinveil/api/v1/dash/projects", { "x-pinveil-csrf": "1" }, '{"name":"Shop"}');
  const t = load("dashboard/index.html", { passkeys: true, fake, hash: "#events" });
  await until(() => !t.$("v-events").hidden && !t.$("evEmpty").classList.contains("hidden"), "events empty state");
  assert.match(t.$("evEmptyText").textContent, /No live events yet/);
  fake.state.signedIn = false;
  t.d.querySelector('#evMode [data-mode="test"]').click();
  await until(() => !t.$("auth").classList.contains("hidden"), "back to sign in");
  assert.match(t.$("authMsg").textContent, /signed out/);
  t.close();
});

// ---------------- status ----------------
test("status: working, failing and unreachable are each shown honestly", async () => {
  let t = load("status/index.html");
  await until(() => t.$("statusTitle").textContent !== "Checking…", "status");
  assert.strictEqual(t.$("statusTitle").textContent, "All systems working");
  assert.strictEqual(t.$("version").textContent, "2.1.0");
  assert.match(t.$("checks").textContent, /Answering · \d+ ms/);
  assert.match(t.$("checks").textContent, /Webhook delivery\s*Working/);
  await until(() => /No incidents/.test(t.$("incidents").textContent), "incident history");
  assert.match(t.$("sparkText").textContent, /1 of 1 checks/);
  t.close();
  t = load("status/index.html", { fakeOpts: { health: { status: 503, body: { ok: false, status: "down", version: "2.1.0", checks: { store: "ok", secret: "missing", webhooks: "missing" } } } } });
  await until(() => t.$("statusTitle").textContent !== "Checking…", "status");
  assert.strictEqual(t.$("statusTitle").textContent, "Not working right now");
  assert.match(t.$("checks").textContent, /Not set up/);
  t.close();
  t = load("status/index.html", { before: (w) => { w.fetch = async () => { throw new TypeError("offline"); }; } });
  await until(() => t.$("statusTitle").textContent !== "Checking…", "status");
  assert.strictEqual(t.$("statusTitle").textContent, "Unknown");
  assert.match(t.$("statusText").textContent, /won't guess/);
  t.close();
});

// ---------------- phone page ----------------
test("phone page: wipes the code from the address bar, shows the business and match code, then the layout; a reused code stops", async () => {
  const fake = createFake({ merchant: "Corner Gym" });
  fake.handle("POST", "/pinveil/api/v1/demo/enrol", {}, '{"pin":"4071"}');
  const key = [...fake.state.keys.keys()][0];
  const s = JSON.parse(fake.handle("POST", "/pinveil/api/v1/sessions", { authorization: "Bearer " + key }, '{"user":"demo","mode":"veil"}').body);
  const hash = s.pair_url.slice(s.pair_url.indexOf("#"));
  const t = load("phone.html", { fake, hash });
  assert.strictEqual(t.w.location.hash, "", "pair code removed from the address bar");
  await until(() => !t.$("vMatch").classList.contains("hidden"), "match view");
  assert.strictEqual(t.$("merchant").textContent, "Corner Gym");
  const ses = fake.state.sessions.get(s.session);
  assert.strictEqual(t.$("sas").textContent, ses.pair.sas);
  fake.handle("POST", "/pinveil/api/v1/confirm", {}, JSON.stringify({ s: s.session, t: s.token, match: true }));
  await until(() => !t.$("vKeys").classList.contains("hidden"), "layout view", 4000);
  assert.deepStrictEqual([...t.$("grid").querySelectorAll(".bigcell:not(.fn)")].map((c) => c.textContent).join(""), [0, 1, 2, 3, 4, 5, 6, 7, 8].map((i) => ses.lays[0][i]).join("") + ses.lays[0][9]);
  assert.match(t.d.body.textContent, /Don't show this screen to a camera/);
  t.close();
  const t2 = load("phone.html", { fake, hash });
  await until(() => !t2.$("vEnd").classList.contains("hidden"), "end view");
  assert.match(t2.$("endTitle").textContent, /already used/);
  t2.close();
});
