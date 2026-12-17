// Paid unlock for Kalpa Photo Studio (Akhil, 12 Dec 2026: ₹99 / $4.99). The Kalpa site's pay page (/apps/pay/photo-in/) saves a
// signed unlock in this browser after Razorpay confirms the payment: localStorage "kalpa-unlock:photo" = {item, pid, exp, sig}.
// The app only reads it (no server call, photos still never leave the phone). Without it, saved files carry a preview mark.
export const ITEM = 'photo';
export const PAY = { in: '/apps/pay/photo-in/', intl: '/apps/pay/photo-intl/' };

export function readUnlock(storage, now = Date.now(), item = ITEM) {
  let raw = null;
  try { raw = storage && storage.getItem('kalpa-unlock:' + item); } catch { raw = null; }
  if (!raw) return { paid: false, until: 0 };
  let u;
  try { u = JSON.parse(raw); } catch { return { paid: false, until: 0 }; }
  const ok = u && u.item === item && /^pay_[A-Za-z0-9]{6,40}$/.test(String(u.pid)) && /^[a-f0-9]{32}$/.test(String(u.sig))
    && Number.isFinite(u.exp) && u.exp >= 0;
  if (!ok) return { paid: false, until: 0 };
  if (u.exp && u.exp <= now) return { paid: false, until: u.exp, expired: true };
  return { paid: true, until: u.exp, pid: u.pid };
}

// Preview mark drawn over saved files until paid: repeated diagonal text, light enough to check the crop, strong enough not to submit.
export function markLayout(w, h) {
  const size = Math.max(14, Math.round(Math.min(w, h) / 12));
  const step = Math.round(size * 4.2);
  const rows = [];
  for (let y = -h; y < h * 2; y += step) rows.push(y);
  return { size, step, rows, angle: -Math.PI / 6, text: 'KALPA PREVIEW' };
}
