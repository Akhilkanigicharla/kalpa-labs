// What a dynamic code may point to, and what names and labels may look like. Every check here has a test.
import { HttpError } from "./http.js";

const SCHEMES = new Set(["https:", "http:", "upi:", "tel:", "mailto:"]);
const RESERVED = new Set(["api", "admin", "app", "www", "report", "health", "static", "assets", "r", "s", "robots.txt", "favicon.ico"]);
const MAX_URL = 2048;

function privateHost(host) {
  const h = host.replace(/^\[|\]$/g, "").toLowerCase();
  if (h === "localhost" || h.endsWith(".localhost") || h.endsWith(".local") || h.endsWith(".internal") || h.endsWith(".arpa")) return true;
  const v4 = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(h);
  if (v4) {
    const [a, b] = [Number(v4[1]), Number(v4[2])];
    return a === 0 || a === 10 || a === 127 || (a === 169 && b === 254) || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168) || (a === 100 && b >= 64 && b <= 127) || a >= 224;
  }
  if (h.includes(":")) return h === "::1" || h === "::" || h.startsWith("fc") || h.startsWith("fd") || h.startsWith("fe80") || h.startsWith("::ffff:");
  return !h.includes("."); // single-label names only exist on private networks
}

export function cleanTarget(raw, env = {}) {
  let s = String(raw ?? "").normalize("NFC").trim();
  if (!s) throw new HttpError(400, "target_empty", "Add the link the code should open.");
  if (s.length > MAX_URL) throw new HttpError(400, "target_long", "That link is too long (2,048 characters at most).");
  if (/[\u0000-\u001f\u007f\s]/.test(s)) throw new HttpError(400, "target_bad", "Links can't contain spaces or hidden characters.");
  if (!/^[a-z][a-z0-9+.-]*:/i.test(s)) s = `https://${s}`;
  let u;
  try { u = new URL(s); } catch { throw new HttpError(400, "target_bad", "That doesn't look like a link (example: kalpalabs.in/menu)."); }
  if (!SCHEMES.has(u.protocol)) throw new HttpError(400, "target_scheme", "Codes can open web links, UPI payments, phone numbers or email only.");
  if (u.protocol === "http:" || u.protocol === "https:") {
    if (u.username || u.password) throw new HttpError(400, "target_creds", "Links with a user name or password inside can't be used.");
    if (privateHost(u.hostname)) throw new HttpError(400, "target_private", "That link points to a private network, so phones outside it can't open it.");
    const short = env.SHORT_ORIGIN ? new URL(env.SHORT_ORIGIN).hostname : "";
    if (short && u.hostname === short) throw new HttpError(400, "target_loop", "A code can't point to another Kalpa QR short link.");
    const blocked = String(env.BLOCKED_HOSTS || "").split(",").map((x) => x.trim().toLowerCase()).filter(Boolean);
    if (blocked.some((b) => u.hostname === b || u.hostname.endsWith(`.${b}`))) throw new HttpError(400, "target_blocked", "That website is blocked here because it was reported for fraud.");
  }
  if (u.protocol === "upi:" && !/^upi:\/\/pay\?/.test(u.href)) throw new HttpError(400, "target_bad", "UPI links start with upi://pay?pa=...");
  if (u.protocol === "upi:" && !/[?&]pa=[^&@]+@[^&]+/.test(u.href)) throw new HttpError(400, "target_bad", "A UPI link needs a UPI ID (pa=name@bank).");
  return u.href;
}

export function cleanLabel(raw) {
  const s = String(raw ?? "").normalize("NFC").replace(/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g, "").trim();
  return [...s].slice(0, 80).join(""); // by code point, so emoji and Indian scripts aren't cut in half
}

export function cleanSlug(raw) {
  const s = String(raw ?? "").trim().toLowerCase();
  if (!/^[a-z0-9](?:[a-z0-9-]{1,30}[a-z0-9])$/.test(s) || s.includes("--")) {
    throw new HttpError(400, "slug_bad", "Use 3 to 32 letters, numbers or single hyphens.");
  }
  if (RESERVED.has(s)) throw new HttpError(409, "slug_taken", "That name is taken. Try another.");
  return s;
}

export const isSlugish = (s) => /^[A-Za-z0-9-]{3,32}$/.test(s);
