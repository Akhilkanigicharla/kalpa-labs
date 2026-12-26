// Family pack: which lessons are free, which need the pack, and the paid unlock check.
// Catalog item "kids-pack" (00-hq/site/netlify/functions/_apps/catalog.json, $9.99 approved 12 Dec 2026) promises
// "Every Telugu and Hindi lesson for your family on this device. One payment, no subscription, no account."
// So the pack is the rest of the lessons already in data/te.json and data/hi.json; the free lessons stay fully usable.
//
// Unlock: same loop as Photo Studio (02-jobcard/apps/photo-studio/unlock.mjs). The Kalpa pay page (/apps/pay/kids-pack/)
// saves a server-signed unlock in this browser, localStorage "kalpa-unlock:kids-pack" = {item, pid, exp, sig}. The app
// sends only that stored unlock to POST /apps/api/unlock (never the child's progress, name or voice) and counts it as paid
// only when the server says yes. Offline: an unlock the server has already confirmed on this device keeps the pack open
// until the next check online ("kalpa-unlock-ok:kids-pack" holds the confirmed signature); any later "no" closes it again.

export const ITEM = 'kids-pack';                 // catalog "unlocks", also the catalog id
export const PAY_URL = '/apps/pay/kids-pack/';    // the shared Kalpa pay page (18+ tick, Terms, Refunds)
export const PRICE = { amount: 999, currency: 'USD', label: '$9.99' };
export const CHECK = '/apps/api/unlock';
export const RESTORE = '/apps/api/restore';
// Switch the lock on together with catalog.json "on_sale": true for kids-pack (a test keeps the two the same).
// While it is false nobody can buy the pack, so every lesson stays open.
export const PAYWALL_ON = false;
// Free for every family: both alphabets and three everyday themes. Ids are lesson ids from src/lessons.js.
export const FREE_LESSONS = ['vowels', 'consonants', 'family', 'greetings', 'numbers'];

const KEY = 'kalpa-unlock:' + ITEM;
const OK_KEY = 'kalpa-unlock-ok:' + ITEM;
export const SEEN_KEY = 'kalpa-unlock-seen:' + ITEM;
export const PID = /^(pay_|pp_)[A-Za-z0-9]{6,40}$/;   // Razorpay (India) or PayPal (outside India, pp_ + capture ID)

const get = (s, k) => { try { return s ? s.getItem(k) : null; } catch { return null; } };
const set = (s, k, v) => { try { s && s.setItem(k, v); return true; } catch { return false; } };
const del = (s, k) => { try { s && s.removeItem(k); } catch { /* private mode */ } };

// ---------- which lessons are open ----------
// access = { paywall: boolean, paid: boolean }. Lesson "review" (Practice today) is always open: it only holds cards
// from lessons the child could already open.
export function isOpen(lessonId, access) {
  if (!access || !access.paywall || access.paid) return true;
  return lessonId === 'review' || FREE_LESSONS.includes(lessonId);
}
export const openLessons = (lessons, access) => lessons.filter(l => isOpen(l.id, access));
export const lockedLessons = (lessons, access) => lessons.filter(l => !isOpen(l.id, access));

// Preview the lock without paying anything (?pack=preview): it only ever closes lessons, never opens them.
export function paywallFor(search = '') {
  return PAYWALL_ON || /(?:^|[?&])pack=preview(?:&|$)/.test(String(search));
}

// ---------- the stored unlock ----------
// The stored unlock, if it has the right shape. Shape alone never means paid.
export function readStored(storage) {
  const raw = get(storage, KEY);
  if (!raw) return null;
  let u;
  try { u = JSON.parse(raw); } catch { return null; }
  const ok = u && u.item === ITEM && PID.test(String(u.pid)) && /^[a-f0-9]{64}$/.test(String(u.sig))
    && Number.isSafeInteger(u.exp) && u.exp >= 0;
  return ok ? { item: u.item, pid: u.pid, exp: u.exp, sig: u.sig } : null;
}

// For the first paint only: was this exact unlock confirmed by the server on this device before? The server check
// that follows decides.
export function confirmedBefore(storage, now = Date.now()) {
  const u = readStored(storage);
  return !!(u && (!u.exp || u.exp > now) && get(storage, OK_KEY) === u.sig);
}

async function postJson(fetchImpl, url, body) {
  const r = await fetchImpl(url, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
    signal: typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(15000) : undefined });
  let j = {};
  try { j = await r.json(); } catch { j = {}; }
  return { status: r.status, j };
}

// {paid, pid} after the server's yes, or after an earlier yes when the server cannot be reached (offline: true).
// Otherwise paid:false with why: none (nothing stored), expired, refunded, refused (made up or edited), off (unlock
// checks not switched on yet), offline (could not reach the server and no earlier yes on this device).
export async function checkUnlock(storage, { fetchImpl = globalThis.fetch, now = Date.now() } = {}) {
  const u = readStored(storage);
  if (!u) { del(storage, OK_KEY); return { paid: false, why: 'none' }; }
  if (u.exp && u.exp <= now) { del(storage, OK_KEY); return { paid: false, why: 'expired', pid: u.pid }; }
  const before = get(storage, OK_KEY) === u.sig;
  const unsure = why => (before ? { paid: true, pid: u.pid, offline: true, why } : { paid: false, why, pid: u.pid });
  let r;
  try { r = await postJson(fetchImpl, CHECK, { unlock: u }); } catch { return unsure('offline'); }
  if (r.status === 503) return unsure('off');
  if (r.status !== 200 && r.status !== 400) return unsure('offline');
  if (r.status === 200 && r.j.ok === true && r.j.item === u.item && r.j.exp === u.exp) {
    set(storage, OK_KEY, u.sig);
    return { paid: true, pid: u.pid };
  }
  del(storage, OK_KEY);
  if (r.j.expired) return { paid: false, why: 'expired', pid: u.pid };
  if (r.j.refunded) return { paid: false, why: 'refunded', pid: u.pid };
  return { paid: false, why: 'refused', pid: u.pid };
}

// Restore with a payment ID: {ok:true, unlock} (saved in this browser) or {ok:false, message} in plain words.
export async function restoreUnlock(storage, paymentId, { fetchImpl = globalThis.fetch } = {}) {
  const pid = String(paymentId || '').trim();
  if (!PID.test(pid)) return { ok: false, message: 'A payment ID starts with pp_ (shown after a PayPal payment) or pay_ (in the email Razorpay sent you).' };
  let r;
  try { r = await postJson(fetchImpl, RESTORE, { payment_id: pid, unlocks: ITEM }); } catch {
    return { ok: false, message: 'Could not reach Kalpa Labs. Check your internet and tap Restore again.' };
  }
  if (r.status === 200 && r.j.paid && r.j.unlock && r.j.unlock.item === ITEM) {
    if (!set(storage, KEY, JSON.stringify(r.j.unlock))) {
      return { ok: false, message: 'This browser would not save the unlock (private mode?). Open the app in a normal tab and try again.' };
    }
    return { ok: true, unlock: r.j.unlock };
  }
  return { ok: false, message: r.j.error || r.j.message || 'We could not restore it just now. Please try again in a minute.' };
}

// One plain sentence for the grown-ups screen.
export function statusLine(st, { paywall }) {
  if (!st) return 'Checking the family pack on this device...';
  if (st.paid) return st.offline
    ? 'Family pack unlocked on this device. It was checked before; it is checked again next time you are online.'
    : 'Family pack unlocked on this device. Every Telugu and Hindi lesson is open.';
  if (!paywall) return 'The family pack opens soon, once a native speaker has checked every word. Until then every lesson is open.';
  return {
    offline: 'The family pack could not be checked just now (no internet?). Connect and tap Check again.',
    off: 'The family pack could not be checked just now. Please try again later.',
    expired: 'The family pack on this device has ended.',
    refunded: 'This payment was refunded, so the family pack has ended on this device.',
    refused: 'The unlock saved on this device is not valid. If you paid, restore it below with your payment ID.',
  }[st.why] || 'Not bought on this device yet.';
}
