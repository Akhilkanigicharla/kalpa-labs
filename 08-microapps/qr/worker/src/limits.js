// Fixed-window rate limits kept in D1 (one row per window). Old rows are cleaned by the daily cron.
import { HttpError } from "./http.js";

export const RULES = {
  signup: { max: 5, ms: 3_600_000 },    // new accounts per IP an hour
  write: { max: 60, ms: 3_600_000 },    // creates + edits per account an hour
  read: { max: 600, ms: 3_600_000 },    // API reads per account an hour
  report: { max: 10, ms: 3_600_000 },   // abuse reports per IP an hour
  badkey: { max: 30, ms: 3_600_000 },   // wrong account keys per IP an hour (keys can't be guessed, but each try costs a read)
  bulk: { max: 5, ms: 86_400_000 },     // bulk uploads per account a day
};

export async function hit(db, kind, who, now = Date.now()) {
  const rule = RULES[kind];
  const win = Math.floor(now / rule.ms);
  const bucket = `${kind}:${who}:${win}`;
  const until = (win + 1) * rule.ms;
  const row = await db.prepare("INSERT INTO rate (bucket, n, until) VALUES (?1, 1, ?2) ON CONFLICT(bucket) DO UPDATE SET n = n + 1 RETURNING n")
    .bind(bucket, until).first();
  if (row && row.n > rule.max) {
    const wait = Math.max(1, Math.ceil((until - now) / 1000));
    throw Object.assign(new HttpError(429, "slow_down", `Too many tries. Please wait ${Math.ceil(wait / 60)} minutes.`), { retryAfter: wait });
  }
}

export async function sweep(db, now = Date.now()) {
  await db.prepare("DELETE FROM rate WHERE until < ?1").bind(now).run();
}
