// POST /apps/api/move-mail {unlock} : mails the buyer a private link that opens the paid app on another device (move.mjs, kind
// "mail"). The address is the one on the payment: the server asks the payment company for it, hands it to our mailer and keeps
// nothing but the number of mails sent (3 at most for one payment). The browser never sees the address, only that a mail went.
// Off until APP_MAIL_ON=yes and the kit mailer with its app part is in place (03-kits/delivery/kit-mailer.gs, KIT_MAIL_URL).
import { json, readJson, limited, keys, rzp, byUnlock, checkUnlock, log } from "./pay-core.mjs";
import { paypalKeys, getCapture, getPaypalOrder } from "./paypal.mjs";
import { mailTicket, take, unlockAsk } from "./move.mjs";
import { mailOn as mailer } from "../_kits/deliver.mjs";

export const MAILS = 3;
const EMAIL = /^[^\s@<>()",;:]{1,64}@[a-z0-9.-]{3,190}$/i;
// In: the environment. Out: true when the mail to buyers is switched on and the mailer is set up.
export const appMailOn = (env) => env.APP_MAIL_ON === "yes" && mailer(env);

// The buyer's address as the payment company has it, or "".
async function addressOf(pid, { env, fetchImpl }) {
  if (pid.startsWith("pay_") && keys(env)) {
    const r = await rzp(`/payments/${pid}`, keys(env), { fetchImpl });
    const e = String((r.ok && r.j.email) || "");
    return EMAIL.test(e) && !/@razorpay\.com$/i.test(e) ? e : ""; // Razorpay fills in void@razorpay.com when the buyer gave none
  }
  const k = pid.startsWith("pp_") && paypalKeys(env);
  if (!k) return "";
  const c = await getCapture(k, pid.slice(3), { fetchImpl });
  const ids = c.ok && c.capture.supplementary_data && c.capture.supplementary_data.related_ids;
  const o = ids ? await getPaypalOrder(k, String(ids.order_id || ""), { fetchImpl }) : { ok: false };
  return o.ok && EMAIL.test(o.email) ? o.email : "";
}

// In: the request {unlock}. Out: {sent: true}, or {sent: false, reason: "off" | "no_email" | "enough" | "failed"}.
export async function moveMail(req, { env = process.env, fetchImpl = fetch, ip, now = Date.now(), store = null } = {}) {
  if (req.method !== "POST") return json(405, { error: "Use POST." });
  if (limited(ip, Date.now(), "mail", 5)) return json(429, { error: "Too many tries. Please wait a minute and try again." });
  if (!appMailOn(env)) return json(200, { sent: false, reason: "off" });
  const b = await readJson(req), u = b && b.unlock;
  const ok = await checkUnlock(unlockAsk(u), { env, ip, now, store, fetchImpl });
  if (!(await ok.clone().json()).ok) return ok.status === 200 ? json(403, { error: "This browser has no paid unlock to send." }) : ok;
  const to = await addressOf(u.pid, { env, fetchImpl });
  if (!to) return json(200, { sent: false, reason: "no_email" });
  const counted = await take(`mails:${u.pid}`, MAILS, store).catch(() => false /* without a count, nothing is mailed */);
  if (!counted) return json(200, { sent: false, reason: "enough" });
  const sent = await send({ to, app: byUnlock(u.item).app_name, link: mailTicket(env, u, now), pid: u.pid }, { env, fetchImpl });
  log("move_mail", { item: u.item, pid: u.pid, status: sent ? 200 : 502 });
  return json(200, sent ? { sent: true } : { sent: false, reason: "failed" });
}

// The mailer writes the words itself from these facts, so the secret alone can't make it send any other text.
async function send(facts, { env, fetchImpl }) {
  try {
    const r = await fetchImpl(String(env.KIT_MAIL_URL).trim(), { method: "POST", redirect: "follow", headers: { "content-type": "application/json" },
      signal: AbortSignal.timeout(8000), body: JSON.stringify({ secret: String(env.KIT_MAIL_SECRET).trim(), kind: "app-link", ...facts }) });
    const j = await r.json().catch(() => null /* not our mailer's answer: counts as not sent */);
    return !!(r.ok && j && j.ok === true);
  } catch { return false; /* no answer in time: the page says it was not sent */ }
}
