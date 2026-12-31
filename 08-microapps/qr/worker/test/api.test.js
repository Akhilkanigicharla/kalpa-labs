// Accounts, keys, rate limits, CORS, security headers, the 500 path and odd requests.
import test from "node:test";
import assert from "node:assert/strict";
import { APP, setup } from "./helpers.js";

test("health answers without a key", async () => {
  const { call } = setup();
  const r = await call("GET", "/api/health");
  assert.equal(r.status, 200);
  assert.deepEqual(await r.json(), { ok: true });
});

test("a new account key is shown once, stored only as a hash, and works", async () => {
  const { call, db } = setup();
  const r = await call("POST", "/api/accounts");
  assert.equal(r.status, 201);
  const j = await r.json();
  assert.match(j.key, /^kq_[A-Za-z0-9]{32}$/);
  assert.match(j.note, /can't see or reset/);
  const row = db.row("SELECT * FROM accounts");
  assert.notEqual(row.key_hash, j.key);
  assert.ok(!JSON.stringify(row).includes(j.key.slice(3)), "the key itself is not stored");
  const me = await call("GET", "/api/me", { key: j.key });
  assert.equal(me.status, 200);
  const m = await me.json();
  assert.equal(m.pro, false);
  assert.equal(m.free_codes, 3);
});

test("missing, malformed and wrong keys get a plain 401", async () => {
  const { call } = setup();
  assert.equal((await (await call("GET", "/api/me")).json()).error, "no_key");
  assert.equal((await (await call("GET", "/api/me", { headers: { Authorization: "Bearer kq_short" } })).json()).error, "no_key");
  assert.equal((await (await call("GET", "/api/me", { headers: { Authorization: "Basic abc" } })).json()).error, "no_key");
  const wrong = await call("GET", "/api/me", { key: `kq_${"A".repeat(32)}` });
  assert.equal(wrong.status, 401);
  assert.equal((await wrong.json()).error, "bad_key");
});

test("sign-ups are limited to 5 an hour from one address", async () => {
  const { call } = setup();
  for (let i = 0; i < 5; i++) assert.equal((await call("POST", "/api/accounts", { ip: "203.0.113.9" })).status, 201);
  const r = await call("POST", "/api/accounts", { ip: "203.0.113.9" });
  assert.equal(r.status, 429);
  assert.ok(Number(r.headers.get("Retry-After")) > 0);
  assert.equal((await r.json()).error, "slow_down");
  assert.equal((await call("POST", "/api/accounts", { ip: "203.0.113.10" })).status, 201, "another visitor is fine");
});

test("reads are limited per account (600 an hour)", async () => {
  const { call, signup } = setup();
  const key = await signup();
  let last;
  for (let i = 0; i < 601; i++) last = await call("GET", "/api/me", { key });
  assert.equal(last.status, 429);
});

test("deleting the account removes codes, scans, history and passes; the key stops working", async () => {
  const { call, signup, code, db, accountId } = setup();
  const key = await signup();
  const id = await accountId(key);
  const c = (await code(key, { target: "example.com" })).json;
  db.raw.prepare("INSERT INTO scans (code_id, day, country, device, n) VALUES (?, '2026-12-01', 'IN', 'mobile', 4)").run(c.id);
  db.raw.prepare("INSERT INTO passes (pid, account_id, item, exp, claimed_at) VALUES ('pay_abc123', ?, 'qr-pro', 0, 1)").run(id);
  const r = await call("DELETE", "/api/me", { key });
  assert.equal(r.status, 200);
  for (const t of ["accounts", "codes", "scans", "passes", "events"]) assert.equal(db.row(`SELECT COUNT(*) AS n FROM ${t}`).n, 0, t);
  assert.equal(db.row("SELECT slug FROM retired").slug, c.slug, "the short name is retired, not freed");
  assert.equal((await call("GET", "/api/me", { key })).status, 401);
  assert.equal((await call("GET", `/${c.slug}`)).status, 404);
});

test("CORS headers only for the Kalpa app's own origin", async () => {
  const { call } = setup();
  const ok = await call("GET", "/api/health", { headers: { Origin: APP } });
  assert.equal(ok.headers.get("Access-Control-Allow-Origin"), APP);
  assert.equal(ok.headers.get("Vary"), "Origin");
  const evil = await call("GET", "/api/health", { headers: { Origin: "https://evil.example" } });
  assert.equal(evil.headers.get("Access-Control-Allow-Origin"), null);
  const pre = await call("OPTIONS", "/api/codes", { headers: { Origin: APP, "Access-Control-Request-Method": "POST" } });
  assert.equal(pre.status, 204);
  assert.match(pre.headers.get("Access-Control-Allow-Headers"), /Authorization/);
  const preEvil = await call("OPTIONS", "/api/codes", { headers: { Origin: "https://evil.example" } });
  assert.equal(preEvil.headers.get("Access-Control-Allow-Origin"), null);
  const err = await call("GET", "/api/me", { headers: { Origin: APP } });
  assert.equal(err.status, 401);
  assert.equal(err.headers.get("Access-Control-Allow-Origin"), APP, "errors still readable by the app");
});

test("security headers on API answers, pages, redirects and robots.txt", async () => {
  const { call, signup, code } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com" })).json;
  const answers = [await call("GET", "/api/health"), await call("GET", "/nope-nope"), await call("GET", `/${c.slug}`), await call("GET", "/robots.txt"), await call("GET", "/report?c=abc")];
  for (const r of answers) {
    assert.match(r.headers.get("Strict-Transport-Security") || "", /max-age=63072000/, r.url);
    assert.equal(r.headers.get("X-Content-Type-Options"), "nosniff");
    assert.equal(r.headers.get("X-Frame-Options"), "DENY");
    assert.equal(r.headers.get("Referrer-Policy"), "no-referrer");
  }
  assert.match(answers[0].headers.get("Content-Security-Policy"), /default-src 'none'/);
  assert.match(answers[1].headers.get("Content-Security-Policy"), /frame-ancestors 'none'/);
  assert.equal(answers[0].headers.get("Cache-Control"), "no-store");
  assert.equal(answers[2].headers.get("Cache-Control"), "private, no-store", "a re-point works on the very next scan");
  assert.match(await answers[3].text(), /Disallow: \//);
});

test("bodies: wrong type 415, bad JSON 400, arrays 400, too big 413, prototype keys ignored", async () => {
  const { call, signup } = setup();
  const key = await signup();
  assert.equal((await call("POST", "/api/codes", { key, body: "target=x", headers: { "Content-Type": "application/x-www-form-urlencoded" } })).status, 415);
  assert.equal((await call("POST", "/api/codes", { key, body: "{oops" })).status, 400);
  assert.equal((await call("POST", "/api/codes", { key, body: "[]" })).status, 400);
  assert.equal((await call("POST", "/api/codes", { key, body: "null" })).status, 400);
  assert.equal((await call("POST", "/api/codes", { key, body: { target: "x".repeat(20_000) } })).status, 413);
  const r = await call("POST", "/api/codes", { key, body: '{"target":"example.com","__proto__":{"admin":true},"constructor":{"x":1}}' });
  assert.equal(r.status, 201);
  assert.equal({}.admin, undefined, "no prototype pollution");
});

test("unknown API routes are 404, unknown short names show a friendly page, / goes to the app", async () => {
  const { call, signup } = setup();
  const key = await signup();
  assert.equal((await call("GET", "/api/nothing", { key })).status, 404);
  assert.equal((await call("PUT", "/api/codes", { key })).status, 404);
  const nf = await call("GET", "/Zz9Zz9Z", { headers: { "Accept-Language": "te-IN,te;q=0.9" } });
  assert.equal(nf.status, 404);
  assert.match(await nf.text(), /ఈ కోడ్ లేదు/);
  const root = await call("GET", "/");
  assert.equal(root.status, 302);
  assert.equal(root.headers.get("Location"), `${APP}/qr/`);
  assert.equal((await call("GET", "/a/b/c")).status, 404);
});

test("a database failure gives a calm 500 that leaks nothing", async () => {
  const { call, signup, db } = setup();
  const key = await signup();
  const logs = [];
  const orig = console.log;
  console.log = (s) => logs.push(s);
  try {
    db.fail = new Error("D1_ERROR: no such table: secret_internal_table at /srv/worker.js:12");
    const r = await call("GET", "/api/me", { key, headers: { Origin: APP } });
    assert.equal(r.status, 500);
    const text = await r.text();
    assert.ok(!/secret_internal|D1_ERROR|worker\.js|stack/i.test(text), text);
    assert.match(text, /Your codes still work/);
    assert.equal(r.headers.get("Access-Control-Allow-Origin"), APP);
  } finally { console.log = orig; }
  assert.ok(logs.some((l) => l.includes('"evt":"error"')), "the real error goes to the log");
});

test("wrong keys from one address are slowed down after 30 an hour", async () => {
  const { call } = setup();
  let last;
  for (let i = 0; i < 31; i++) last = await call("GET", "/api/me", { ip: "192.0.2.50", key: `kq_${String(i).padStart(32, "B")}` });
  assert.equal(last.status, 429);
});
