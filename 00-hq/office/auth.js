// Who may look: only Akhil. The address itself answers 404 until a device has opened his private door address once. A one-time link and code go to his private Telegram chat; the browser then keeps a 30-day session.
// Links, codes and sessions are stored only as SHA-256 hashes, so a copy of the database opens nothing.
const LINK_SEC = 600, SESSION_SEC = 30 * 86400, enc = new TextEncoder(), ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
const now = () => Math.floor(Date.now() / 1000);
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
export const hash = async s => hex(await crypto.subtle.digest("SHA-256", enc.encode(s)));
const secret = () => hex(crypto.getRandomValues(new Uint8Array(32)));
const code = () => [...crypto.getRandomValues(new Uint8Array(8))].map(x => ALPHABET[x % 32]).join("");
export const cookie = (value, age) => `__Host-office=${value}; Path=/; Max-Age=${age}; HttpOnly; Secure; SameSite=Lax`;
export const door = () => "__Host-door=1; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax"; // this device has been here with his address
export const knowsDoor = req => /(?:^|;\s*)__Host-door=1(?:;|$)/.test(req.headers.get("cookie") || "");
const mine = req => (/(?:^|;\s*)__Host-office=([0-9a-f]{64})(?:;|$)/.exec(req.headers.get("cookie") || "") || [])[1];

export const log = (env, what, detail = "") => env.DB.prepare("INSERT INTO office_log(at,what,detail) VALUES(?,?,?)").bind(now(), what, String(detail).slice(0, 300)).run();
const count = async (env, what, sec) => (await env.DB.prepare("SELECT COUNT(*) AS n FROM office_log WHERE what=? AND at>?").bind(what, now() - sec).first()).n;

export async function signedIn(req, env) {
  const t = mine(req); if (!t) return false;
  return !!await env.DB.prepare("SELECT 1 AS ok FROM office_sessions WHERE hash=? AND until>?").bind(await hash(t), now()).first();
}

// The page always says the same thing, so a stranger learns nothing; the limits stop anyone from flooding his Telegram.
export async function sendLink(env, origin, send = fetch) {
  if (await count(env, "link", 60) >= 1 || await count(env, "link", 3600) >= 5 || await count(env, "link", 86400) >= 15) return false;
  await log(env, "link");
  const token = secret(), c = code();
  await env.DB.batch([
    env.DB.prepare("DELETE FROM office_links WHERE made<?").bind(now() - LINK_SEC),
    env.DB.prepare("DELETE FROM office_sessions WHERE until<?").bind(now()),
    env.DB.prepare("INSERT INTO office_links(link_hash,code_hash,made) VALUES(?,?,?)").bind(await hash(token), await hash(c), now()),
  ]);
  const text = `Your office page\n\nOpen it on this device (works once, for 10 minutes):\n${origin}/open#${token}\n\nOr type this code on the sign-in page of another device: ${c.slice(0, 4)} ${c.slice(4)}\n\nDidn't ask for this? Ignore it: nobody gets in without it.`;
  const r = await send(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ chat_id: env.CEO_CHAT_ID, text, link_preview_options: { is_disabled: true } }) });
  return r.ok;
}

// Takes the link's token or the typed code. Each works once. Ten wrong codes in ten minutes stop code typing; the link still works.
export async function open(env, { token, typed }) {
  if (!token && await count(env, "wrong code", LINK_SEC) >= 10) return null;
  const clean = String(typed || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
  const [column, value] = /^[0-9a-f]{64}$/.test(token || "") ? ["link_hash", token] : clean.length === 8 ? ["code_hash", clean] : [];
  const hit = column && await env.DB.prepare(`UPDATE office_links SET used=1 WHERE ${column}=? AND used=0 AND made>? RETURNING link_hash`).bind(await hash(value), now() - LINK_SEC).first();
  if (!hit) { await log(env, token ? "wrong link" : "wrong code"); return null; }
  const session = secret();
  await env.DB.prepare("INSERT INTO office_sessions(hash,made,until) VALUES(?,?,?)").bind(await hash(session), now(), now() + SESSION_SEC).run();
  await log(env, "signed in");
  return cookie(session, SESSION_SEC);
}

export async function signOut(env) { await env.DB.prepare("DELETE FROM office_sessions").run(); await log(env, "signed out"); return cookie("", 0); }

export function bearer(req, key) { // the brain's key, compared in constant time; no key set means nothing is accepted
  const got = (req.headers.get("authorization") || "").replace(/^Bearer /, ""); if (!key || key.length < 32 || got.length !== key.length) return false;
  let diff = 0; for (let i = 0; i < key.length; i++) diff |= got.charCodeAt(i) ^ key.charCodeAt(i); return diff === 0;
}
