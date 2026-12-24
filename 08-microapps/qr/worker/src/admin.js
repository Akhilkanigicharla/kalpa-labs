// Owner-only tools (ADMIN_TOKEN): see reports, switch a code off or on, and let the nightly fraud-list job
// read targets and flag matches. Every switch is written to the code's history.
import { HttpError } from "./http.js";

export async function isAdmin(req, env) {
  const want = env.ADMIN_TOKEN || "";
  const got = (req.headers.get("Authorization") || "").replace(/^Bearer /, "");
  if (want.length < 32 || got.length !== want.length) return false;
  const a = new TextEncoder().encode(got);
  const b = new TextEncoder().encode(want);
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a[i] ^ b[i]; // constant time for equal lengths
  return diff === 0;
}

export async function setOff(db, slug, off, reason, now = Date.now()) {
  const row = await db.prepare("SELECT id FROM codes WHERE slug = ?1").bind(slug).first();
  if (!row) throw new HttpError(404, "no_code", "No such code.");
  await db.prepare("UPDATE codes SET disabled = ?1, disabled_reason = ?2, flagged = 0 WHERE id = ?3").bind(off ? 1 : 0, off ? String(reason).slice(0, 200) : "", row.id).run();
  await db.prepare("INSERT INTO events (code_id, at, kind, detail) VALUES (?1, ?2, ?3, ?4)").bind(row.id, now, off ? "disabled" : "enabled", String(reason).slice(0, 200)).run();
  return { slug, disabled: off };
}

export async function reports(db, limit = 100) {
  const r = await db.prepare("SELECT r.slug, r.reason, r.created_at, c.target, c.disabled FROM reports r LEFT JOIN codes c ON c.slug = r.slug ORDER BY r.created_at DESC LIMIT ?1")
    .bind(Math.min(500, Math.max(1, limit))).all();
  return { items: r.results || [] };
}

export async function targets(db, after = "", limit = 500) {
  const r = await db.prepare("SELECT slug, target FROM codes WHERE disabled = 0 AND slug > ?1 ORDER BY slug LIMIT ?2").bind(after, Math.min(1000, limit)).all();
  const items = r.results || [];
  return { items, next: items.length ? items[items.length - 1].slug : null };
}

export async function flag(db, slugs) {
  if (!Array.isArray(slugs) || slugs.length > 1000) throw new HttpError(400, "bad_list", "Send up to 1,000 slugs.");
  let n = 0;
  for (const s of slugs) {
    const r = await db.prepare("UPDATE codes SET flagged = 1 WHERE slug = ?1 AND disabled = 0").bind(String(s)).run();
    n += r.meta?.changes || 0;
  }
  return { flagged: n };
}
