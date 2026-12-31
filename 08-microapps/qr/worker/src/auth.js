// Accounts without email or password: a random account key (kq_ + 32 letters) is shown once and kept by the owner.
// Only its SHA-256 is stored, so a database leak can't be used to sign in. High-entropy keys make a slow hash unnecessary.
import { HttpError, bearer } from "./http.js";
import { newId, newKey, sha256 } from "./ids.js";

export async function createAccount(db, now = Date.now()) {
  const key = newKey();
  const id = newId("ac");
  await db.prepare("INSERT INTO accounts (id, key_hash, created_at) VALUES (?1, ?2, ?3)").bind(id, await sha256(key), now).run();
  return { id, key };
}

export async function account(db, req) {
  const key = bearer(req);
  if (!key) throw new HttpError(401, "no_key", "Add your account key to continue.");
  const row = await db.prepare("SELECT id, created_at, pro_until, design FROM accounts WHERE key_hash = ?1").bind(await sha256(key)).first();
  if (!row) throw new HttpError(401, "bad_key", "That account key isn't right. Check it and try again.");
  return row;
}

export const isPro = (acct, now = Date.now()) => Number(acct.pro_until) > now;

export async function deleteAccount(db, id, now = Date.now()) {
  // One D1 batch (one transaction): history, scans, codes, passes, then the account. Short names are retired, not freed.
  const mine = "SELECT id FROM codes WHERE account_id = ?1";
  await db.batch([
    db.prepare("INSERT OR IGNORE INTO retired (slug, at) SELECT slug, ?2 FROM codes WHERE account_id = ?1").bind(id, now),
    db.prepare(`DELETE FROM events WHERE code_id IN (${mine})`).bind(id),
    db.prepare(`DELETE FROM scans WHERE code_id IN (${mine})`).bind(id),
    db.prepare("DELETE FROM codes WHERE account_id = ?1").bind(id),
    db.prepare("DELETE FROM passes WHERE account_id = ?1").bind(id),
    db.prepare("DELETE FROM logos WHERE account_id = ?1").bind(id),
    db.prepare("DELETE FROM accounts WHERE id = ?1").bind(id),
  ]);
}
