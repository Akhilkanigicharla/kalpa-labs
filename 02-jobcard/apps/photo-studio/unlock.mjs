// Paid unlock for Kalpa Photo Studio (Akhil, 12 Dec 2026: ₹99 / $4.99). The Kalpa site's pay page (/apps/pay/photo-in/) saves a
// server-signed unlock in this browser after Razorpay confirms the payment: localStorage "kalpa-unlock:photo" = {item, pid, exp, sig}.
// The signature is an HMAC made with a secret that only the Kalpa server holds, so this app cannot check it alone: it sends the
// stored unlock (never a photo) to POST /apps/api/unlock and counts it as paid only when the server says yes (audit 17 Dec 2026:
// a hand-typed unlock used to give clean photos for ever). "Restore with payment ID" asks the server for the same unlock again.
export const ITEM = 'photo';
export const PAY = { in: '/apps/pay/photo-in/', intl: '/apps/pay/photo-intl/' };
export const CHECK = '/apps/api/unlock';
export const RESTORE = '/apps/api/restore';
const KEY = (item) => 'kalpa-unlock:' + item;
export const PID = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/;   // Razorpay (India), PayPal (pp_ + capture ID) or Dodo (dd_), same as the site's sales.mjs

// The stored unlock, if it has the right shape. Shape alone never means paid.
export function readStored(storage, item = ITEM) {
  let raw = null;
  try { raw = storage && storage.getItem(KEY(item)); } catch { raw = null; }
  if (!raw) return null;
  let u;
  try { u = JSON.parse(raw); } catch { return null; }
  const ok = u && u.item === item && PID.test(String(u.pid)) && /^[a-f0-9]{64}$/.test(String(u.sig))
    && Number.isSafeInteger(u.exp) && u.exp >= 0;
  return ok ? { item: u.item, pid: u.pid, exp: u.exp, sig: u.sig } : null;
}

async function postJson(fetchImpl, url, body) {
  const r = await fetchImpl(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
    signal: typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(15000) : undefined });
  let j = {};
  try { j = await r.json(); } catch { j = {}; }
  return { status: r.status, j };
}

// {paid, until, pid} after the server's yes. Otherwise paid:false with why: none (nothing stored), expired, refused (made up or
// edited), off (server unlocks not switched on yet), offline (could not reach the server: try again online).
export async function checkUnlock(storage, { fetchImpl = globalThis.fetch, now = Date.now(), item = ITEM } = {}) {
  const u = readStored(storage, item);
  if (!u) return { paid: false, until: 0, why: 'none' };
  if (u.exp && u.exp <= now) return { paid: false, until: u.exp, why: 'expired', expired: true };
  let r;
  try { r = await postJson(fetchImpl, CHECK, { unlock: u }); } catch { return { paid: false, until: u.exp, why: 'offline', pid: u.pid }; }
  if (r.status === 503) return { paid: false, until: u.exp, why: 'off', pid: u.pid };
  if (r.status !== 200) return { paid: false, until: u.exp, why: r.status === 400 ? 'refused' : 'offline', pid: u.pid };
  if (r.j.ok === true && r.j.item === item && r.j.exp === u.exp) return { paid: true, until: u.exp, pid: u.pid };
  if (r.j.expired) return { paid: false, until: u.exp, why: 'expired', expired: true };
  if (r.j.refunded) return { paid: false, until: 0, why: 'refunded' };
  return { paid: false, until: 0, why: 'refused' };
}

// Restore with a payment ID: {ok:true, unlock} (saved in this browser) or {ok:false, message} in plain words.
export async function restoreUnlock(storage, paymentId, { fetchImpl = globalThis.fetch, item = ITEM } = {}) {
  const pid = String(paymentId || '').trim();
  if (!PID.test(pid)) return { ok: false, message: 'A payment ID starts with pay_ (in the email Razorpay sent you), or pp_ or dd_ (shown after a PayPal or Dodo payment).' };
  let r;
  try { r = await postJson(fetchImpl, RESTORE, { payment_id: pid, unlocks: item }); } catch {
    return { ok: false, message: 'Could not reach Kalpa. Check your internet and tap Restore again.' };
  }
  if (r.status === 200 && r.j.paid && r.j.unlock && r.j.unlock.item === item) {
    try { storage.setItem(KEY(item), JSON.stringify(r.j.unlock)); } catch {
      return { ok: false, message: 'This browser would not save the unlock (private mode?). Open the app in a normal tab and try again.' };
    }
    return { ok: true, unlock: r.j.unlock };
  }
  return { ok: false, message: r.j.error || r.j.message || 'We could not restore it just now. Please try again in a minute.' };
}

// Preview mark drawn over saved files until paid: repeated diagonal text, light enough to check the crop, strong enough not to submit.
export function markLayout(w, h) {
  const size = Math.max(14, Math.round(Math.min(w, h) / 12));
  const step = Math.round(size * 4.2);
  const rows = [];
  for (let y = -h; y < h * 2; y += step) rows.push(y);
  return { size, step, rows, angle: -Math.PI / 6, text: 'KALPA PREVIEW' };
}
