// PinVeil v2 /health: ok only with a store and a 32+ character secret, never shows the secret, no-store, and the API
// answers 503 without a secret. Split out of pinveil-v2-api.test.mjs (one job per file).
// node --test 00-hq/site/tests/pinveil-v2-health.test.mjs   (in-memory store, fake clock, no network)
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { _reset } from "../netlify/functions/_pinveil/v2.mjs";
import { SECRET, T0, call, makeEnv } from "./pinveil-v2-helpers.mjs";

beforeEach(() => _reset());

test("health: says ok only with a store and a 32+ character secret, and never shows the secret", async () => {
  const env = makeEnv();
  const ok = await call(env, "GET", "health");
  assert.equal(ok.status, 200);
  const { store_ms, ...rest } = ok.data; assert.ok(Number.isInteger(store_ms) && store_ms >= 0);
  assert.deepEqual(rest, { ok: true, status: "operational", version: "2.1.0", checked_at: new Date(T0).toISOString(), checks: { store: "ok", secret: "ok", webhooks: "ok" } });
  assert.ok(!ok.text.includes(SECRET));
  const none = await call(env, "GET", "health", { secret: null });
  assert.equal(none.status, 503); assert.equal(none.data.checks.secret, "missing");
  const short = await call(env, "GET", "health", { secret: "too-short" });
  assert.equal(short.data.checks.secret, "missing");
  const broken = await call({ ...env, store: { get: async () => { throw new Error("blobs down"); } } }, "GET", "health");
  assert.equal(broken.status, 503); assert.equal(broken.data.checks.store, "error"); assert.ok(!broken.text.includes("blobs down"));
  assert.equal((await call(env, "GET", "accounts", { secret: null })).status, 503);
  assert.equal(ok.headers.get("cache-control"), "no-store");
});
