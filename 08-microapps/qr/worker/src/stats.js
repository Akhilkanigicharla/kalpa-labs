// Scan numbers for one code: totals by day, country and device. Free shows 30 days, Pro up to 2 years.
// Shared or exported numbers under 10 are shown as "<10" so a single visitor can't be picked out (Wikimedia DP paper).
import { isPro } from "./auth.js";
import { own } from "./codes.js";

const DAY = 86_400_000;
export const SMALL = 10;

export async function stats(db, acct, id, days, now = Date.now()) {
  const code = await own(db, acct, id);
  const cap = isPro(acct, now) ? 730 : 30;
  const span = Math.min(cap, Math.max(1, Number(days) || 30));
  const from = new Date(now - (span - 1) * DAY).toISOString().slice(0, 10);
  const q = (sql) => db.prepare(sql).bind(code.id, from).all().then((r) => r.results || []);
  const [byDay, byCountry, byDevice] = await Promise.all([
    q("SELECT day, SUM(n) AS n FROM scans WHERE code_id = ?1 AND day >= ?2 GROUP BY day ORDER BY day"),
    q("SELECT country, SUM(n) AS n FROM scans WHERE code_id = ?1 AND day >= ?2 GROUP BY country ORDER BY n DESC LIMIT 20"),
    q("SELECT device, SUM(n) AS n FROM scans WHERE code_id = ?1 AND day >= ?2 GROUP BY device ORDER BY n DESC"),
  ]);
  const total = byDay.reduce((s, r) => s + Number(r.n), 0);
  return { code: { id: code.id, slug: code.slug, label: code.label }, days: span, capped: span < (Number(days) || 30), total, byDay, byCountry, byDevice };
}

const cell = (v) => {
  const s = String(v ?? "");
  const safe = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s; // stops spreadsheet formula injection
  return /[",\n]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe;
};
export const toCsv = (rows) => rows.map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";
export const bucket = (n) => (Number(n) < SMALL ? `<${SMALL}` : String(n));

export function statsCsv(s) {
  const rows = [["day", "scans"], ...s.byDay.map((r) => [r.day, bucket(r.n)]), [], ["country", "scans"], ...s.byCountry.map((r) => [r.country, bucket(r.n)]),
    [], ["device", "scans"], ...s.byDevice.map((r) => [r.device, bucket(r.n)])];
  return toCsv(rows);
}

export function codesCsv(items, shortOrigin) {
  return toCsv([["short_link", "target", "label", "created_utc", "switched_off"],
    ...items.map((c) => [`${shortOrigin}/${c.slug}`, c.target, c.label, new Date(Number(c.created_at)).toISOString(), c.disabled ? "yes" : "no"])]);
}
