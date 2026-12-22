/* Naming kit purchase check (22 Dec 2026). The only part of Kalpa Jyotish that goes online.
   The Kalpa site's pay page saves a server-signed receipt in this browser after the payment:
   localStorage "kalpa-unlock:naming-kit" = {item, pid, exp, sig}. Only the Kalpa server holds the signing secret, so the kit
   opens only when POST /apps/api/unlock says yes. What leaves the phone: that receipt (item, payment ID, end date, signature),
   or a payment ID the buyer types to restore it. Never the birth date, time or place, never names or language choices.
   No receipt stored means no network call at all. Same server routes as Kalpa Photo Studio (00-hq/site/netlify/functions). */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.JyotishUnlock = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const ITEM = 'naming-kit', KEY = 'kalpa-unlock:naming-kit';
  const CHECK = '/apps/api/unlock', RESTORE = '/apps/api/restore';
  const PID = /^(pay_|pp_)[A-Za-z0-9]{6,40}$/; // Razorpay (India) or PayPal (outside India)

  // The stored receipt, if it has the right shape. Shape alone never means paid.
  function readStored(storage) {
    let raw = null;
    try { raw = storage && storage.getItem(KEY); } catch { raw = null; }
    if (!raw) return null;
    let u;
    try { u = JSON.parse(raw); } catch { return null; }
    const ok = u && u.item === ITEM && PID.test(String(u.pid)) && /^[a-f0-9]{64}$/.test(String(u.sig))
      && Number.isSafeInteger(u.exp) && u.exp >= 0;
    return ok ? { item: u.item, pid: u.pid, exp: u.exp, sig: u.sig } : null;
  }

  async function post(fetchImpl, url, body) {
    const signal = typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(15000) : undefined;
    const r = await fetchImpl(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
      credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer', signal });
    let j = {};
    try { j = await r.json(); } catch { j = {}; }
    return { status: r.status, j };
  }

  /* {paid:true} after the server's yes. Otherwise paid:false and why: none (no receipt here), expired, refunded,
     refused (made up or edited), off (server check not switched on), offline (could not reach Kalpa). */
  async function check(storage, opts) {
    const o = opts || {}, fetchImpl = o.fetchImpl || (typeof fetch === 'function' ? fetch : null), now = o.now || Date.now();
    const u = readStored(storage);
    if (!u) return { paid: false, why: 'none' };
    if (u.exp && u.exp <= now) return { paid: false, why: 'expired' };
    if (!fetchImpl) return { paid: false, why: 'offline' };
    let r;
    try { r = await post(fetchImpl, CHECK, { unlock: u }); } catch { return { paid: false, why: 'offline' }; }
    if (r.status === 503) return { paid: false, why: 'off' };
    if (r.status !== 200) return { paid: false, why: r.status === 400 ? 'refused' : 'offline' };
    if (r.j.ok === true && r.j.item === ITEM && r.j.exp === u.exp) return { paid: true, why: '' };
    if (r.j.expired) return { paid: false, why: 'expired' };
    if (r.j.refunded) return { paid: false, why: 'refunded' };
    return { paid: false, why: 'refused' };
  }

  /* Restore with a payment ID (new phone, cleared data). {ok:true} once the receipt is saved here, else ok:false and why:
     badId, offline, storage (browser would not save), pending (payment still confirming), refunded, off, notFound. */
  async function restore(storage, paymentId, opts) {
    const o = opts || {}, fetchImpl = o.fetchImpl || (typeof fetch === 'function' ? fetch : null);
    const pid = String(paymentId || '').trim();
    if (!PID.test(pid)) return { ok: false, why: 'badId' };
    if (!fetchImpl) return { ok: false, why: 'offline' };
    let r;
    try { r = await post(fetchImpl, RESTORE, { payment_id: pid, unlocks: ITEM }); } catch { return { ok: false, why: 'offline' }; }
    if (r.status === 200 && r.j.paid && r.j.unlock && r.j.unlock.item === ITEM) {
      try { storage.setItem(KEY, JSON.stringify(r.j.unlock)); } catch { return { ok: false, why: 'storage' }; }
      return { ok: true };
    }
    const why = { 202: 'pending', 410: 'refunded', 503: 'off' }[r.status] || (r.status === 429 || r.status >= 500 ? 'offline' : 'notFound');
    return { ok: false, why };
  }

  return { ITEM, KEY, CHECK, RESTORE, PID, readStored, check, restore };
});
