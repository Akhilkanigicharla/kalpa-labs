// Pro claim: the Worker asks the shared checkout whether the signed unlock is real, then ties one payment to one account.
import test from "node:test";
import assert from "node:assert/strict";
import { setup } from "./helpers.js";
import { claim } from "../src/pro.js";

const unlock = (over = {}) => ({ item: "qr-pro", pid: "pay_ABC123xyz", exp: Date.now() + 30 * 86_400_000, sig: "a".repeat(64), ...over });
const answer = (body, status = 200) => async () => new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

async function withFetch(fn, impl) {
  const orig = globalThis.fetch;
  globalThis.fetch = impl;
  try { return await fn(); } finally { globalThis.fetch = orig; }
}

test("a real, running unlock turns Pro on; the checkout gets {unlock:{...}} at UNLOCK_URL", async () => {
  const { signup, call, env } = setup();
  const key = await signup();
  const sent = [];
  const u = unlock();
  const r = await withFetch(() => call("POST", "/api/pro/claim", { key, body: u }), async (url, init) => {
    sent.push({ url, body: JSON.parse(init.body) });
    return new Response(JSON.stringify({ ok: true, item: "qr-pro", exp: u.exp }));
  });
  assert.equal(r.status, 200);
  const j = await r.json();
  assert.equal(j.pro, true);
  assert.equal(j.pro_until, u.exp);
  assert.equal(sent[0].url, env.UNLOCK_URL);
  assert.deepEqual(sent[0].body, { unlock: u });
  const me = await (await call("GET", "/api/me", { key })).json();
  assert.equal(me.pro, true);
});

test("claiming the same payment again on the same account is fine; on another account it is refused", async () => {
  const { signup, db, accountId } = setup();
  const a = await signup();
  const b = await signup();
  const acctA = { id: await accountId(a), pro_until: 0 };
  const acctB = { id: await accountId(b), pro_until: 0 };
  const ok = { fetchImpl: answer({ ok: true, item: "qr-pro" }) };
  assert.equal((await claim(db, { PRO_ITEM: "qr-pro", UNLOCK_URL: "x" }, acctA, unlock(), ok)).pro, true);
  assert.equal((await claim(db, { PRO_ITEM: "qr-pro", UNLOCK_URL: "x" }, acctA, unlock(), ok)).pro, true);
  await assert.rejects(claim(db, { PRO_ITEM: "qr-pro", UNLOCK_URL: "x" }, acctB, unlock(), ok), (e) => e.status === 409 && e.code === "used_elsewhere");
  assert.equal(db.row("SELECT COUNT(*) AS n FROM passes").n, 1);
});

test("lifetime (exp 0) never ends; a shorter pass never cuts a longer one", async () => {
  const { signup, db, accountId } = setup();
  const key = await signup();
  const acct = { id: await accountId(key), pro_until: 0 };
  const env = { PRO_ITEM: "qr-pro", UNLOCK_URL: "x" };
  await claim(db, env, acct, unlock({ exp: 0 }), { fetchImpl: answer({ ok: true, item: "qr-pro" }) });
  const life = db.row("SELECT pro_until FROM accounts").pro_until;
  assert.ok(life > Date.now() + 1e12);
  await claim(db, env, acct, unlock({ pid: "pay_second01" }), { fetchImpl: answer({ ok: true, item: "qr-pro" }) });
  assert.equal(db.row("SELECT pro_until FROM accounts").pro_until, life);
});

test("refusals: expired 410, not paid / refunded / wrong item 402, made-up shape 400, checkout down 503", async () => {
  const { signup, db, accountId } = setup();
  const acct = { id: await accountId(await signup()), pro_until: 0 };
  const env = { PRO_ITEM: "qr-pro", UNLOCK_URL: "x" };
  const code = async (body, impl) => claim(db, env, acct, body, { fetchImpl: impl }).then(() => 200, (e) => `${e.status} ${e.code}`);
  assert.equal(await code(unlock(), answer({ ok: false, expired: true })), "410 pass_ended");
  assert.equal(await code(unlock(), answer({ ok: false })), "402 not_paid");
  assert.equal(await code(unlock(), answer({ ok: false, refunded: true })), "402 not_paid");
  assert.equal(await code(unlock(), answer({ ok: true, item: "photo" })), "402 not_paid");
  assert.equal(await code(unlock(), answer({ error: "Unlocks are not switched on yet." }, 503)), "402 not_paid");
  assert.equal(await code(unlock(), async () => new Response("<html>oops")), "402 not_paid");
  for (const bad of [unlock({ item: "photo" }), unlock({ pid: "x" }), unlock({ pid: "pay_<script>" }), unlock({ exp: -1 }), unlock({ exp: "soon" }), unlock({ sig: "zz" })]) {
    assert.equal(await code(bad, answer({ ok: true, item: "qr-pro" })), "400 bad_unlock");
  }
  assert.equal(await code(unlock(), async () => { throw new DOMException("timed out", "TimeoutError"); }), "503 check_down");
  assert.equal(await code(unlock(), async () => { throw new TypeError("fetch failed"); }), "503 check_down");
  assert.equal(db.row("SELECT pro_until FROM accounts").pro_until, 0, "nothing turned on");
});

test("the checkout call has a time limit", async () => {
  const { signup, db, accountId } = setup();
  const acct = { id: await accountId(await signup()), pro_until: 0 };
  let signal;
  await claim(db, { PRO_ITEM: "qr-pro", UNLOCK_URL: "x" }, acct, unlock(), { fetchImpl: async (_u, init) => { signal = init.signal; return new Response("{}"); } }).catch(() => {});
  assert.ok(signal instanceof AbortSignal);
});
