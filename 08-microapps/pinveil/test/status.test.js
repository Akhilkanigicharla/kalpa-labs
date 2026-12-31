// The PinVeil status page in a simulated browser (jsdom) against the in-memory fake API: working, failing and
// unreachable are each shown honestly. Split out of site.test.js (one job per file).
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const { until, load } = require("./helpers.js");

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
