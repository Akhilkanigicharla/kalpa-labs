// Daily data clean-up against the in-memory Supabase fake, and tied to the policy page. Run: node core/functions/housekeeping.test.js
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const now = Date.parse("2026-12-17T00:00:00Z"), ago = (d) => new Date(now - d * 864e5).toISOString();
const C = "11111111-1111-4111-8111-111111111111";
const { store } = require("./_fake.js")({
  messages: [{ client_id: C, contact: "9198", direction: "in", body: "old", created_at: ago(181) }, { client_id: C, contact: "9198", direction: "in", body: "new", created_at: ago(179) }],
  bot_errors: [{ client_id: C, fn: "x", at: ago(31) }, { client_id: C, fn: "y", at: ago(29) }],
  rate_hits: [{ key: "k", at: ago(2) }, { key: "k", at: new Date(now - 3600e3).toISOString() }],
  processed: [{ wamid: "a", at: ago(31) }, { wamid: "b", at: ago(1) }],
  wa_charges: [{ wamid: "a", client_id: C, at: ago(400) }, { wamid: "b", client_id: C, at: ago(300) }],
  client_activity: [{ client_id: C, created_at: ago(400) }, { client_id: C, created_at: ago(10) }],
  audit_log: [{ client_id: C, action: "login", at: ago(370) }, { client_id: C, action: "login", at: ago(200) }],
  leads: [{ client_id: C, contact: "9198", created_at: ago(900) }], bookings: [{ client_id: C, contact: "9198", date_iso: "2023-01-01" }],
  invoices: [{ client_id: C, number: "KL/23-24/001", issued_on: "2023-05-01" }],
});
const H = require("./housekeeping.js");

(async () => {
  const r = await H.handler({}, now);
  assert.strictEqual(r.statusCode, 200);
  assert.ok(Object.values(JSON.parse(r.body)).every((v) => v === "ok"), r.body);
  assert.deepStrictEqual(store.messages.map((m) => m.body), ["new"], "messages: 180 days");
  assert.deepStrictEqual(store.bot_errors.map((m) => m.fn), ["y"], "bot errors: 30 days");
  assert.strictEqual(store.rate_hits.length, 1, "rate counters: 1 day");
  assert.deepStrictEqual(store.processed.map((m) => m.wamid), ["b"], "processed: 30 days");
  assert.deepStrictEqual(store.wa_charges.map((m) => m.wamid), ["b"], "fee records: 13 months");
  assert.strictEqual(store.client_activity.length, 1, "activity feed: 13 months");
  assert.strictEqual(store.audit_log.length, 1, "access logs: 1 year");
  assert.strictEqual(store.leads.length + store.bookings.length + store.invoices.length, 3, "leads, bookings and invoices are never touched");
  console.log("  ✓ deletes only what is past its retention period; leads, bookings and invoices kept");

  // The policy page and this job say the same thing (tools/legal_pack.js writes the page).
  const page = fs.readFileSync(path.join(__dirname, "../../tools/legal_pack.js"), "utf8").replace(/<[^>]+>/g, "|");
  const promised = { "Customer chat messages": "180 days", "Bot error records": "30 days", "WhatsApp fee records": "13 months", "Access logs": "1 year" };
  for (const [what, period] of Object.entries(promised)) {
    assert.ok(new RegExp(what.replace(/[()]/g, ".") + "[^|]*\\|+" + period).test(page), `policy page row ${what} = ${period}`);
    const r = H.RETENTION.find((x) => x.what === what); assert.ok(r, "job covers " + what);
    const days = { "180 days": 180, "30 days": 30, "13 months": 396, "1 year": 366 }[period];
    assert.strictEqual(r.days, days, what);
  }
  assert.match(page, /Deleted by the daily clean-up/);
  console.log("  ✓ retention periods match the data-retention policy page");

  const toml = fs.readFileSync(path.join(__dirname, "../../netlify.toml"), "utf8");
  assert.match(toml, /\[functions\."housekeeping"\]\s*\n\s*schedule = "[^"]+"/, "scheduled daily in netlify.toml");
  console.log("  ✓ scheduled in netlify.toml");

  // one table failing does not stop the rest
  const real = global.fetch; let calls = 0;
  global.fetch = async (url, opts) => { if (String(url).includes("/messages?")) { calls++; return { ok: false, status: 500, text: async () => "{}" }; } return real(url, opts); };
  const r2 = JSON.parse((await H.handler({}, now)).body); global.fetch = real;
  assert.strictEqual(r2.messages, "failed"); assert.strictEqual(r2.audit_log, "ok"); assert.strictEqual(calls, 1);
  console.log("  ✓ a failing table is reported and the others still run");
  console.log("housekeeping tests passed");
})().catch((e) => { console.error(e); process.exit(1); });
