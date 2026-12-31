// Signed notes the server hands out and later believes: nothing is stored, the signature is the proof.
//   claim   given with every new order; the browser that started the payment shows it to finish that payment on its next visit
//   ticket  opens a paid app on another device (move.mjs)
// Signed with the unlock key (APP_UNLOCK_SECRET), each kind under its own label, so one can never pass for the other.
import { createHmac, timingSafeEqual } from "node:crypto";

const DAY = 86400000;
export const CLAIM_DAYS = 30;
const mac = (key, label, text) => createHmac("sha256", key).update(`${label}|${text}`).digest("base64url");
function same(a, b) {
  const x = Buffer.from(String(a)), y = Buffer.from(String(b));
  return x.length === y.length && timingSafeEqual(x, y);
}

export function makeClaim(key, provider, order, now = Date.now()) {
  const at = now.toString(36);
  return `${at}.${mac(key, "kalpa-order-claim-v1", `${provider}|${order}|${at}`)}`;
}
// When this claim was made (milliseconds), or 0 when it is not ours, not for this order, or older than CLAIM_DAYS.
export function claimTime(key, provider, order, claim, now = Date.now()) {
  const [at, sig, more] = String(claim || "").split(".");
  if (more !== undefined || !/^[0-9a-z]{8,9}$/.test(at) || !same(mac(key, "kalpa-order-claim-v1", `${provider}|${order}|${at}`), sig)) return 0;
  const made = parseInt(at, 36);
  return made <= now + 60_000 && now - made < CLAIM_DAYS * DAY ? made : 0;
}

export function makeTicket(key, data) {
  const body = Buffer.from(JSON.stringify(data)).toString("base64url");
  return `${body}.${mac(key, "kalpa-open-ticket-v1", body)}`;
}
export function readTicket(key, ticket) {
  const [body, sig, more] = String(ticket || "").slice(0, 600).split(".");
  if (more !== undefined || !body || !same(mac(key, "kalpa-open-ticket-v1", body), sig)) return null;
  try { return JSON.parse(Buffer.from(body, "base64url").toString("utf8")); } catch { return null; }
}
