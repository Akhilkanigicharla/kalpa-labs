// Paid unlock for Chart Story Pro. Same flow and code as Kalpa Photo Studio's unlock.mjs (02-jobcard/apps/photo-studio,
// 12 Dec 2026), copied because each app is served from its own folder: the pay page (/apps/pay/chartstory-pro-in/ or -intl/)
// saves a server-signed unlock in this browser ("kalpa-unlock:chartstory-pro"); the app counts it as paid only after
// POST /apps/api/unlock says yes, and "Restore with payment ID" asks POST /apps/api/restore for it again.
export const ITEM = 'chartstory-pro';
export const PAY = { in: '/apps/pay/chartstory-pro-in/', intl: '/apps/pay/chartstory-pro-intl/' };
export const CHECK = '/apps/api/unlock';
export const RESTORE = '/apps/api/restore';
const KEY = (item) => 'kalpa-unlock:' + item;
export const PID = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/;   // Razorpay, PayPal (pp_) or Dodo (dd_): the same list as _apps/sales.mjs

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
  if (!PID.test(pid)) return { ok: false, message: 'A payment ID starts with pay_ (in the email Razorpay sent you) or pp_ (shown after a PayPal payment).' };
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
