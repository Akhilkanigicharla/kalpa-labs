// Verified buyer reviews (Akhil, 22 Dec 2026: "Build all three"). Generic: a product is "<family>/<item>", e.g. "kits/ssc-cgl";
// each family plugs in a resolver that turns a payment ID into its product (kits: the sale record the Razorpay webhook keeps).
// Law it follows (00-hq/DECISIONS.md, 22 Dec 2026): FTC 16 CFR 465 (no fake or bought reviews, no suppressing low ones,
// insiders disclosed), EU UCPD Annex I 23b/23c, UK DMCC Act 2024, India IS 19000:2022 (verified purchase, publish all,
// moderate only by a stated policy), DPDP Act 2023 (consent to show, minimal data, delete with the same link).
//   * Only a buyer can review: the link in their delivery email carries t = HMAC-SHA256(REVIEW_SECRET, payment ID), checked
//     timing-safe. One review per payment; saving again replaces it; the same link deletes it.
//   * Shown only with the buyer's own tick (consent); without it the review is stored and never shown.
//   * Every rating is shown, low ones too. The only hiding is REVIEWS_HIDDEN (payment IDs, for abuse, personal data or
//     illegal content, per /reviews-policy), never by rating. Count and average come from the shown reviews only.
//   * Stored per review: rating, text, display name, consent, test flag, dates. No email, IP or payment details.
// The ask in the delivery email is off unless REVIEWS_ASK=on and REVIEW_SECRET is set (Akhil approves the wording first).
import { createHmac, timingSafeEqual } from "node:crypto";

export const SITE = "https://kalpalabs.dpdns.org";
export const MAX_TEXT = 600, MAX_NAME = 40, TOKEN_HEX = 32, LIST_CAP = 300;
export const DEFAULT_NAME = "Verified buyer";
const PID = /^pay_[A-Za-z0-9]{6,30}$/, TOK = /^[a-f0-9]{32}$/, PART = /^[a-z0-9][a-z0-9-]{0,39}$/;

const secretOf = (env) => String(env.REVIEW_SECRET || "").trim();
export const reviewsOn = (env = process.env) => secretOf(env).length >= 32;
export const askOn = (env = process.env) => String(env.REVIEWS_ASK || "").trim().toLowerCase() === "on" && reviewsOn(env);

export const okPid = (p) => PID.test(String(p || ""));
export function okProduct(p) {
  const [f, i, x] = String(p || "").split("/");
  return x === undefined && PART.test(f || "") && PART.test(i || "");
}

export function reviewToken(pid, env = process.env) {
  return createHmac("sha256", secretOf(env)).update(`kalpa-review:v1:${pid}`).digest("hex").slice(0, TOKEN_HEX);
}

export function tokenOk(pid, t, env = process.env) {
  if (!reviewsOn(env) || !okPid(pid) || !TOK.test(String(t || ""))) return false;
  const a = Buffer.from(reviewToken(pid, env)), b = Buffer.from(String(t));
  return a.length === b.length && timingSafeEqual(a, b);
}

// The link for the delivery email, or "" while the ask is off (REVIEWS_ASK not "on" or no REVIEW_SECRET).
export const reviewLink = (pid, env = process.env) => askOn(env) && okPid(pid) ? `${SITE}/review/?p=${pid}&t=${reviewToken(pid, env)}` : "";

const listEnv = (v) => new Set(String(v || "").split(/[\s,]+/).filter(okPid));
export const hiddenSet = (env = process.env) => listEnv(env.REVIEWS_HIDDEN);
export const insiderSet = (env = process.env) => listEnv(env.REVIEWS_INSIDERS);

// Cut first, then clean (ReDoS row 130): control, zero-width and bidi characters become spaces (Unicode row 143), emails
// and phone numbers become "[removed]" (personal data never goes on a public page).
const ODD = /[\u0000-\u0008\u000b-\u001f\u007f-\u009f\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]/g;
function tidy(v, max, { lines = false } = {}) {
  let s = String(v ?? "").slice(0, max * 2).normalize("NFC").replace(ODD, " ");
  s = lines ? s.replace(/\r\n?/g, "\n").replace(/[ \t]+/g, " ").replace(/\n{3,}/g, "\n\n") : s.replace(/\s+/g, " ");
  s = s.replace(/[^\s@]{1,64}@[^\s@]{1,253}/g, "[removed]").replace(/\+?\d[\d -]{7,16}\d/g, (m) => (m.replace(/\D/g, "").length >= 9 ? "[removed]" : m));   // 9+ digits: a phone, not a date
  return s.trim().slice(0, max).trim();
}

// {ok:true, review} or {ok:false, error} from the form's JSON. Rating 1-5 is required; consent must be exactly true.
export function cleanReview(b) {
  if (!b || typeof b !== "object") return { ok: false, error: "Please fill in the form again." };
  if (b.website) return { ok: false, error: "That did not go through. Please press the button once more." };   // honeypot: a field people never see
  const rating = Number(b.rating);
  if (!Number.isInteger(rating) || rating < 1 || rating > 5) return { ok: false, error: "Please choose a star rating from 1 to 5." };
  if (String(b.text ?? "").length > MAX_TEXT) return { ok: false, error: `Please keep the review under ${MAX_TEXT} characters.` };
  if (String(b.name ?? "").length > MAX_NAME) return { ok: false, error: `Please keep the name under ${MAX_NAME} characters.` };
  const name = tidy(b.name, MAX_NAME);
  return { ok: true, review: { rating, text: tidy(b.text, MAX_TEXT, { lines: true }), name: name && name !== "[removed]" ? name : "", consent: b.consent === true } };
}

const key = (product, pid) => `r/${product}/${pid}`;

async function readRec(store, k) {
  try { const v = await store.get(k); return v ? JSON.parse(v) : null; } catch { return null; }
}

// The buyer's own review (shown or not), for the form.
export async function ownReview(store, product, pid) {
  const r = await readRec(store, key(product, pid));
  return r ? { rating: r.rating, text: r.text, name: r.name, consent: r.consent === true, at: r.at, updated: r.updated } : null;
}

export async function saveReview(store, product, pid, review, { now = Date.now(), test = false } = {}) {
  const before = await readRec(store, key(product, pid)), at = new Date(now).toISOString();
  const rec = { v: 1, rating: review.rating, text: review.text, name: review.name, consent: review.consent === true, test: !!test,
    at: before && before.at ? before.at : at, updated: at };
  await store.set(key(product, pid), JSON.stringify(rec));
  return rec;
}

export async function deleteReview(store, product, pid) {
  const k = key(product, pid), had = !!(await readRec(store, k));
  await store.delete(k);
  return had;
}

// What a page may show: consented, not hidden, not a test sale. Every rating stays. Newest first.
export function publish(entries, env = process.env) {
  const hidden = hiddenSet(env), insiders = insiderSet(env);
  return entries
    .filter(({ pid, rec }) => rec && rec.consent === true && !rec.test && !hidden.has(pid) && Number.isInteger(rec.rating) && rec.rating >= 1 && rec.rating <= 5)
    .map(({ pid, rec }) => ({ rating: rec.rating, text: String(rec.text || ""), name: String(rec.name || "") || DEFAULT_NAME,
      date: String(rec.at || "").slice(0, 10), label: insiders.has(pid) ? "Verified buyer · works with Kalpa Labs" : "Verified buyer" }))
    .sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0));
}

// Average of the shown reviews, one decimal (4.25 -> 4.3), or null when none are shown.
export function summary(shown) {
  const count = shown.length;
  if (!count) return { count: 0, average: null };
  const sum = shown.reduce((s, r) => s + r.rating, 0);
  return { count, average: Math.round((sum / count) * 10 + 1e-9) / 10 };
}

export async function listPublic(store, product, env = process.env) {
  const prefix = `r/${product}/`;
  let keys = [];
  try { keys = ((await store.list({ prefix })).blobs || []).map((b) => b.key).filter((k) => okPid(k.slice(prefix.length))).slice(0, LIST_CAP); }
  catch { keys = []; }
  const entries = await Promise.all(keys.map(async (k) => ({ pid: k.slice(prefix.length), rec: await readRec(store, k) })));
  const reviews = publish(entries, env);
  return { product, ...summary(reviews), reviews };
}
