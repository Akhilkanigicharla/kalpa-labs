// Daily data clean-up (DPDP Act 2023: keep only what you need). Scheduled in netlify.toml.
// Backs the promises on the policy page web/legal/data-retention.html (made by tools/legal_pack.js): audit 17 Dec 2026
// found that page promising a "daily clean-up" while these deletes were only comments in schema.sql.
// RETENTION is the one list; housekeeping.test.js checks it against the policy page so the two can't drift.
// Bookings, leads and invoices are not here: they stay while the salon is a client (erase on request: admin.js "erase").
const { db, opsAlert, enc } = require("./_lib.js");

const DAY = 864e5;
const RETENTION = [
  { table: "messages", col: "created_at", days: 180, what: "Customer chat messages" },
  { table: "bot_errors", col: "at", days: 30, what: "Bot error records" },
  { table: "rate_hits", col: "at", days: 1, what: "rate-limit counters" },
  { table: "processed", col: "at", days: 30, what: "already-handled WhatsApp message ids" },
  { table: "wa_charges", col: "at", days: 396, what: "WhatsApp fee records" },            // 13 months
  { table: "client_activity", col: "created_at", days: 396, what: "agent activity feed" }, // 13 months
  { table: "audit_log", col: "at", days: 366, what: "Access logs" },                        // 1 year (schema trigger allows only older rows)
];

exports.RETENTION = RETENTION;
exports.handler = async (event, now = Date.now()) => {
  const done = {};
  for (const r of RETENTION) { // one table failing never stops the others
    const cut = new Date(now - r.days * DAY).toISOString();
    try { await db(`${r.table}?${r.col}=lt.${enc(cut)}`, { method: "DELETE", prefer: "return=minimal", timeoutMs: 25000 }); done[r.table] = "ok"; }
    catch (e) { done[r.table] = "failed"; console.error("housekeeping", r.table, String(e.message).slice(0, 80)); await opsAlert("housekeeping", e); }
  }
  return { statusCode: 200, headers: { "Content-Type": "application/json" }, body: JSON.stringify(done) };
};
