// Paid unlock on this phone: the Kalpa site checkout saves it in this browser and the Kalpa server confirms it.
// Split out of app.js (tidy-code rule: files over 300 lines may only shrink).
import { checkUnlock, restoreUnlock, markLayout } from './unlock.mjs';

const $ = id => document.getElementById(id);
let store = null;
try { store = window.localStorage; } catch { store = null; }
let pay = { paid: false, until: 0, why: 'none' };
let payCheck = Promise.resolve(pay);
const fmt = ms => new Date(ms).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
export function refreshPay() {
  payCheck = checkUnlock(store).then(r => { pay = r; showPay(); return r; });
  return payCheck;
}
function showPay() {
  const u = pay;
  const unsure = u.why === 'offline' || u.why === 'off';
  $('payIn').hidden = u.paid || unsure;
  $('payIntl').hidden = u.paid || unsure;
  $('payRetry').hidden = !unsure;
  $('restoreBox').hidden = u.paid;
  $('payState').textContent = u.paid ? `Clean photos unlocked on this phone until ${fmt(u.until)}.`
    : u.expired ? `Your 30 days ended on ${fmt(u.until)}. Saved photos carry the preview mark again.`
    : unsure ? 'Your unlock could not be checked just now (no internet?). Saved photos carry the preview mark until it is. Connect and tap Check again.'
    : u.why === 'refunded' ? 'This payment was refunded, so saved photos carry the preview mark again.'
    : u.why === 'refused' ? 'The unlock saved on this phone is not valid. If you paid, restore it below with your payment ID.'
    : 'Free preview: saved photos carry a light "Kalpa preview" mark so you can check the crop first.';
  $('payBox').classList.toggle('paid', u.paid);
  // First time a new paid unlock shows here: a clear "Payment complete" moment with one next step (audit 17 Dec 2026, fix 5).
  let seen = null;
  try { seen = store && store.getItem('kalpa-unlock-seen:photo'); } catch { seen = null; }
  if (u.paid && seen !== u.pid) {
    $('doneWhat').textContent = `Clean photos and print sheets are unlocked on this phone until ${fmt(u.until)}.`;
    $('payDone').hidden = false; window.KlMotion?.confetti($('payDone')); // motion kit 4: payment done, once
    try { store.setItem('kalpa-unlock-seen:photo', u.pid); } catch { /* private mode */ }
    $('payDone').focus();
  } else if (!u.paid) $('payDone').hidden = true;
}
export async function restore() {
  const btn = $('restoreBtn');
  if (btn.disabled) return;
  btn.disabled = true;
  $('restoreMsg').className = 'hint';
  $('restoreMsg').textContent = 'Checking your payment…';
  const r = await restoreUnlock(store, $('restoreId').value);
  btn.disabled = false;
  if (!r.ok) { $('restoreMsg').className = 'err'; $('restoreMsg').textContent = r.message; window.KlMotion?.shake('#restoreId'); $('restoreId').focus(); return; } // motion kit 10
  $('restoreId').removeAttribute('aria-invalid');
  $('restoreMsg').textContent = '';
  $('restoreId').value = '';
  await refreshPay();
}
// Draw the preview mark over a finished canvas unless this phone has a paid unlock.
export function mark(c) {
  if (pay.paid) return c;
  const ctx = c.getContext('2d'), m = markLayout(c.width, c.height);
  ctx.save();
  ctx.translate(c.width / 2, c.height / 2); ctx.rotate(m.angle); ctx.translate(-c.width / 2, -c.height / 2);
  ctx.font = `700 ${m.size}px sans-serif`; ctx.textAlign = 'center';
  ctx.fillStyle = 'rgba(120,120,120,0.35)';
  for (const y of m.rows) for (let x = -c.width; x < c.width * 2; x += m.size * 9) ctx.fillText(m.text, x, y);
  ctx.restore();
  return c;
}
window.addEventListener('pageshow', e => { if (e.persisted) refreshPay(); });
window.addEventListener('online', () => { if (pay.why === 'offline') refreshPay(); });
window.addEventListener('storage', e => { if (e.key === 'kalpa-unlock:photo') refreshPay(); });
export const isPaid = () => pay.paid;
export const waitPay = () => payCheck;
