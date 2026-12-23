// Pro passes are bought on the shared Kalpa checkout (Razorpay in India, PayPal abroad; 00-hq/design/PAYMENTS.md).
// The browser hands us the signed unlock; we ask the checkout's own /apps/api/unlock whether it is real and running,
// then tie that payment to one account. A made-up or edited unlock never turns Pro on.
import { HttpError } from "./http.js";

const PID = /^[A-Za-z0-9_-]{6,64}$/;
const FOREVER = 8_640_000_000_000_000;

export async function claim(db, env, acct, body, { fetchImpl = fetch, now = Date.now() } = {}) {
  const u = { item: String(body.item ?? ""), pid: String(body.pid ?? ""), exp: Number(body.exp), sig: String(body.sig ?? "") };
  if (u.item !== env.PRO_ITEM || !PID.test(u.pid) || !Number.isSafeInteger(u.exp) || u.exp < 0 || !/^[a-f0-9]{64}$/.test(u.sig)) {
    throw new HttpError(400, "bad_unlock", "That isn't a Kalpa QR Pro unlock. Open the payment page again to restore it.");
  }
  let res; // the checkout reads {unlock:{item,pid,exp,sig}} (00-hq/site/netlify/functions/_apps/pay-core.mjs checkUnlock)
  try {
    res = await fetchImpl(env.UNLOCK_URL, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ unlock: u }), signal: AbortSignal.timeout(8000) });
  } catch {
    throw new HttpError(503, "check_down", "We couldn't check your payment just now. Your payment is safe; try again in a minute.");
  }
  const out = res.ok ? await res.json().catch(() => null) : null;
  if (!out || out.ok !== true || out.item !== env.PRO_ITEM) {
    if (out?.expired) throw new HttpError(410, "pass_ended", "That Pro pass has ended. Your codes keep working.");
    throw new HttpError(402, "not_paid", "We couldn't find that payment. If you paid, write to support with your payment ID.");
  }
  const taken = await db.prepare("SELECT account_id FROM passes WHERE pid = ?1").bind(u.pid).first();
  if (taken && taken.account_id !== acct.id) throw new HttpError(409, "used_elsewhere", "This payment already turned on Pro for another account key.");
  const until = u.exp === 0 ? FOREVER : u.exp;
  if (!taken) await db.prepare("INSERT INTO passes (pid, account_id, item, exp, claimed_at) VALUES (?1, ?2, ?3, ?4, ?5)").bind(u.pid, acct.id, u.item, u.exp, now).run();
  await db.prepare("UPDATE accounts SET pro_until = MAX(pro_until, ?1), pro_pid = ?2 WHERE id = ?3").bind(until, u.pid, acct.id).run();
  return { pro: true, pro_until: Math.max(Number(acct.pro_until) || 0, until) };
}
