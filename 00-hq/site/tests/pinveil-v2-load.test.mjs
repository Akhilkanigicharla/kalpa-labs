// Load and race test (ENG 35 race conditions, 64 load testing, normal-user break "10,000 at once"), in process against
// the real handler and the in-memory Blobs fake with ETag compare-and-swap: 40 customers enter their PINs at the same
// time on one project (spread over IPs, as kiosks in many shops would be), every result is right, the month's count
// matches exactly (no lost updates), and the time per full entry stays well under the 3-minute session limit.
// The live limits (60 sessions a minute per project, 240 requests a minute per IP) are tested in pinveil-v2-api.
import test from "node:test";
import assert from "node:assert/strict";
import { makeEnv, seedProject, setPin, startSession, enterPin, verify, freshIp } from "./pinveil-v2-helpers.mjs";

test("40 PIN entries at once on one project: all right, usage counted exactly, p95 reported", async () => {
  const env = makeEnv(), p = await seedProject(env, { mode: "test" });
  const PINS = ["4821", "3906", "5820", "7193", "2648", "9371", "6054", "1739"];   // none on the common-PIN blocklist
  const N = 40, users = Array.from({ length: N }, (_, i) => ["cust_" + i, PINS[i % PINS.length]]);
  for (const [u, pin] of users) assert.equal((await setPin({ ...env, ip: freshIp() }, p, u, pin)).status, 200);
  const times = [];
  const results = await Promise.all(users.map(async ([u, pin], i) => {
    const e = { ...env, ip: freshIp() }, t0 = performance.now();
    const real = pin;
    const s = (await startSession(e, p, u, i % 2 ? "shift" : "shuffle")).data;
    await enterPin(e, s, i % 5 === 0 ? "0007" : real);
    const r = (await verify(e, p, s.session)).data;
    times.push(performance.now() - t0);
    return [i, r.result];
  }));
  for (const [i, result] of results) assert.equal(result, i % 5 === 0 ? "no_match" : "match", "customer " + i);
  const m = new Date(env.now).toISOString().slice(0, 7), use = await env.store.get(`use/${p.pid}/${m}`, { type: "json" });
  assert.equal(use.test, N, "every finished entry counted once, none lost to a race");
  times.sort((a, b) => a - b);
  const p95 = times[Math.floor(times.length * 0.95) - 1];
  console.log(`# ${N} concurrent entries: p50 ${Math.round(times[N >> 1])} ms, p95 ${Math.round(p95)} ms (in process, fake clock: server work only, no network)`);
  assert.ok(p95 < 30_000, "p95 " + p95);
});
