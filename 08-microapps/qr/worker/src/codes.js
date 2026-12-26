// Dynamic codes: create, list, re-point, delete, bulk. A code keeps redirecting whatever happens to the plan;
// the plan only decides how many codes can be made and edited (the promise rivals break, see 00-hq/research).
import { HttpError } from "./http.js";
import { newId, newSlug } from "./ids.js";
import { cleanLabel, cleanSlug, cleanTarget } from "./validate.js";
import { isPro } from "./auth.js";
import { forNew, parse } from "./designs.js";

const COLS = "id, slug, target, label, created_at, updated_at, disabled, disabled_reason, interstitial, check_until, design";
// design is kept as JSON text and sent as an object (or null)
const out = (r) => (r ? { ...r, design: parse(r.design) } : r);
export const CHECK_MS = 7 * 86_400_000;
export const BULK_MAX = 500;
export const EXPORT_MAX = 10_000;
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
  const m = before ? /^(\d{1,15})\|([A-Za-z0-9_]{1,40})$/.exec(String(before)) : null;
  if (before && !m) throw new HttpError(400, "bad_cursor", "That page link is out of date. Go back to the first page.");
  const page = m
    ? db.prepare(`SELECT ${COLS} FROM codes WHERE account_id = ?1 AND (created_at < ?2 OR (created_at = ?2 AND id < ?3)) ORDER BY created_at DESC, id DESC LIMIT ?4`).bind(acct.id, Number(m[1]), m[2], n + 1)
    : db.prepare(`SELECT ${COLS} FROM codes WHERE account_id = ?1 ORDER BY created_at DESC, id DESC LIMIT ?2`).bind(acct.id, n + 1);
  const rows = (await page.all()).results || [];
  const more = rows.length > n;
  const items = rows.slice(0, n).map(out);
  const last = items[items.length - 1];
  return { items, next: more && last ? `${last.created_at}|${last.id}` : null };
}

// Every code of one account in one query (CSV export). D1 on the free plan allows only a few dozen queries per request.
export async function everything(db, acct, max = EXPORT_MAX) {
  const r = await db.prepare(`SELECT ${COLS} FROM codes WHERE account_id = ?1 ORDER BY created_at DESC, id DESC LIMIT ?2`).bind(acct.id, max).all();
  return (r.results || []).map(out);
}

const taken = async (db, slug) =>
  !!(await db.prepare("SELECT 1 FROM codes WHERE slug = ?1 UNION ALL SELECT 1 FROM retired WHERE slug = ?1").bind(slug).first());

async function freeSlug(db) {
  for (let i = 0; i < 6; i++) {
    const s = newSlug();
    if (!(await taken(db, s))) return s;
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
    if (await taken(db, slug)) throw new HttpError(409, "slug_taken", "That name is taken. Try another.");
  } else slug = await freeSlug(db);
  const id = newId("qr");
  const inter = body.interstitial ? 1 : 0;
  const design = await forNew(db, acct, body.design, now);
  // The free limit is checked again inside the insert, so two creates at the same moment can't both slip past it.
  const cap = pro ? Number.MAX_SAFE_INTEGER : freeCodes(env);
  const r = await db.prepare("INSERT INTO codes (id, slug, account_id, target, label, created_at, updated_at, interstitial, design) SELECT ?1, ?2, ?3, ?4, ?5, ?6, ?6, ?7, ?9 WHERE (SELECT COUNT(*) FROM codes WHERE account_id = ?3) < ?8")
    .bind(id, slug, acct.id, target, label, now, inter, cap, design).run();
  if (!r.meta?.changes) throw new HttpError(402, "free_limit", `The free plan has ${freeCodes(env)} dynamic codes. Your codes keep working; Pro adds more.`);
  await note(db, id, "created", target, now);
  return { id, slug, target, label, created_at: now, updated_at: now, disabled: 0, disabled_reason: "", interstitial: inter, check_until: 0, design: parse(design) };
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
  return out({ ...next, updated_at: now });
}

// Deleting removes the code, its scans and its history (which held the old links). The short name is retired for good,
// so nobody can later claim it and catch scans of codes that are still printed somewhere.
export async function remove(db, acct, id, now = Date.now()) {
  const row = await own(db, acct, id);
  await db.batch([
    db.prepare("DELETE FROM events WHERE code_id = ?1").bind(row.id),
    db.prepare("DELETE FROM scans WHERE code_id = ?1").bind(row.id),
    db.prepare("DELETE FROM codes WHERE id = ?1").bind(row.id),
    db.prepare("INSERT OR IGNORE INTO retired (slug, at) VALUES (?1, ?2)").bind(row.slug, now),
  ]);
  return { deleted: row.id };
}

// Many codes at once (Pro). Rows are checked first, then written in one D1 batch: the free Workers plan allows only
// a few dozen database calls per request, so one insert per row would fail long before 500 rows.
export async function bulk(db, env, acct, body, now = Date.now()) {
  if (!isPro(acct, now)) throw new HttpError(402, "pro_only", "Making many codes at once is part of Pro.");
  const rows = Array.isArray(body.rows) ? body.rows : null;
  if (!rows || rows.length === 0) throw new HttpError(400, "no_rows", "Add at least one row (target, label).");
  if (rows.length > BULK_MAX) throw new HttpError(413, "too_many", `Up to ${BULK_MAX} codes at a time.`);
  const good = [];
  const failed = [];
  rows.forEach((r, i) => {
    try {
      if (!r || typeof r !== "object") throw new HttpError(400, "target_empty", "Add the link the code should open.");
      good.push({ row: i + 1, id: newId("qr"), slug: newSlug(), target: cleanTarget(r.target, env), label: cleanLabel(r.label) });
    } catch (e) { if (e instanceof HttpError) failed.push({ row: i + 1, error: e.message }); else throw e; }
  });
  if (!good.length) return { created: [], failed };
  const design = await forNew(db, acct, body.design, now);   // one design for the whole upload: the one sent, else the owner's own
  const ins = "INSERT INTO codes (id, slug, account_id, target, label, created_at, updated_at, design) SELECT ?1, ?2, ?3, ?4, ?5, ?6, ?6, ?7 WHERE NOT EXISTS (SELECT 1 FROM retired WHERE slug = ?2) ON CONFLICT(slug) DO NOTHING";
  const res = await db.batch(good.flatMap((c) => [
    db.prepare(ins).bind(c.id, c.slug, acct.id, c.target, c.label, now, design),
    db.prepare("INSERT INTO events (code_id, at, kind, detail) SELECT ?1, ?2, 'created', ?3 WHERE EXISTS (SELECT 1 FROM codes WHERE id = ?1)").bind(c.id, now, c.target.slice(0, 2048)),
  ]));
  const created = [];
  good.forEach((c, i) => {
    const base = { id: c.id, slug: c.slug, target: c.target, label: c.label, created_at: now, updated_at: now, disabled: 0, disabled_reason: "", interstitial: 0, check_until: 0, design: parse(design) };
    if (res[i * 2]?.meta?.changes) created.push(base);
    else failed.push({ row: c.row, error: "Couldn't make a short link for this row just now. Please try it again." });
  });
  failed.sort((a, b) => a.row - b.row);
  return { created, failed };
}

export async function history(db, acct, id) {
  const row = await own(db, acct, id);
  const r = await db.prepare("SELECT at, kind, detail FROM events WHERE code_id = ?1 ORDER BY at DESC LIMIT 100").bind(row.id).all();
  return { items: r.results || [] };
}
