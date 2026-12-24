// Owner tools (ADMIN_TOKEN) and abuse reports from people who scanned a code.
import test from "node:test";
import assert from "node:assert/strict";
import { ADMIN, setup } from "./helpers.js";

const as = { Authorization: `Bearer ${ADMIN}` };

test("admin routes look like 404 without the exact token, and stay shut when no token is set", async () => {
  const { call } = setup();
  for (const h of [{}, { Authorization: "Bearer wrong" }, { Authorization: `Bearer ${ADMIN.slice(0, -1)}x` }, { Authorization: `Bearer ${ADMIN}x` }]) {
    assert.equal((await call("GET", "/api/admin/reports", { headers: h })).status, 404);
  }
  const shut = setup({ ADMIN_TOKEN: "short" });
  assert.equal((await shut.call("GET", "/api/admin/reports", { headers: { Authorization: "Bearer short" } })).status, 404);
  const none = setup({ ADMIN_TOKEN: undefined });
  assert.equal((await none.call("GET", "/api/admin/reports", { headers: { Authorization: "Bearer " } })).status, 404);
  assert.equal((await call("GET", "/api/admin/nothing", { headers: as })).status, 404);
});

test("reports: form and JSON, reason kept to a short list, rate limited per visitor", async () => {
  const { call, signup, code } = setup();
  const c = (await code(await signup(), { target: "example.com" })).json;
  const page = await call("GET", `/report?c=${c.slug}`, { headers: { "Accept-Language": "te" } });
  assert.match(await page.text(), /రిపోర్ట్ పంపండి/);
  const form = await call("POST", "/report", { body: new URLSearchParams({ c: c.slug, reason: "fraud" }) });
  assert.equal(form.status, 200);
  assert.match(await form.text(), /Thank you/);
  assert.equal((await call("POST", "/api/report", { body: { c: c.slug, reason: "<script>" } })).status, 201);
  assert.equal((await call("POST", "/api/report", { body: { c: "../../etc" } })).status, 400);
  const badForm = await call("POST", "/report", { body: new URLSearchParams({ c: "x" }) });
  assert.equal(badForm.status, 400);
  assert.match(badForm.headers.get("Content-Type"), /text\/html/, "a form gets a page back, not JSON");
  for (let i = 0; i < 10; i++) await call("POST", "/api/report", { ip: "198.51.100.7", body: { c: c.slug } });
  assert.equal((await call("POST", "/api/report", { ip: "198.51.100.7", body: { c: c.slug } })).status, 429);
  const list = await (await call("GET", "/api/admin/reports", { headers: as })).json();
  assert.ok(list.items.length >= 12);
  assert.deepEqual([...new Set(list.items.map((r) => r.reason))].sort(), ["fraud", "other"]);
  assert.equal(list.items[0].target, "https://example.com/");
});

test("switch a code off and on; it shows in history and the owner can't undo it", async () => {
  const { call, signup, code } = setup();
  const key = await signup();
  const c = (await code(key, { target: "example.com" })).json;
  const off = await call("POST", "/api/admin/off", { headers: as, body: { slug: c.slug, reason: "phishing report 23 Dec" } });
  assert.deepEqual(await off.json(), { slug: c.slug, disabled: true });
  assert.equal((await call("GET", `/${c.slug}`)).status, 410);
  assert.equal((await call("PATCH", `/api/codes/${c.id}`, { key, body: { label: "x" } })).status, 423);
  await call("POST", "/api/admin/off", { headers: as, body: { slug: c.slug, off: false } });
  assert.equal((await call("GET", `/${c.slug}`)).status, 302);
  const h = await (await call("GET", `/api/codes/${c.id}/history`, { key })).json();
  assert.deepEqual(h.items.map((e) => e.kind).sort(), ["created", "disabled", "enabled"]);
  assert.equal((await call("POST", "/api/admin/off", { headers: as, body: { slug: "nonexist" } })).status, 404);
});

test("targets pages through live codes; flag marks matches for a human look", async () => {
  const { call, signup, code, makePro } = setup();
  const key = await signup();
  await makePro(key);
  const made = [];
  for (let i = 0; i < 5; i++) made.push((await code(key, { target: `site${i}.example.com` })).json);
  const p1 = await (await call("GET", "/api/admin/targets", { headers: as })).json();
  assert.equal(p1.items.length, 5);
  const p2 = await (await call("GET", `/api/admin/targets?after=${p1.next}`, { headers: as })).json();
  assert.equal(p2.items.length, 0);
  assert.equal(p2.next, null);
  const f = await (await call("POST", "/api/admin/flag", { headers: as, body: { slugs: [made[1].slug, "nope123"] } })).json();
  assert.equal(f.flagged, 1);
  assert.equal((await call("GET", `/${made[1].slug}`)).status, 200, "flagged code shows the check page");
  assert.equal((await call("POST", "/api/admin/flag", { headers: as, body: { slugs: "x" } })).status, 400);
});

test("the daily clean-up removes old rate-limit rows", async () => {
  const { db, worker, env } = setup();
  db.raw.prepare("INSERT INTO rate (bucket, n, until) VALUES ('old', 1, 1), ('new', 1, ?)").run(Date.now() + 60_000);
  await worker.scheduled({}, env);
  assert.deepEqual(db.raw.prepare("SELECT bucket FROM rate").all().map((r) => r.bucket), ["new"]);
});
