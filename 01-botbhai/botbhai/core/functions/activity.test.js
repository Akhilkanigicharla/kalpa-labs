// A136 activity feed: agent keys, asks, owner OK/No, "done" only after OK, isolation between salons, hostile input.
// Run: NO_DELAY=1 node core/functions/activity.test.js
const assert = require("assert");
const C1 = "aaaaaaaa-0000-4000-8000-000000000001", C2 = "aaaaaaaa-0000-4000-8000-000000000002", C3 = "aaaaaaaa-0000-4000-8000-000000000003";
const KEY = "11111111-2222-3333-4444-555555555555", KEY2 = "66666666-7777-8888-9999-000000000000", KEY3 = "77777777-7777-8888-9999-000000000000";
const { store } = require("./_fake.js")({
  clients: [{ id: C1, name: "Glow", dashboard_token: KEY, active: true, config: {} }, { id: C2, name: "Shine", dashboard_token: KEY2, active: true, config: {} },
            { id: C3, name: "Paused", dashboard_token: KEY3, active: false, config: {} }],
});
process.env.BILLING_ADMIN_KEY = "admin-key-0123456789-0123456789-0123456789";
const F = require("./activity.js");
let ipn = 0;
const call = (method, body, auth, q) => F.handler({ httpMethod: method, queryStringParameters: q, headers: Object.assign({ "x-nf-client-connection-ip": "9.9.9." + (ipn++ % 250) }, auth ? { authorization: auth } : {}),
  body: body == null ? undefined : typeof body === "string" ? body : JSON.stringify(body) });
const out = async (p) => { const r = await p; return Object.assign({ _s: r.statusCode }, JSON.parse(r.body)); };
const ADMIN = "Bearer " + process.env.BILLING_ADMIN_KEY, OWNER = "Bearer " + KEY, OWNER2 = "Bearer " + KEY2;

(async () => {
  // ---------- keys: admin only, shown once, stored as hash
  assert.strictEqual((await out(call("POST", { action: "agent_key", client_id: C1, agent: "social" }, OWNER)))._s, 403); // a dashboard key is not an admin
  assert.strictEqual((await out(call("POST", { action: "agent_key", client_id: C1, agent: "social" })))._s, 401);
  for (const bad of [{ client_id: "c1", agent: "social" }, { client_id: C1, agent: "Social Team" }, { client_id: C1, agent: "x" }, { client_id: C1, agent: "a".repeat(40) }])
    assert.strictEqual((await out(call("POST", Object.assign({ action: "agent_key" }, bad), ADMIN)))._s, 400, JSON.stringify(bad));
  assert.strictEqual((await out(call("POST", { action: "agent_key", client_id: "aaaaaaaa-0000-4000-8000-00000000000f", agent: "social" }, ADMIN)))._s, 404);
  const k1 = await out(call("POST", { action: "agent_key", client_id: C1, agent: "social" }, ADMIN));
  const k2 = await out(call("POST", { action: "agent_key", client_id: C2, agent: "social" }, ADMIN));
  const kg = await out(call("POST", { action: "agent_key", client_id: C1, agent: "growth" }, ADMIN));
  const k3 = await out(call("POST", { action: "agent_key", client_id: C3, agent: "social" }, ADMIN));
  assert.ok(/^kla_[0-9a-f]{40}$/.test(k1.key) && k1.key !== k2.key);
  assert.ok(!JSON.stringify(store.agent_keys).includes(k1.key) && store.agent_keys.every((r) => /^[0-9a-f]{64}$/.test(r.key_hash)));
  assert.ok(store.audit_log.some((r) => r.action === "agent_key_new" && r.detail.agent === "social"));
  console.log("  ✓ agent keys: Kalpa admin only, one per agent per salon, kept as SHA-256, audited");

  const AG = "Agent " + k1.key, AG2 = "Agent " + k2.key, AGG = "Agent " + kg.key;
  // ---------- agent input rules
  assert.strictEqual((await out(call("POST", { action: "log", title: "x" }, "Agent kla_" + "0".repeat(40))))._s, 401);
  assert.strictEqual((await out(call("POST", { action: "log", title: "x" }, "Agent " + k3.key)))._s, 401); // paused salon → its agents are paused
  assert.strictEqual((await out(call("GET", null, AG)))._s, 401);
  assert.strictEqual((await out(call("POST", "{oops", AG)))._s, 400);
  assert.strictEqual((await out(call("POST", "[]", AG)))._s, 400);
  assert.strictEqual((await out(call("POST", "x".repeat(5000), AG)))._s, 413);
  assert.strictEqual((await out(call("POST", { action: "ask", title: "Post?" }, AG)))._s, 400); // ask needs a ref
  assert.strictEqual((await out(call("POST", { action: "ask", title: "Post?", ref: "../../x" }, AG)))._s, 400);
  assert.strictEqual((await out(call("POST", { action: "ask", title: "   ", ref: "r1" }, AG)))._s, 400);
  assert.strictEqual((await out(call("POST", { action: "log", title: 5 }, AG)))._s, 400);
  assert.strictEqual((await out(call("POST", { action: "rm -rf" }, AG)))._s, 400);
  console.log("  ✓ agents: bad key / paused salon 401; bad JSON, size, ref, empty title, unknown action refused");

  // ---------- a Social Team draft becomes a card; hostile text is cleaned, never executed
  const hostile = "<img src=x onerror=alert(1)>‮evil\u0000 💄 " + "తెలుగు ".repeat(40);
  const a1 = await out(call("POST", { action: "ask", ref: "social:2026-12-14:W1-carousel", title: hostile, body: "Line 1\r\n\n\n\nLine 2\u0007" }, AG));
  assert.strictEqual(a1._s, 200); assert.strictEqual(a1.status, "pending");
  const row = store.client_activity.find((r) => r.id === a1.id);
  assert.ok(row.title.length <= 140 && !/[\u0000‮]/.test(row.title) && row.title.includes("💄") && row.body === "Line 1\n\nLine 2");
  const again = await out(call("POST", { action: "ask", ref: "social:2026-12-14:W1-carousel", title: "changed" }, AG));
  assert.strictEqual(again.id, a1.id); assert.ok(again.again);
  assert.strictEqual(store.client_activity.length, 1);
  const a2 = await out(call("POST", { action: "ask", ref: "social:2026-12-14:W2-reel", title: "Post Fri 7:30 PM · reel" }, AG));
  await out(call("POST", { action: "log", title: "Sent 4 follow-ups" }, AGG));
  await out(call("POST", { action: "ask", ref: "social:2026-12-14:W1-carousel", title: "Shine's own draft" }, AG2));
  console.log("  ✓ ask: one card per ref (retries never duplicate), control/bidi chars stripped, emoji + Telugu kept, 140-char cap");

  // ---------- "done" before the owner's OK is refused: nothing can be posted unapproved
  assert.strictEqual((await out(call("POST", { action: "done", ref: "social:2026-12-14:W1-carousel", ok: true }, AG)))._s, 409);
  assert.strictEqual(row.status, "pending");
  let st = await out(call("POST", { action: "status", refs: ["social:2026-12-14:W1-carousel", "social:2026-12-14:W2-reel", "nope"] }, AG));
  assert.deepStrictEqual(st.statuses, { "social:2026-12-14:W1-carousel": "pending", "social:2026-12-14:W2-reel": "pending" });
  assert.strictEqual((await out(call("POST", { action: "status", refs: Array(101).fill("a") }, AG)))._s, 400);

  // ---------- owner feed: own salon only, newest first, pending count
  let feed = await out(call("GET", null, OWNER));
  assert.strictEqual(feed._s, 200); assert.strictEqual(feed.items.length, 3); assert.strictEqual(feed.pending, 2);
  assert.ok(feed.items.every((i) => !("client_id" in i)) && !JSON.stringify(feed).includes("Shine's own draft"));
  const f2 = await out(call("GET", null, OWNER2)); assert.strictEqual(f2.items.length, 1);
  assert.strictEqual((await out(call("GET", null, "Bearer " + KEY3)))._s, 401);
  assert.strictEqual((await out(call("GET", null, OWNER, { before: "'; drop table" })))._s, 400);
  console.log("  ✓ owner feed: only their salon, no client ids, pending count, paused salon refused, bad cursor refused");

  // ---------- owner decides: once; other salons can't decide your cards; then the agent may post
  const shineCard = store.client_activity.find((r) => r.client_id === C2);
  assert.strictEqual((await out(call("POST", { action: "decide", id: shineCard.id, ok: true }, OWNER)))._s, 409); // not Glow's card
  assert.strictEqual(shineCard.status, "pending");
  for (const bad of [{ id: "1 or 1=1", ok: true }, { id: a1.id, ok: "yes" }, { id: a1.id }]) assert.strictEqual((await out(call("POST", Object.assign({ action: "decide" }, bad), OWNER)))._s, 400);
  const ok1 = await out(call("POST", { action: "decide", id: a1.id, ok: true }, OWNER));
  assert.strictEqual(ok1.item.status, "approved");
  assert.strictEqual((await out(call("POST", { action: "decide", id: a1.id, ok: false }, OWNER)))._s, 409); // no flip-flop after OK
  const no2 = await out(call("POST", { action: "decide", id: a2.id, ok: false }, OWNER)); assert.strictEqual(no2.item.status, "rejected");
  assert.ok(store.audit_log.some((r) => r.action === "activity_ok" && r.detail.ref === "social:2026-12-14:W1-carousel"));
  st = await out(call("POST", { action: "status", refs: ["social:2026-12-14:W1-carousel", "social:2026-12-14:W2-reel"] }, AG));
  assert.deepStrictEqual(st.statuses, { "social:2026-12-14:W1-carousel": "approved", "social:2026-12-14:W2-reel": "rejected" });
  assert.strictEqual((await out(call("POST", { action: "done", ref: "social:2026-12-14:W2-reel", ok: true }, AG)))._s, 409); // owner said No
  assert.strictEqual((await out(call("POST", { action: "done", ref: "social:2026-12-14:W1-carousel", ok: true }, AG2)))._s, 409); // other salon's agent
  const d1 = await out(call("POST", { action: "done", ref: "social:2026-12-14:W1-carousel", ok: true, result: "posted 1789" }, AG));
  assert.strictEqual(d1.status, "posted");
  assert.strictEqual((await out(call("POST", { action: "done", ref: "social:2026-12-14:W1-carousel", ok: true }, AG)))._s, 409); // posted once
  console.log("  ✓ OK/No once per card, audited; agent can mark posted only after OK; No and other salons stay blocked");

  // ---------- pagination (check 108): 30 per page + "more", cursor gives the rest
  for (let i = 0; i < 40; i++) store.client_activity.push({ id: String(1000 + i), client_id: C1, agent: "growth", kind: "did", title: "t" + i, status: "info", created_at: new Date(Date.UTC(2026, 0, 1, 0, i)).toISOString() });
  feed = await out(call("GET", null, OWNER));
  assert.strictEqual(feed.items.length, 30); assert.ok(feed.more);
  const page2 = await out(call("GET", null, OWNER, { before: feed.items[29].created_at }));
  assert.strictEqual(page2.items.length, 13); assert.ok(!page2.more);
  console.log("  ✓ feed pages 30 at a time with a cursor");

  // ---------- revoke
  await out(call("POST", { action: "revoke_key", client_id: C1, agent: "social" }, ADMIN));
  assert.strictEqual((await out(call("POST", { action: "log", title: "x" }, AG)))._s, 401);
  assert.strictEqual((await out(call("POST", { action: "log", title: "still on" }, AGG)))._s, 200); // other agents keep working
  console.log("  ✓ revoke stops only that agent");
  console.log("activity feed: all passed");
})().catch((e) => { console.error(e); process.exit(1); });
