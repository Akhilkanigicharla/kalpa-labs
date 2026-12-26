/* Kalpa micro-interactions kit (MICRO-20.md, Akhil's reel 23 Dec 2026). Written fresh for Kalpa; pairs with micro.css.
   No library, no network, no innerHTML, no inline style attributes (custom properties only), passive listeners.
   Page hooks: data-kl-slide (slide to confirm), data-kl-swipe (swipe to delete).
   Helpers: KlMicro.undo, ring, streak, init.
   Events a page listens for: "kl:confirm" (slide reached the end), "kl:delete" (a swipe row's Delete was chosen). */
(() => {
  'use strict';
  const d = document;
  const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 8 + 12 Toast stack with undo countdown. The action only happens after `ms` unless Undo is pressed.
  // Returns {undo, commit} so the page can also settle it early (e.g. the user leaves the page).
  let stack;
  function undo(msg, opts) {
    const o = opts || {}, ms = Math.max(3000, o.ms || 5000);
    if (!stack) {
      stack = d.createElement('div'); stack.className = 'kl-i-stack';
      stack.setAttribute('role', 'status'); stack.setAttribute('aria-live', 'polite');
      d.body.append(stack);
    }
    const t = d.createElement('div'), txt = d.createElement('span'), b = d.createElement('button'), bar = d.createElement('i');
    t.className = 'kl-i-toast'; t.style.setProperty('--kl-i-ms', ms + 'ms');
    txt.textContent = msg; b.type = 'button'; bar.setAttribute('aria-hidden', 'true');
    let left = Math.round(ms / 1000), done = false;
    const label = () => { b.textContent = `${o.undoLabel || 'Undo'} (${left})`; };
    label(); t.append(txt, b, bar); stack.append(t);
    while (stack.children.length > 3) stack.firstElementChild.dispatchEvent(new Event('kl:settle'));
    const tick = setInterval(() => { left = Math.max(0, left - 1); label(); }, 1000);
    const settle = (undone) => {
      if (done) return; done = true;
      clearInterval(tick); clearTimeout(timer);
      try { (undone ? o.undo : o.commit)?.(); } finally {
        if (still()) t.remove(); else { t.classList.add('is-out'); setTimeout(() => t.remove(), 160); }
      }
    };
    const timer = setTimeout(() => settle(false), ms);
    b.addEventListener('click', () => settle(true), { passive: true });
    t.addEventListener('kl:settle', () => settle(false), { passive: true });   // pushed out of a full stack: its action goes ahead
    return { undo: () => settle(true), commit: () => settle(false) };
  }

  // 2 Bell ring: call when a new notification arrives; updates the badge count and its label.
  function ring(el, count) {
    if (!el) return;
    const c = el.querySelector('.kl-i-count');
    if (c && count != null) {
      c.textContent = count > 99 ? '99+' : String(count);
      el.setAttribute('aria-label', `${el.dataset.klLabel || 'Notifications'}: ${count} new`);
    }
    if (still()) return;
    el.classList.remove('is-ringing'); void el.offsetWidth; el.classList.add('is-ringing');
    setTimeout(() => el.classList.remove('is-ringing'), 800);
  }

  // 18 Streak flame: set the day count; the number pops only when it goes up.
  function streak(el, n) {
    if (!el) return;
    const b = el.querySelector('b'), was = Number(b?.textContent || 0), v = Math.max(0, Math.floor(Number(n) || 0));
    if (b) b.textContent = String(v);
    el.classList.toggle('is-cold', v === 0);
    el.setAttribute('aria-label', `${v} day streak`);
    if (v > was && !still()) { el.classList.remove('is-up'); void el.offsetWidth; el.classList.add('is-up'); }
  }

  // 13 Slide to confirm: <div class="kl-i-slide" data-kl-slide><input type="range" ...><span>Slide to pay</span></div>
  // Fires "kl:confirm" once at the end of the track; letting go earlier springs back. Keyboard: End or arrow keys.
  function slide(box) {
    const r = box.querySelector('input[type=range]');
    if (!r || box.dataset.klReady) return;
    box.dataset.klReady = '1';
    r.min = '0'; r.max = '100'; r.value = '0';
    const span = box.querySelector('span');
    const done = () => {
      if (box.classList.contains('is-done')) return;
      box.classList.add('is-done'); r.disabled = true;
      if (span) span.textContent = box.dataset.klDone || 'Confirmed';
      box.dispatchEvent(new CustomEvent('kl:confirm', { bubbles: true }));
    };
    r.addEventListener('input', () => {
      box.style.setProperty('--kl-i-p', String(Number(r.value) / 100));
      if (Number(r.value) >= 96) done();
    }, { passive: true });
    const back = () => {
      if (box.classList.contains('is-done') || Number(r.value) >= 96) return;
      r.value = '0'; box.style.removeProperty('--kl-i-p');
    };
    r.addEventListener('change', back, { passive: true });
    r.addEventListener('pointerup', back, { passive: true });
    r.addEventListener('blur', back, { passive: true });
  }

  // 20 Swipe to delete: drag a row left past 40% of its width, or tab to its Delete button (always there).
  function swipe(li) {
    const row = li.querySelector('.kl-i-row'), del = li.querySelector('.kl-i-del');
    if (!row || !del || li.dataset.klReady) return;
    li.dataset.klReady = '1';
    let x0 = null, y0 = 0, dx = 0, horiz = false;
    const set = (v) => row.style.setProperty('--kl-i-x', v + 'px');
    row.addEventListener('pointerdown', (e) => {
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      x0 = e.clientX; y0 = e.clientY; dx = 0; horiz = false;
      try { row.setPointerCapture(e.pointerId); } catch { /* older browsers: the row still gets its own moves */ }
    }, { passive: true });
    row.addEventListener('pointermove', (e) => {
      if (x0 === null) return;
      const mx = e.clientX - x0, my = e.clientY - y0;
      if (!horiz && Math.abs(mx) > 8 && Math.abs(mx) > Math.abs(my)) { horiz = true; li.classList.add('is-dragging'); }
      if (horiz) { dx = Math.min(0, mx); set(dx); }
    }, { passive: true });
    const end = () => {
      if (x0 === null) return;
      x0 = null; li.classList.remove('is-dragging'); set(0);
      if (horiz && -dx > row.offsetWidth * 0.4) del.click();
      else if (horiz && -dx > 48) li.classList.add('is-open');
      else li.classList.remove('is-open');
    };
    row.addEventListener('pointerup', end, { passive: true });
    row.addEventListener('pointercancel', end, { passive: true });
    del.addEventListener('click', () => {
      li.dispatchEvent(new CustomEvent('kl:delete', { bubbles: true }));
    }, { passive: true });
  }

  function init(root) {
    const r = root || d;
    r.querySelectorAll('[data-kl-slide]').forEach(slide);
    r.querySelectorAll('[data-kl-swipe]').forEach(swipe);
  }
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', () => init(), { once: true });
  else init();
  window.KlMicro = Object.freeze({ undo, ring, streak, init });
})();
