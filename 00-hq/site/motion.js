/* Kalpa motion kit (MOTION-20.md, 22 Dec 2026). Source of truth: 00-hq/design/motion.js + motion.css.
   No library, no network, no HTML strings: text goes in with textContent. Passive listeners only. Every helper checks
   prefers-reduced-motion and then just sets the end state. Load with <script src="motion.js" defer></script>.
   Declarative hooks (no code needed): data-kl-tilt, data-kl-count="1234", data-kl-reveal, data-kl-like, data-kl-plus,
   data-kl-clear="#inputId", data-kl-open (tap-to-open for .kl-m-stack / .kl-m-avatars on touch screens).
   Helpers for page code: KlMotion.count, swap, confetti, check, shake, clear, reveal, toast. */
(() => {
  'use strict';
  if (window.KlMotion) return;
  const d = document;
  const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(hover: hover) and (pointer: fine)');
  const $ = (s, r) => (typeof s === 'string' ? (r || d).querySelector(s) : s);
  const once = (el, cls, ms) => { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); setTimeout(() => el.classList.remove(cls), ms); };
  const fmt = (n, dec) => n.toLocaleString(d.documentElement.lang || undefined, { maximumFractionDigits: dec, minimumFractionDigits: dec });

  // 2 Number pop-in: counts from 0 (or `from`) to `to`; screen readers get the final number at once.
  function count(el, to, opts) {
    el = $(el); if (!el) return;
    const o = opts || {}, dec = o.decimals || 0, from = +o.from || 0, ms = o.ms || 700, pre = o.prefix || '', suf = o.suffix || '';
    const end = pre + fmt(+to, dec) + suf;
    el.setAttribute('aria-label', end);
    if (still()) { el.textContent = end; return; }
    el.classList.add('kl-m-pop'); el.style.fontVariantNumeric = 'tabular-nums';
    const t0 = performance.now();
    const step = (t) => {
      const p = Math.min(1, (t - t0) / ms), e = 1 - Math.pow(1 - p, 3);
      el.textContent = pre + fmt(from + (to - from) * e, dec) + suf;
      if (p < 1) requestAnimationFrame(step); else el.textContent = end;
    };
    requestAnimationFrame(step);
  }

  // 3 Text state swap: <span class="kl-m-swap"><span>Copy</span></span>; swap(el, 'Copied')
  function swap(el, text) {
    el = $(el); if (!el) return;
    const old = el.lastElementChild, nu = d.createElement('span');
    nu.textContent = text;
    if (still() || !old) { el.replaceChildren(nu); return; }
    [...el.children].slice(0, -1).forEach((c) => c.remove());
    old.classList.add('kl-m-out'); old.setAttribute('aria-hidden', 'true');
    nu.className = 'kl-m-in'; el.append(nu);
    setTimeout(() => old.remove(), 260);
  }

  // 4 Confetti burst from a point (or an element's centre). Only for a real win.
  function confetti(at) {
    if (still()) return;
    let x = innerWidth / 2, y = innerHeight / 3;
    if (at && at.getBoundingClientRect) { const r = at.getBoundingClientRect(); x = r.left + r.width / 2; y = r.top + r.height / 2; }
    else if (at && 'x' in at) { x = at.x; y = at.y; }
    const layer = d.createElement('div'); layer.className = 'kl-m-confetti'; layer.setAttribute('aria-hidden', 'true');
    const cs = getComputedStyle(d.documentElement);
    const cols = ['--accent', '--gold', '--leaf', '--madder', '--flame'].map((v) => cs.getPropertyValue(v).trim() || '#c80');
    for (let i = 0; i < 28; i++) {
      const p = d.createElement('i'), a = Math.random() * Math.PI * 2, v = 80 + Math.random() * 140;
      p.style.cssText = `left:${x}px;top:${y}px;background:${cols[i % cols.length]}`;
      layer.append(p);
      p.animate([{ transform: 'translate(0,0) rotate(0)', opacity: 1 },
        { transform: `translate(${Math.cos(a) * v}px,${Math.sin(a) * v + 160}px) rotate(${Math.random() * 720}deg)`, opacity: 0 }],
      { duration: 900 + Math.random() * 300, easing: 'cubic-bezier(.2,.6,.4,1)', fill: 'forwards' });
    }
    d.body.append(layer);
    setTimeout(() => layer.remove(), 1300);
  }

  // 7 Success check: <svg class="kl-m-check" viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>
  const check = (el, on) => { el = $(el); if (el) el.classList.toggle('is-on', on !== false); };

  // 10 Error shake: pair with aria-invalid and a text message; the shake is never the only sign.
  function shake(el) {
    el = $(el); if (!el) return;
    el.setAttribute('aria-invalid', 'true');
    if (!still()) once(el, 'kl-m-shake', 340);
  }

  // 11 Input clear with dissolve, then focus back in the field.
  function clear(input) {
    input = $(input); if (!input || !input.value) return;
    const done = () => { input.value = ''; input.classList.remove('kl-m-dissolve'); input.dispatchEvent(new Event('input', { bubbles: true })); input.focus(); };
    if (still()) return done();
    input.classList.add('kl-m-dissolve'); setTimeout(done, 240);
  }

  // 12 Skeleton -> content: reveal(container) removes skeleton bones and fades the real content in.
  function reveal(el) {
    el = $(el); if (!el) return;
    el.querySelectorAll('.kl-m-skel').forEach((s) => s.remove());
    el.removeAttribute('aria-busy');
    if (!still()) once(el, 'kl-m-reveal', 400);
  }

  // 13 Text reveal: words of [data-kl-reveal] rise in the first time it is seen.
  function splitWords(el) {
    if (el.dataset.klSplit) return;
    el.dataset.klSplit = '1';
    el.setAttribute('aria-label', el.textContent.trim().replace(/\s+/g, ' '));
    const words = el.textContent.trim().split(/\s+/);
    el.replaceChildren(...words.flatMap((w, i) => {
      const s = d.createElement('span'); s.className = 'kl-m-w'; s.style.setProperty('--i', i); s.textContent = w; s.setAttribute('aria-hidden', 'true');
      return i ? [d.createTextNode(' '), s] : [s];
    }));
  }

  // 17 Toast: one polite live region; returns a close function.
  let box;
  function toast(msg, opts) {
    const o = opts || {};
    if (!box) {
      box = d.createElement('div'); box.className = 'kl-m-toasts'; box.setAttribute('role', 'status'); box.setAttribute('aria-live', 'polite');
      d.body.append(box);
    }
    const t = d.createElement('div'), txt = d.createElement('span'), x = d.createElement('button');
    t.className = 'kl-m-toast'; txt.textContent = msg;
    x.type = 'button'; x.setAttribute('aria-label', o.closeLabel || 'Close'); x.textContent = '\u00d7';
    t.append(txt, x); box.append(t);
    while (box.children.length > 3) box.firstElementChild.remove();
    let gone = false;
    const close = () => {
      if (gone) return; gone = true;
      if (still()) return t.remove();
      t.classList.add('is-out'); setTimeout(() => t.remove(), 160);
    };
    x.addEventListener('click', close, { passive: true });
    if (o.ms !== 0) setTimeout(close, o.ms || 4000);
    return close;
  }

  // 1 3D tilt: mouse or pen only (fine pointer); max 6 degrees.
  function tilt(e) {
    const el = e.target instanceof Element && e.target.closest('[data-kl-tilt]');
    if (!el || !fine.matches || still()) return;
    const r = el.getBoundingClientRect(), px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
    el.style.setProperty('--kl-rx', (-py * 6).toFixed(2) + 'deg'); el.style.setProperty('--kl-ry', (px * 6).toFixed(2) + 'deg');
  }
  function untilt(e) {
    const el = e.target instanceof Element && e.target.closest('[data-kl-tilt]');
    if (el && !el.contains(e.relatedTarget)) { el.style.removeProperty('--kl-rx'); el.style.removeProperty('--kl-ry'); }
  }

  function onClick(e) {
    const t = e.target instanceof Element ? e.target : null; if (!t) return;
    const like = t.closest('[data-kl-like]');
    if (like) like.setAttribute('aria-pressed', like.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
    const plus = t.closest('[data-kl-plus]');
    if (plus) plus.setAttribute('aria-expanded', plus.getAttribute('aria-expanded') === 'true' ? 'false' : 'true');
    const clr = t.closest('[data-kl-clear]');
    if (clr) clear(clr.getAttribute('data-kl-clear'));
    const op = t.closest('[data-kl-open]');
    if (op && !fine.matches) op.classList.toggle('is-open');
  }

  function init(root) {
    const r = root || d;
    r.querySelectorAll('[data-kl-tilt]').forEach((el) => el.classList.add('kl-m-tilt'));
    r.querySelectorAll('[data-kl-reveal]').forEach(splitWords);
    const seen = [...r.querySelectorAll('[data-kl-reveal],[data-kl-count]')];
    const show = (el) => {
      if (el.hasAttribute('data-kl-reveal')) el.classList.add('is-in');
      if (el.hasAttribute('data-kl-count') && !el.dataset.klDone) { el.dataset.klDone = '1'; count(el, +el.getAttribute('data-kl-count'), { decimals: +(el.dataset.klDecimals || 0), prefix: el.dataset.klPrefix, suffix: el.dataset.klSuffix }); }
    };
    if (still() || !('IntersectionObserver' in window)) { seen.forEach(show); return; }
    const io = new IntersectionObserver((es) => es.forEach((en) => { if (en.isIntersecting) { show(en.target); io.unobserve(en.target); } }), { threshold: 0.3 });
    seen.forEach((el) => io.observe(el));
  }

  d.addEventListener('pointermove', tilt, { passive: true });
  d.addEventListener('pointerout', untilt, { passive: true });
  d.addEventListener('click', onClick, { passive: true });
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', () => init(), { passive: true }); else init();

  window.KlMotion = Object.freeze({ count, swap, confetti, check, shake, clear, reveal, toast, init });
})();
