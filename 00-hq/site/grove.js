/* Kalpa grove kit, the small script behind grove.css (GROVE-10.md). No library, no network, no markup from strings.
   It only adds to a page that already reads without it: each part starts from the finished state in the HTML. */
(function () {
  'use strict';
  var d = document, NS = 'http://www.w3.org/2000/svg', quiet = window.matchMedia('(prefers-reduced-motion: reduce)');
  function still() { return quiet.matches; }
  function all(q, fn, root) { Array.prototype.forEach.call((root || d).querySelectorAll(q), fn); }
  function make(tag, cls, text) { var e = d.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function draw(box, path) {
    var s = d.createElementNS(NS, 'svg'), p = d.createElementNS(NS, 'path');
    s.setAttribute('viewBox', box); s.setAttribute('aria-hidden', 'true'); s.setAttribute('focusable', 'false');
    p.setAttribute('d', path); s.appendChild(p); return s;
  }
  /* fn(true or false) each time the part enters or leaves the screen; once = stop after the first time it is seen */
  function watch(el, fn, once, margin) {
    if (!window.IntersectionObserver) { fn(true); return; }
    var io = new IntersectionObserver(function (es) {
      var on = es[es.length - 1].isIntersecting; if (once && !on) return; if (once) io.disconnect(); fn(on);
    }, { rootMargin: margin || '0px' });
    io.observe(el);
  }

  /* 1 leaves: data-kl-leaves="6", at most 8, none on data saver */
  function leaves(el) {
    var c = navigator.connection, n = Math.min(8, +el.getAttribute('data-kl-leaves') || 6);
    if (still() || (c && c.saveData)) return;
    var box = make('div', 'kl-g-leaves'); box.setAttribute('aria-hidden', 'true');
    for (var i = 0; i < n; i++) {
      var s = draw('0 0 24 24', 'M3 21C3 10 10 3 21 3c0 11-7 18-18 18z'), p = s.style;
      p.setProperty('--x', (6 + 88 * i / n + 4 * (i % 3)) + '%'); p.setProperty('--s', (14 + 5 * (i % 3)) + 'px');
      p.setProperty('--w', (i % 2 ? -28 : 32) + 'px'); p.setProperty('--d', (0.25 * ((i * 3) % n)) + 's'); p.setProperty('--t', (2.8 + 0.2 * (i % 3)) + 's');
      box.appendChild(s);
    }
    el.classList.add('kl-g-stage'); el.insertBefore(box, el.firstChild);
    setTimeout(function () { box.remove(); }, 5000);
  }

  /* 2 branch */
  function branch(el) {
    if (still() || !window.IntersectionObserver) return;
    el.classList.add('is-wait');
    watch(el, function () { el.classList.add('is-in'); requestAnimationFrame(function () { el.classList.remove('is-wait'); }); }, true, '0px 0px -8% 0px');
  }

  /* 3 turning phrase: data-kl-turn="second|third"; screen readers keep the first phrase */
  function turn(el) {
    var first = el.textContent, words = [first].concat(el.getAttribute('data-kl-turn').split('|'), first), at = 0;
    if (still() || words.length < 3) return;
    watch(el, function () {
      if (el.textContent !== first) return;                       // the page changed the headline (language switch)
      el.textContent = ''; el.appendChild(make('span', 'kl-g-sr', first));
      var stack = make('span', 'kl-g-turn'); stack.setAttribute('aria-hidden', 'true'); el.appendChild(stack);
      var parts = words.map(function (w, i) { var s = make('span', i ? '' : 'is-on', w); stack.appendChild(s); return s; });
      var timer = setInterval(function () {
        parts[at].className = 'is-off'; parts[++at].className = 'is-on';
        if (at === parts.length - 1) { clearInterval(timer); setTimeout(function () { if (el.contains(stack)) el.textContent = first; }, 500); }
      }, 1400);
    }, true, '0px 0px -20% 0px');
  }

  /* 4 edge light */
  function light(el) {
    var run = make('span', 'kl-g-run'), t; run.setAttribute('aria-hidden', 'true'); el.appendChild(run);
    el.addEventListener('pointerdown', function () {
      clearTimeout(t); el.classList.add('is-lit'); t = setTimeout(function () { el.classList.remove('is-lit'); }, 900);
    }, { passive: true });
  }

  /* 5 sliding pick: follows aria-pressed or aria-selected, whoever sets it */
  function pick(el) {
    var pill = make('span', 'kl-g-pill'), old = null; pill.setAttribute('aria-hidden', 'true'); el.appendChild(pill);
    function place(move) {
      var b = el.querySelector('[aria-pressed=true],[aria-selected=true]'); if (!b || !b.offsetWidth) return;
      var now = [b.offsetLeft, b.offsetTop, b.offsetWidth, b.offsetHeight];
      pill.classList.remove('is-moving'); pill.style.width = now[2] + 'px'; pill.style.height = now[3] + 'px'; pill.style.borderRadius = getComputedStyle(b).borderRadius;
      if (move && old && !still()) {
        pill.style.transform = 'translate(' + old[0] + 'px,' + old[1] + 'px) scaleX(' + old[2] / now[2] + ')';
        void pill.offsetWidth; pill.classList.add('is-moving');
      }
      pill.style.transform = 'translate(' + now[0] + 'px,' + now[1] + 'px)'; old = now; el.classList.add('is-ready');
    }
    place(false);
    new MutationObserver(function () { place(true); }).observe(el, { subtree: true, attributeFilter: ['aria-pressed', 'aria-selected'] });
    if (window.ResizeObserver) new ResizeObserver(function () { place(false); }).observe(el);
  }

  /* 6 gallery: adds the buttons and the count; swiping and the arrow keys are the browser's own */
  function gallery(el) {
    var track = el.querySelector('.kl-g-track'), items = track ? track.children : [], n = items.length, at = -1, tick = false;
    if (n < 2) return;
    var nav = make('div', 'kl-g-nav'), out = make('output'), word = el.getAttribute('data-kl-word') || 'picture';
    function button(label, path, step) {
      var b = make('button'); b.type = 'button'; b.setAttribute('aria-label', label + ' ' + word); b.appendChild(draw('0 0 24 24', path));
      b.addEventListener('click', function () { go(at + step); }, { passive: true }); return b;
    }
    var prev = button('Previous', 'M15 5.5L8.5 12l6.5 6.5', -1), next = button('Next', 'M9 5.5l6.5 6.5L9 18.5', 1);
    function middle(e) { return e.offsetLeft + e.offsetWidth / 2 - track.offsetLeft; }
    function go(i) {
      if (i < 0 || i >= n) return;
      track.scrollTo({ left: middle(items[i]) - track.clientWidth / 2, behavior: still() ? 'auto' : 'smooth' });
    }
    function count() {
      tick = false; var c = track.scrollLeft + track.clientWidth / 2, best = 0, end = track.scrollWidth - track.clientWidth - 2;
      for (var i = 1; i < n; i++) if (Math.abs(middle(items[i]) - c) < Math.abs(middle(items[best]) - c)) best = i;
      if (track.scrollLeft >= end) best = n - 1; else if (track.scrollLeft <= 2) best = 0;
      if (best === at) return; at = best;
      out.textContent = (at + 1) + ' of ' + n; prev.setAttribute('aria-disabled', String(at === 0)); next.setAttribute('aria-disabled', String(at === n - 1));
    }
    track.addEventListener('scroll', function () { if (!tick) { tick = true; requestAnimationFrame(count); } }, { passive: true });
    nav.appendChild(prev); nav.appendChild(out); nav.appendChild(next); el.appendChild(nav); count();
  }

  /* 7 before and after */
  function compare(el) {
    var r = el.querySelector('input[type=range]'); if (!r) return;
    function set() { el.style.setProperty('--cut', r.value + '%'); }
    r.addEventListener('input', set, { passive: true }); set();
  }

  /* 8 buy bar: data-kl-buybar="#buy" names the price card it stands in for */
  function buybar(el) {
    var card = d.querySelector(el.getAttribute('data-kl-buybar')); if (!card || !window.IntersectionObserver) return;
    watch(card, function (on) { el.classList.toggle('is-up', !on && card.getBoundingClientRect().top < 0); });
  }

  /* 9 steps: KlGrove.step(list, 2) marks step 1 done and step 2 current; past the end = all done */
  function step(list, n) {
    if (!list || !list.children) return;
    Array.prototype.forEach.call(list.children, function (li, i) {
      var was = li.classList.contains('is-done'), done = i + 1 < n, say = li.querySelector('.kl-g-sr');
      li.classList.toggle('is-done', done); li.classList.toggle('is-new', done && !was && !still());
      if (i + 1 === n) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
      if (say) say.textContent = done ? 'Done: ' : '';
    });
  }

  /* 10 moving strip: the list is doubled for a seamless loop; the copy is hidden from screen readers */
  function strip(el) {
    var ul = el.querySelector('ul'), b = make('button', '', 'Pause'); if (!ul || still()) return;
    all('li', function (li) { var c = li.cloneNode(true); c.setAttribute('aria-hidden', 'true'); ul.appendChild(c); }, ul);
    b.type = 'button'; el.classList.add('is-on'); el.appendChild(b);
    b.addEventListener('click', function () { b.textContent = el.classList.toggle('is-paused') ? 'Play' : 'Pause'; }, { passive: true });
    watch(el, function (on) { el.classList.toggle('is-away', !on); });
  }

  function start() {
    all('[data-kl-leaves]', leaves); all('.kl-g-branch', branch); all('[data-kl-turn]', turn); all('.kl-g-light', light); all('.kl-g-pick', pick);
    all('.kl-g-gallery', gallery); all('.kl-g-compare', compare); all('[data-kl-buybar]', buybar); all('.kl-g-strip', strip);
  }
  window.KlGrove = { step: step };
  if (d.readyState === 'loading') d.addEventListener('DOMContentLoaded', start, { passive: true }); else start();
})();
