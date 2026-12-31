// A paid app on another phone or a cleared browser, with one tap and nothing to type.
//   POST /apps/api/move-link {unlock}   a browser that has the app paid for asks for a link; shown there as a QR code.
//                                       It works once and only for 15 minutes.
//   POST /apps/api/move-open {ticket}   the other device shows the ticket and gets the same signed unlock.
//   GET  /apps/open/                    the page the link opens. The ticket sits after the # of the address, which browsers never
//                                       send, so it stays out of server logs, and opening a preview of the link uses nothing up.
// The mailed link (mailTicket) is the same ticket with 3 uses in 30 days. We never keep the address: the payment company gives it
// to the server for the one mail (webhook or capture), and only the count of uses is stored.
// Tickets are signed (claim.mjs), carry a random number of 144 bits, and stop with a refund, like the unlock itself.
import { randomBytes } from "node:crypto";
import { json, readJson, limited, unlockKey, unlockSig, byUnlock, checkUnlock, log, SUPPORT } from "./pay-core.mjs";
import { makeTicket, readTicket } from "./claim.mjs";
import { PID, isEnded } from "./sales.mjs";

const MIN = 60_000, DAY = 86400000;
export const KINDS = { qr: { uses: 1, ms: 15 * MIN }, mail: { uses: 3, ms: 30 * DAY } };
export const DEVICES = 10; // devices one payment can be opened on through links, in all
const ORIGIN = "https://kalpalabs.dpdns.org";
const memo = new Map(); // used when there is no store (tests), and as a first look

const ticketUrl = (t, origin) => `${origin}/apps/open/#${t}`;
// In: the unlock key, a paid unlock, "qr" or "mail". Out: the signed ticket.
export function newTicket(key, u, kind, now = Date.now()) {
  return makeTicket(key, { k: kind, i: u.item, p: u.pid, e: u.exp, t: now + KINDS[kind].ms, n: randomBytes(18).toString("base64url") });
}
// In: the environment and a paid unlock. Out: the whole address that goes in the mail.
export const mailTicket = (env, unlock, now, origin = ORIGIN) => ticketUrl(newTicket(unlockKey(env), unlock, "mail", now), origin);

// The same question the app itself asks: is this unlock ours, paid and not refunded?
export const unlockAsk = (unlock, origin = ORIGIN) =>
  new Request(`${origin}/apps/api/unlock`, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ unlock }) });

// In: the request {unlock}. Out: {url, until}, or {error}.
export async function moveLink(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null, origin = ORIGIN } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "move", 10)) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  const b = await readJson(req);
  const r = await checkUnlock(unlockAsk(b && b.unlock, origin), { env, ip, now, store, fetchImpl });
  if (!(await r.clone().json()).ok) return r.status === 200 ? json(403, { error: "This browser has no paid unlock to share." }) : r;
  log("move_link", { item: b.unlock.item, pid: b.unlock.pid, status: 200 });
  return json(200, { url: ticketUrl(newTicket(unlockKey(env), b.unlock, "qr", now), origin), until: now + KINDS.qr.ms });
}

// Counts one use under a name, and says whether it was still allowed. The same browser (who) asking again, because the answer got
// lost on the way, is not a second use. With a store the write only counts when nobody else wrote in between (Netlify Blobs
// onlyIfNew / onlyIfMatch), so two phones can't both take the last use.
export async function take(name, max, store, who = "") {
  const add = (was) => {
    const all = was ? String(was).split(",") : [];
    if (who && all.includes(who)) return "again";
    return all.length < max ? [...all, who || randomBytes(6).toString("hex")].join(",") : "";
  };
  if (!store) {
    const next = add(memo.get(name));
    if (next && next !== "again") memo.set(name, next);
    return !!next;
  }
  for (let i = 0; i < 4; i++) {
    const was = await store.getWithMetadata(name), next = add(was && was.data);
    if (!next || next === "again") return !!next;
    const w = await store.set(name, next, was ? { onlyIfMatch: was.etag } : { onlyIfNew: true });
    if (w.modified) return true;
  }
  return false;
}

const whole = (t) => Number.isSafeInteger(t.e) && Number.isSafeInteger(t.t) && /^[\w-]{24}$/.test(String(t.n));
const good = (t) => t && typeof t === "object" && Object.hasOwn(KINDS, String(t.k)) && byUnlock(t.i) && PID.test(String(t.p)) && whole(t);

// Why a well-signed ticket can't open the app any more, or "".
async function over(t, now, store) {
  if (t.t <= now)
    return t.k === "qr" ? "This code has ended. Make a new one on the device where you paid." : `This link has ended. Write to ${SUPPORT} for a new one.`;
  if (t.e && t.e <= now) return "The paid time for this app has ended.";
  if (await isEnded(t.p, store)) return `This payment was refunded, so it no longer opens the app. Questions? Write to ${SUPPORT}.`;
  return "";
}
// Counts this use. Out: why it was one too many, or "".
async function used(t, who, store) {
  if (!await take(`open:${t.n}`, KINDS[t.k].uses, store, who))
    return t.k === "qr" ? "This code was already used. Make a new one on the device where you paid."
      : `This link was already used ${KINDS.mail.uses} times. Write to ${SUPPORT} for a new one.`;
  if (!await take(`devices:${t.p}`, DEVICES, store, who))
    return `This payment is already open on ${DEVICES} devices. Write to ${SUPPORT} and we will sort it out.`;
  return "";
}

// In: the request {ticket, device}. Out: {paid, unlock, back, app_name}, or {error}.
export async function moveOpen(req, { env = process.env, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "open", 10)) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  const key = unlockKey(env), b = (await readJson(req)) || {}, t = key ? readTicket(key, b.ticket) : null;
  if (!key) return json(503, { error: "This is not switched on yet." });
  if (!good(t)) return json(400, { error: "This link is not complete. Open it again from the message, or make a new code on the device where you paid." });
  try {
    const no = await over(t, now, store) || await used(t, /^[0-9a-f]{32}$/.test(String(b.device)) ? b.device : "", store);
    if (no) return json(410, { error: no });
  } catch {
    return json(503, { error: "We could not check this link just now. Please try again in a minute." }); // no count, no unlock
  }
  const unlock = { item: t.i, pid: t.p, exp: t.e }, item = byUnlock(t.i);
  unlock.sig = unlockSig(unlock, key);
  log("move_open", { item: t.i, pid: t.p, status: 200 });
  return json(200, { paid: true, unlock, back: item.app, app_name: item.app_name });
}
// For the tests: in nothing, out nothing; every count starts again.
export const _reset = () => memo.clear();
