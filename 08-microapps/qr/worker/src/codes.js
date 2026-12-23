// Dynamic codes: create, list, re-point, delete, bulk. A code keeps redirecting whatever happens to the plan;
// the plan only decides how many codes can be made and edited (the promise rivals break, see 00-hq/research).
import { HttpError } from "./http.js";
import { newId, newSlug } from "./ids.js";
import { cleanLabel, cleanSlug, cleanTarget } from "./validate.js";
import { isPro } from "./auth.js";

const COLS = "id, slug, target, label, created_at, updated_at, disabled, disabled_reason, interstitial, check_until";
export const CHECK_MS = 7 * 86_400_000;
export const BULK_MAX = 500;
const freeCodes = (env) => Math.max(1, Number(env.FREE_CODES) || 3);

async function note(db, codeId, kind, detail = "", now = Date.now()) {
  await db.prepare("INSERT INTO events (code_id, at, kind, detail) VALUES (?1, ?2, ?3, ?4)").bind(codeId, now, kind, detail.slice(0, 2048)).run();
}

export async function count(db, accountId) {
  const r = await db.prepare("SELECT COUNT(*) AS n FROM codes WHERE account_id = ?1").bind(accountId).first();
  return Number(r?.n || 0);
}

export async function list(db, acct, { limit = 50, before = "" } = {}) {
  const n = Math.min(100, Math.max(1, Number(limit) || 50));
  const [t, id] = String(before).split("|");
  const page = before
    ? db.prepare(`SELECT ${COLS} FROM codes WHERE account_id = ?1 AND (created_at < ?2 OR (created_at = ?2 AND id < ?3)) ORDER BY created_at DESC, id DESC LIMIT ?4`).bind(acct.id, Number(t), id || "", n + 1)
    : db.prepare(`SELECT ${COLS} FROM codes WHERE account_id = ?1 ORDER BY created_at DESC, id DESC LIMIT ?2`).bind(acct.id, n + 1);
  const rows = (await page.all()).results || [];
  const more = rows.length > n;
  const items = rows.slice(0, n);
  const last = items[items.length - 1];
  return { items, next: more && last ? `${last.created_at}|${last.id}` : null };
}

async function freeSlug(db) {
  for (let i = 0; i < 6; i++) {
    const s = newSlug();
    if (!(await db.prepare("SELECT 1 FROM codes WHERE slug = ?1").bind(s).first())) return s;
  }
  throw new HttpError(503, "busy", "Couldn't make a short link just now. Please try again.");
}

export async function create(db, env, acct, body, now = Date.now()) {
  const pro = isPro(acct, now);
  const have = await count(db, acct.id);
  if (!pro && have >= freeCodes(env)) {
    throw new HttpError(402, "free_limit", `The free plan has ${freeCodes(env)} dynamic codes. Your codes keep working; Pro adds more.`);
  }
  const target = cleanTarget(body.target, env);
  const label = cleanLabel(body.label);
  let slug;
  if (body.slug !== undefined && body.slug !== "") {
    if (!pro) throw new HttpError(402, "pro_only", "Choosing your own short name is part of Pro.");
    slug = cleanSlug(body.slug);
    if (await db.prepare("SELECT 1 FROM codes WHERE slug = ?1").bind(slug).first()) throw new HttpError(409, "slug_taken", "That name is taken. Try another.");
  } else slug = await freeSlug(db);
  const id = newId("qr");
  const inter = body.interstitial ? 1 : 0;
  await db.prepare("INSERT INTO codes (id, slug, account_id, target, label, created_at, updated_at, interstitial) VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?6, ?7)")
    .bind(id, slug, acct.id, target, label, now, inter).run();
  await note(db, id, "created", target, now);
  return { id, slug, target, label, created_at: now, updated_at: now, disabled: 0, disabled_reason: "", interstitial: inter, check_until: 0 };
}

export async function own(db, acct, id) {
  const row = await db.prepare(`SELECT ${COLS} FROM codes WHERE id = ?1 AND account_id = ?2`).bind(String(id), acct.id).first();
  if (!row) throw new HttpError(404, "no_code", "That code wasn't found in your account.");
  return row;
}

export async function update(db, env, acct, id, body, now = Date.now()) {
  const row = await own(db, acct, id);
  if (row.disabled) throw new HttpError(423, "locked", "This code was switched off after a fraud report. Write to support to review it.");
  if (!isPro(acct, now) && (await count(db, acct.id)) > freeCodes(env)) {
    throw new HttpError(402, "pro_ended", "Your Pro pass ended, so editing is paused. Every code still works. Renew, or delete codes down to the free limit.");
  }
  const next = { ...row };
  if (body.target !== undefined) next.target = cleanTarget(body.target, env);
  if (body.label !== undefined) next.label = cleanLabel(body.label);
  if (body.interstitial !== undefined) next.interstitial = body.interstitial ? 1 : 0;
  // A re-point shows the "you're going to <site>" check page for 7 days unless the owner turns it off (check:false):
  // people rarely read where a QR code goes (USENIX Security 2025, USEC 2024), and a hijacked account re-points printed codes.
  const moved = next.target !== row.target;
  next.check_until = moved && body.check !== false ? now + CHECK_MS : body.check === false ? 0 : Number(row.check_until || 0);
  await db.prepare("UPDATE codes SET target = ?1, label = ?2, interstitial = ?3, check_until = ?4, updated_at = ?5 WHERE id = ?6")
    .bind(next.target, next.label, next.interstitial, next.check_until, now, row.id).run();
  if (moved) await note(db, row.id, "repointed", `${row.target} -> ${next.target}`, now);
  if (next.label !== row.label) await note(db, row.id, "relabelled", next.label, now);
  return { ...next, updated_at: now };
}

export async function remove(db, acct, id, now = Date.now()) {
  const row = await own(db, acct, id);
  await db.prepare("DELETE FROM scans WHERE code_id = ?1").bind(row.id).run();
  await db.prepare("DELETE FROM codes WHERE id = ?1").bind(row.id).run();
  await note(db, row.id, "deleted", row.slug, now);
  return { deleted: row.id };
}

export async function bulk(db, env, acct, body, now = Date.now()) {
  if (!isPro(acct, now)) throw new HttpError(402, "pro_only", "Making many codes at once is part of Pro.");
  const rows = Array.isArray(body.rows) ? body.rows : null;
  if (!rows || rows.length === 0) throw new HttpError(400, "no_rows", "Add at least one row (target, label).");
  if (rows.length > BULK_MAX) throw new HttpError(413, "too_many", `Up to ${BULK_MAX} codes at a time.`);
  const done = [];
  const failed = [];
  for (let i = 0; i < rows.length; i++) {
    try { done.push(await create(db, env, acct, { target: rows[i]?.target, label: rows[i]?.label }, now)); }
    catch (e) { if (e instanceof HttpError) failed.push({ row: i + 1, error: e.message }); else throw e; }
  }
  return { created: done, failed };
}

export async function history(db, acct, id) {
  const row = await own(db, acct, id);
  const r = await db.prepare("SELECT at, kind, detail FROM events WHERE code_id = ?1 ORDER BY at DESC LIMIT 100").bind(row.id).all();
  return { items: r.results || [] };
}
