/* Kalpa tap feedback (Akhil, 12 Dec 2026). Source of truth: 00-hq/design/tap.js; copies come from 00-hq/tools/tap_sync.py.
   Every link, button, tab, toggle and card answers a touch, click or Enter/Space with a soft ripple from the finger,
   clipped to the control's own shape, plus a small press-in. Ideas from Material's ripple and samthor/rippleJS (MIT),
   written fresh: no library, under 3 KB gzipped, no layout change (the ripple sits in its own fixed layer), passive listeners only.
   Reduced motion: no growth or press, just a short soft highlight. Opt out with data-no-tap, opt in with data-tap. */
(() => {
  'use strict';
  if (window.__klTap) return;
  window.__klTap = 1;
  const d = document, root = d.documentElement;
  root.classList.add('kl-tap-on');
  // iOS Safari only applies :active styles when a touchstart listener exists; passive, so scrolling is never blocked.
  d.addEventListener('touchstart', () => {}, { passive: true });

  const SEL = 'a[href],button,[role=button],[role=tab],[role=link],[role=menuitem],[role=option],[role=switch],' +
    '[role=checkbox],[role=radio],summary,label,input[type=button],input[type=submit],input[type=reset],' +
    'input[type=checkbox],input[type=radio],[data-tap]';
  const EASE = 'cubic-bezier(.2,0,0,1)';
  const TOUCH_DELAY = 90; // a finger that starts a scroll is cancelled before this, so scrolling never flashes
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const forced = matchMedia('(forced-colors: active)');
  const canAnimate = typeof Element.prototype.animate === 'function';
  let cur = null, lastAt = -1e9, own = null;

  // Controls that already press in from their own CSS (e.g. .btn:active{transform:scale(.97)}) keep that press only.
  function ownPress() {
    if (own) return own;
    own = [];
    const walk = (rules) => {
      for (const r of rules) {
        if (r.cssRules && !r.selectorText) { walk(r.cssRules); continue; }
        const t = r.selectorText;
        if (!t || !t.includes(':active') || !/transform|scale/.test(r.style ? r.style.cssText : '')) continue;
        for (const p of t.split(',')) if (p.includes(':active')) {
          const b = p.replace(/:active[^\s>+~]*/g, '').trim();
          if (b) own.push(b);
        }
      }
    };
    for (const s of d.styleSheets) { let r; try { r = s.cssRules; } catch (e) { continue; } if (r) walk(r); }
    return own;
  }

  function target(e) {
    const t = e.target;
    if (!(t instanceof Element)) return null;
    const el = t.closest(SEL);
    if (!el || el.closest('[data-no-tap]')) return null;
    try { if (el.matches(':disabled,[aria-disabled="true"]')) return null; } catch (x) { return null; }
    if (el.tagName === 'LABEL' && !el.matches('.btn,[class*="btn"]')) { // a label for a text field gets no ripple;
      const c = el.control;                                              // checkbox, radio, file picker and button-styled labels do
      if (!c || !c.matches('input[type=checkbox],input[type=radio],input[type=file]')) return null;
    }
    return el;
  }

  function rectAt(el, x, y) { // a link that wraps over two lines: use the line under the finger
    for (const r of el.getClientRects()) if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) return r;
    return el.getBoundingClientRect();
  }

  function ripple(el, x, y) {
    if (!canAnimate || forced.matches) return null;
    const r = rectAt(el, x, y);
    if (r.width < 1 || r.height < 1) return null;
    const cs = getComputedStyle(el), quiet = still.matches;
    const box = d.createElement('span'), dot = d.createElement('i');
    box.className = 'kl-tap';
    box.setAttribute('aria-hidden', 'true');
    const b = box.style;
    b.position = 'fixed'; b.overflow = 'hidden'; b.pointerEvents = 'none'; b.zIndex = '2147483646';
    b.left = r.left + 'px'; b.top = r.top + 'px'; b.width = r.width + 'px'; b.height = r.height + 'px';
    b.borderRadius = cs.display === 'inline' ? '6px' : cs.borderRadius;
    b.color = cs.color;
    const px = x - r.left, py = y - r.top;
    const R = Math.hypot(Math.max(px, r.width - px), Math.max(py, r.height - py));
    const s = dot.style;
    s.position = 'absolute'; s.borderRadius = '50%'; s.background = 'currentColor'; s.pointerEvents = 'none';
    s.width = s.height = 2 * R + 'px'; s.left = px - R + 'px'; s.top = py - R + 'px';
    s.opacity = '0';
    box.append(dot);
    (d.body || root).append(box);
    if (quiet) dot.animate([{ opacity: 0 }, { opacity: 0.14 }], { duration: 80, fill: 'forwards' });
    else dot.animate([{ transform: 'scale(.1)', opacity: 0.12 }, { transform: 'scale(1)', opacity: 0.18 }],
      { duration: Math.round(Math.min(360, Math.max(220, R * 1.2))), easing: EASE, fill: 'forwards' });
    const born = performance.now();
    let done = false;
    const gone = () => { if (!done) { done = true; box.remove(); } };
    setTimeout(gone, 4000); // never leave a layer behind, whatever happens
    return {
      end(fast) {
        const wait = fast ? 0 : Math.max(0, (quiet ? 100 : 180) - (performance.now() - born));
        setTimeout(() => {
          const a = box.animate([{ opacity: 1 }, { opacity: 0 }], { duration: fast ? 90 : 220, easing: 'ease-out', fill: 'forwards' });
          a.onfinish = gone;
        }, wait);
      },
    };
  }

  function press(el, kind) {
    if (!canAnimate || still.matches || kind === 'mouse') return null; // a mouse has hover; the press-in is for fingers and pens
    const cs = getComputedStyle(el);
    if (cs.display === 'inline' || cs.display === 'contents') return null;
    for (const s of ownPress()) { try { if (el.matches(s)) return null; } catch (x) { /* selector this browser can't read */ } }
    const r = el.getBoundingClientRect();
    const k = String(r.width > 260 || r.height > 120 ? 0.985 : 0.96); // big cards move less than small buttons
    const a = el.animate([{ scale: '1' }, { scale: k }], { duration: 110, easing: EASE, fill: 'forwards' });
    return () => { a.onfinish = () => a.cancel(); a.reverse(); };
  }

  function end(cancel) {
    const t = cur;
    if (!t) return;
    cur = null;
    clearTimeout(t.timer);
    if (!t.on) { if (cancel) return; t.show(); }
    if (t.rip) t.rip.end(cancel);
    if (t.rel) t.rel();
  }

  d.addEventListener('pointerdown', (e) => {
    if (!e.isPrimary || e.button > 0) return;
    const el = target(e);
    if (!el) return;
    end(true);
    const t = { on: false, x: e.clientX, y: e.clientY, touch: e.pointerType === 'touch' };
    t.show = () => { t.on = true; lastAt = performance.now(); t.rip = ripple(el, e.clientX, e.clientY); t.rel = press(el, e.pointerType); };
    cur = t;
    if (e.pointerType === 'touch') t.timer = setTimeout(() => { if (cur === t) t.show(); }, TOUCH_DELAY);
    else t.show();
    t.guard = setTimeout(() => { if (cur === t) end(false); }, 2500); // a lost pointerup never freezes a press
  }, { passive: true, capture: true });
  d.addEventListener('pointermove', (e) => { // a finger that slides before the ripple shows is a scroll, not a tap
    const t = cur;
    if (t && t.touch && !t.on && Math.hypot(e.clientX - t.x, e.clientY - t.y) > 10) end(true);
  }, { passive: true, capture: true });
  d.addEventListener('pointerup', () => end(false), { passive: true, capture: true });
  d.addEventListener('pointercancel', () => end(true), { passive: true, capture: true });
  addEventListener('blur', () => end(true));
  d.addEventListener('visibilitychange', () => end(true));

  // Enter or Space on a focused control (click with detail 0): ripple from its centre, so keyboard users see it too.
  d.addEventListener('click', (e) => {
    if (e.detail !== 0 || !e.isTrusted || performance.now() - lastAt < 500) return;
    const el = target(e);
    if (!el) return;
    const r = el.getBoundingClientRect();
    lastAt = performance.now();
    const rp = ripple(el, r.left + r.width / 2, r.top + r.height / 2);
    if (rp) rp.end(false);
  }, { passive: true, capture: true });
})();
