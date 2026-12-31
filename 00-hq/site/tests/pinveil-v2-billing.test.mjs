// PinVeil paid plans through the Kalpa app checkout: POST /dash/billing/redeem takes the signed unlock the checkout left in
// the browser and upgrades the signed-in owner. Covers: a real signature from the app checkout's own unlockSig() checked by
// its checkUnlock(), forged signatures, other products' unlocks, refunds, expired periods, one payment = one account,
// no downgrade or shortening, the plan falling back to Free after plan_until, and checkout switched off (503).
import test from "node:test";
import assert from "node:assert/strict";
import { env0, signUp, dash } from "./pinveil-v2-dash-helpers.mjs";
import { T0 } from "./pinveil-v2-helpers.mjs";
import { planId, planOf } from "../netlify/functions/_pinveil/usage.mjs";
import { unlockSig, checkUnlock } from "../netlify/functions/_apps/pay-core.mjs";

const KEY = "k".repeat(40), DAY = 86_400_000;
const real = (env) => async (unlock, ip) => {
  const req = new Request("https://local/apps/api/unlock", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ unlock }) });
  const res = await checkUnlock(req, { env: { APP_UNLOCK_SECRET: KEY, ...env }, ip, now: T0, store: null, fetchImpl: async () => { throw new Error("no network in tests"); } });
  return { status: res.status, body: await res.json() };
};
const signed = (item, pid, exp) => { const u = { item, pid, exp }; u.sig = unlockSig(u, KEY); return u; };
const redeem = (env, j, unlock) => dash(env, j, "POST", "billing/redeem", { body: { unlock } });

test("billing: a real signed Starter unlock upgrades the account until its end date; /plan and /me show it", async () => {
  const env = env0(); env.deps.checkUnlock = real();
  const { j } = await signUp(env);
  const r = await redeem(env, j, signed("pinveil-starter", "pay_ABCDEF123456", T0 + 30 * DAY));
  assert.equal(r.status, 200, JSON.stringify(r.data));
  assert.equal(r.data.plan, "starter"); assert.equal(r.data.changed, true);
  assert.equal(r.data.plan_until, new Date(T0 + 30 * DAY).toISOString());
  const p = await dash(env, j, "GET", "plan");
  assert.equal(p.data.plan, "starter"); assert.equal(p.data.webhooks, true); assert.equal(p.data.monthly, 50000);
  assert.equal(p.data.plan_until, new Date(T0 + 30 * DAY).toISOString());
  const me = await dash(env, j, "GET", "me");
  assert.equal(me.data.plan, "starter");
  const audit = await dash(env, j, "GET", "audit");
  assert.ok(audit.data.data.some((a) => a.action === "plan_started" && a.plan === "starter"), "audit line");
});

test("billing: forged signature, another product's unlock, a lifetime-shaped unlock and junk are refused; the plan stays Free", async () => {
  const env = env0(); env.deps.checkUnlock = real();
  const { j } = await signUp(env);
  const forged = { ...signed("pinveil-pro", "pay_ABCDEF123456", T0 + 30 * DAY), sig: "0".repeat(64) };
  assert.equal((await redeem(env, j, forged)).status, 400);
  assert.equal((await redeem(env, j, signed("photo", "pay_ABCDEF123456", T0 + 30 * DAY))).data.error.code, "invalid_unlock");
  assert.equal((await redeem(env, j, signed("pinveil-pro", "pay_ABCDEF123456", 0))).status, 400);
  assert.equal((await redeem(env, j, "x".repeat(2000))).status, 413);
  assert.equal((await dash(env, j, "POST", "billing/redeem", { body: { unlock: null } })).status, 400);
  assert.equal((await dash(env, j, "GET", "plan")).data.plan, "free");
});

test("billing: one payment upgrades one account only; the same owner may redeem it again", async () => {
  const env = env0(); env.deps.checkUnlock = real();
  const a = await signUp(env, "Shop A"), b = await signUp(env, "Shop B");
  const u = signed("pinveil-pro", "pay_ONEPAY000001", T0 + 30 * DAY);
  assert.equal((await redeem(env, a.j, u)).status, 200);
  assert.equal((await redeem(env, a.j, u)).data.changed, false, "second redeem by the same owner is harmless");
  const other = await redeem(env, b.j, u);
  assert.equal(other.status, 409); assert.equal(other.data.error.code, "unlock_used");
  assert.equal((await dash(env, b.j, "GET", "plan")).data.plan, "free");
});

test("billing: refunded and expired payments say so; checkout off answers 503 and nothing changes", async () => {
  const env = env0();
  const { j } = await signUp(env);
  const u = { item: "pinveil-starter", pid: "pay_ABCDEF123456", exp: T0 + DAY, sig: "a".repeat(64) };
  env.deps.checkUnlock = async () => ({ status: 200, body: { ok: false, refunded: true } });
  assert.equal((await redeem(env, j, u)).data.error.code, "unlock_refunded");
  env.deps.checkUnlock = async () => ({ status: 200, body: { ok: false, expired: true } });
  assert.equal((await redeem(env, j, u)).data.error.code, "unlock_expired");
  env.deps.checkUnlock = async () => ({ status: 503, body: { ok: false } });
  const off = await redeem(env, j, u);
  assert.equal(off.status, 503); assert.match(off.data.error.message, /Nothing was charged/);
  env.deps.checkUnlock = async () => ({ status: 429, body: {} });
  assert.equal((await redeem(env, j, u)).status, 429);
  assert.equal((await dash(env, j, "GET", "plan")).data.plan, "free");
});

test("billing: Pro then a Starter payment never downgrades; a later Pro extends; after plan_until the account reads Free", async () => {
  const env = env0();
  const { j } = await signUp(env);
  const ok = (exp) => async () => ({ status: 200, body: { ok: true, exp } });
  env.deps.checkUnlock = ok(T0 + 30 * DAY);
  assert.equal((await redeem(env, j, { item: "pinveil-pro", pid: "pay_PRO0000000001", exp: 1, sig: "a".repeat(64) })).data.plan, "pro");
  env.deps.checkUnlock = ok(T0 + 60 * DAY);
  const s = await redeem(env, j, { item: "pinveil-starter", pid: "pay_STARTER00001", exp: 1, sig: "a".repeat(64) });
  assert.equal(s.data.plan, "pro"); assert.equal(s.data.changed, false);
  env.deps.checkUnlock = ok(T0 + 365 * DAY);
  const y = await redeem(env, j, { item: "pinveil-pro", pid: "pay_PROYEAR00001", exp: 1, sig: "a".repeat(64) });
  assert.equal(y.data.changed, true); assert.equal(y.data.plan_until, new Date(T0 + 365 * DAY).toISOString());
  const owner = { plan: "pro", plan_until: T0 + 365 * DAY };
  assert.equal(planId(owner, T0 + 365 * DAY - 1), "pro");
  assert.equal(planId(owner, T0 + 365 * DAY), "free", "ends exactly at plan_until");
  assert.equal(planOf(owner, T0 + 366 * DAY).webhooks, false);
  assert.equal(planId({ plan: "pro" }, T0 + 9999 * DAY), "pro", "an operator-set plan with no end date stays");
});
