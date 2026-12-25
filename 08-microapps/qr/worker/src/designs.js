// Code designs (24 Dec 2026): colours, dot shape, corners, logo and words under the code, kept with each code on the server
// so every phone of the owner draws a code the same way. A logo is stored once per account (logos table, by its SHA-256)
// and a design names it, so 500 codes with the same logo don't keep 500 copies. The same rules as the page (src/style.js):
// dark on light, 4.5:1 contrast at least, small PNG logos only.
import { HttpError } from "./http.js";
import { sha256 } from "./ids.js";
import { isPro } from "./auth.js";
import { own } from "./codes.js";

const DOTS = new Set(["square", "rounded", "dots"]);
const EYES = new Set(["square", "rounded"]);
const LOGO_MAX = 98_304; // bytes of PNG; the page redraws every logo to 256 px, which lands well under this
export const DESIGN_MAX_IDS = 500;

const hex = (c) => (typeof c === "string" && /^#[0-9a-fA-F]{6}$/.test(c) ? c.toUpperCase() : null);
function lum(c) {
  const v = [1, 3, 5].map((i) => { const x = parseInt(c.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
}
const contrast = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };

/** A design from the page, cleaned; null clears it. `logo` may be a PNG data URL (stored, then named by hash) or a
 *  hash this account already stored. Returns { design, png } where png is the logo to store, if new. */
export function cleanDesign(raw) {
  if (raw === null || raw === "") return { design: null, png: null };
  if (typeof raw !== "object" || Array.isArray(raw)) throw new HttpError(400, "design_bad", "That design couldn't be read. Make it again on the design page.");
  const fg = hex(raw.fg) || "#111111", bg = hex(raw.bg) || "#FFFFFF", eye = hex(raw.eye) || fg;
  if (lum(fg) >= lum(bg)) throw new HttpError(400, "design_inverted", "Dots must be darker than the background, or many phones can't read the code.");
  if (contrast(fg, bg) < 4.5 || contrast(eye, bg) < 4.5) throw new HttpError(400, "design_contrast", "Those colours are too close. Pick darker dots or a lighter background.");
  const caption = typeof raw.caption === "string" ? [...raw.caption.normalize("NFC").replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g, "").replace(/\s+/g, " ").trim()].slice(0, 40).join("") : "";
  const design = { fg, bg, eye, dots: DOTS.has(raw.dots) ? raw.dots : "square", eyes: EYES.has(raw.eyes) ? raw.eyes : "square", caption, logo: "" };
  let png = null;
  const logo = typeof raw.logo === "string" ? raw.logo : "";
  if (/^[0-9a-f]{64}$/.test(logo)) design.logo = logo;
  else if (logo) {
    const m = /^data:image\/png;base64,([A-Za-z0-9+/]+={0,2})$/.exec(logo);
    if (!m) throw new HttpError(400, "logo_bad", "Logos are kept as small PNG pictures. Choose the logo again on the design page.");
    const bytes = Uint8Array.from(atob(m[1]), (ch) => ch.charCodeAt(0));
    if (bytes.length > LOGO_MAX) throw new HttpError(413, "logo_big", "That logo is too big to keep. Choose it again on the design page, which makes it smaller.");
    const sig = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
    if (bytes.length < 8 || sig.some((b, i) => bytes[i] !== b)) throw new HttpError(400, "logo_bad", "That logo isn't a PNG picture. Choose it again on the design page.");
    png = logo;
  }
  return { design, png };
}

/** Stores a new logo (once per account) and returns the design to keep, as JSON text ('' for none). */
async function keep(db, acct, raw, now) {
  const { design, png } = cleanDesign(raw);
  if (!design) return "";
  if (png) {
    design.logo = await sha256(png);
    await db.prepare("INSERT OR IGNORE INTO logos (account_id, hash, data, created_at) VALUES (?1, ?2, ?3, ?4)").bind(acct.id, design.logo, png, now).run();
  } else if (design.logo && !(await db.prepare("SELECT 1 FROM logos WHERE account_id = ?1 AND hash = ?2").bind(acct.id, design.logo).first())) {
    throw new HttpError(400, "logo_gone", "That logo isn't in your account any more. Choose it again on the design page.");
  }
  return JSON.stringify(design);
}

export const parse = (text) => { try { return text ? JSON.parse(text) : null; } catch { return null; } };

/** One code's design. */
export async function setDesign(db, acct, id, body, now = Date.now()) {
  const row = await own(db, acct, id);
  const text = await keep(db, acct, body.design, now);
  await db.prepare("UPDATE codes SET design = ?1, updated_at = ?2 WHERE id = ?3").bind(text, now, row.id).run();
  return { id: row.id, design: parse(text), updated_at: now };
}

/** The same design on many codes, or on every code (Pro). One statement, so 500 codes stay one database call. */
export async function copyDesign(db, acct, body, now = Date.now()) {
  if (!isPro(acct, now)) throw new HttpError(402, "pro_only", "Using one design on many codes is part of Pro.");
  const text = await keep(db, acct, body.design, now);
  if (body.all === true) {
    const r = await db.prepare("UPDATE codes SET design = ?1, updated_at = ?2 WHERE account_id = ?3").bind(text, now, acct.id).run();
    return { changed: Number(r.meta?.changes || 0), design: parse(text) };
  }
  const ids = Array.isArray(body.ids) ? [...new Set(body.ids.map(String))].filter((x) => /^qr_[A-Za-z0-9_-]{1,40}$/.test(x)) : [];
  if (!ids.length) throw new HttpError(400, "no_ids", "Pick at least one code.");
  if (ids.length > DESIGN_MAX_IDS) throw new HttpError(413, "too_many", `Up to ${DESIGN_MAX_IDS} codes at a time.`);
  const r = await db.prepare(`UPDATE codes SET design = ?1, updated_at = ?2 WHERE account_id = ?3 AND id IN (SELECT value FROM json_each(?4))`)
    .bind(text, now, acct.id, JSON.stringify(ids)).run();
  return { changed: Number(r.meta?.changes || 0), design: parse(text) };
}

/** The account's own design, used for new codes and CSV uploads that don't bring one. */
export async function setDefault(db, acct, body, now = Date.now()) {
  const text = await keep(db, acct, body.design, now);
  await db.prepare("UPDATE accounts SET design = ?1 WHERE id = ?2").bind(text, acct.id).run();
  return { design: parse(text) };
}

/** A stored logo, by hash, for this account only. */
export async function logo(db, acct, hash) {
  if (!/^[0-9a-f]{64}$/.test(String(hash))) throw new HttpError(404, "no_logo", "Not found.");
  const r = await db.prepare("SELECT data FROM logos WHERE account_id = ?1 AND hash = ?2").bind(acct.id, hash).first();
  if (!r) throw new HttpError(404, "no_logo", "Not found.");
  return { hash, data: r.data };
}

/** Design text for a new code: the one sent with it, else the account's own. */
export async function forNew(db, acct, raw, now = Date.now()) {
  if (raw !== undefined) return keep(db, acct, raw, now);
  const a = await db.prepare("SELECT design FROM accounts WHERE id = ?1").bind(acct.id).first();
  return String(a?.design || "");
}
