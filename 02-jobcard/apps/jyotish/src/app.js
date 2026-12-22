/* Kalpa Jyotish UI. Birth data never leaves this page; it is kept in localStorage only when the user ticks
   "Remember on this phone". The one network call is the naming kit's purchase check in src/unlock.js, which sends
   only the stored receipt (or a typed payment ID), and runs only when a receipt is stored or a payment ID is typed. */
(function () {
  'use strict';
  const J = window.Jyotish, D = window.JyotishData, N = (window.JyotishNames || []).concat(window.JyotishCheckedNames || []), I = window.JyotishI18n, K = window.JyotishKit, U = window.JyotishUnlock;
  const $ = (id) => document.getElementById(id);
  const KEY = { birth: 'kj.birth', lang: 'kj.lang', theme: 'kj.theme' };
  const store = {
    get(k) { try { return localStorage.getItem(k); } catch { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode: ignore */ } },
    del(k) { try { localStorage.removeItem(k); } catch { /* ignore */ } },
  };
  // Nothing saved yet: start in the phone's own language when it is Telugu or Hindi (audit 17 Dec 2026, law L19).
  const phoneLang = () => { try { const l = String(navigator.language || '').slice(0, 2).toLowerCase(); return I.LANGS.includes(l) ? l : 'en'; } catch { return 'en'; } };
  let lang = I.LANGS.includes(store.get(KEY.lang)) ? store.get(KEY.lang) : phoneLang();
  const t = (k, v) => I.t(lang, k, v);
  const L = (obj) => obj[lang] || obj.en; // pick a label from a {en,te,hi} object

  function h(tag, attrs, ...kids) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === 'class') el.className = v; else if (k === 'lang') el.lang = v; else el.setAttribute(k, v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : String(kid));
    return el;
  }
  const fmtTime = (date, tz) => {
    const opts = { hour: 'numeric', minute: '2-digit', day: 'numeric', month: 'short' };
    if (!/^[+-]|^(UTC|GMT)/i.test(tz)) opts.timeZone = tz;
    else return date.toISOString().slice(0, 16).replace('T', ' ') + ' UTC';
    return new Intl.DateTimeFormat(lang + '-IN', opts).format(date);
  };
  const todayISO = () => { const d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };

  /* ---------- static labels ---------- */
  function applyLabels() {
    document.documentElement.lang = lang;
    document.querySelectorAll('[data-t]').forEach((el) => { el.textContent = t(el.dataset.t); });
    document.querySelectorAll('[data-lang]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.lang === lang)));
    fillCities($('b-city'), true);
    fillCities($('d-city'), false);
    fillNameControls();
    if (!$('view-kit').hidden) renderKit();
  }

  function fillCities(sel, withOther) {
    const keep = sel.value;
    sel.replaceChildren(...D.CITIES.map((c, i) => h('option', { value: String(i) }, c.name)));
    if (withOther) sel.append(h('option', { value: 'other' }, t('otherPlace')));
    if (keep) sel.value = keep;
  }

  /* ---------- views ---------- */
  function show(view) {
    document.querySelectorAll('.view').forEach((v) => { v.hidden = v.id !== 'view-' + view; });
    document.querySelectorAll('.tab').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.view === view)));
    const v = $('view-' + view);
    v.classList.remove('rise'); void v.offsetWidth; v.classList.add('rise');
    // The tab's name sits in the address (#names) so a reload stays on the same tab.
    try { history.replaceState(null, '', view === 'star' ? location.pathname + location.search : '#' + view); } catch { /* file: pages */ }
  }

  /* ---------- birth star ---------- */
  function placeFrom(selId, latId, lonId, tzId) {
    const v = $(selId).value;
    if (v !== 'other') { const c = D.CITIES[Number(v)]; return { lat: c.lat, lon: c.lon, tz: c.tz }; }
    return { lat: parseFloat($(latId).value), lon: parseFloat($(lonId).value), tz: $(tzId).value.trim() };
  }
  // Plain words in the chosen language for a bad entry (audit 17 Dec 2026, UX 9), never core.js's English sentence.
  const errText = (err) => t('errPrefix', { e: t(err && err.code && I.T['e_' + err.code] ? 'e_' + err.code : 'e_other') });
  let lastChart = null;
  function onStar(e) {
    e.preventDefault();
    $('star-err').textContent = '';
    try {
      const place = placeFrom('b-city', 'b-lat', 'b-lon', 'b-tz');
      const input = { date: $('b-date').value, time: $('b-time').value, ...place };
      lastChart = { input, chart: J.birthChart(input) };
      if ($('b-remember').checked) store.set(KEY.birth, JSON.stringify({ ...input, city: $('b-city').value }));
      else store.del(KEY.birth);
      renderStar();
    } catch (err) {
      $('star-err').textContent = errText(err);
    }
  }
  function kv(label, ...value) { return h('div', { class: 'kv' }, h('dt', null, label), h('dd', null, ...value)); }
  function renderStar() {
    const out = $('star-out');
    if (!lastChart) { out.replaceChildren(); return; }
    const c = lastChart.chart;
    const n = c.nakshatra;
    const syl = h('div', { class: 'syl card' },
      h('p', { class: 'muted' }, t('akshara')),
      h('p', { class: 'syl-big' }, h('span', { lang: 'te' }, n.akshara.te), h('span', { lang: 'hi' }, n.akshara.dev), h('span', { lang: 'en' }, n.akshara.ro)),
      h('button', { type: 'button', class: 'btn gold', id: 'go-names' }, t('seeNames')),
      h('button', { type: 'button', class: 'btn ghost', id: 'go-kit' }, t('kitBtn')));
    const list = h('dl', { class: 'card kvs' },
      kv(t('rasi'), L(c.rasi.name)),
      kv(t('nakshatra'), L(n.name), ', ', t('pada', { p: n.pada })),
      kv(t('tithi'), L(c.tithi.pakshaName), ' ', L(c.tithi.name)),
      kv(t('vara'), L(c.vara.name)),
      kv(t('moonLon'), h('span', { class: 'mono' }, c.moonSidereal.toFixed(2) + '°')));
    const notes = [];
    if (c.minutesFromPadaEdge < 20) notes.push(h('p', { class: 'warn' }, t('edgeWarn', { m: Math.max(1, c.minutesFromPadaEdge) })));
    if (c.vara.beforeSunrise) notes.push(h('p', { class: 'muted' }, t('beforeSunrise')));
    if (c.sunrise.estimated) notes.push(h('p', { class: 'muted' }, t('estimated')));
    out.replaceChildren(syl, list, ...notes);
    $('go-kit').addEventListener('click', () => { renderKit(); show('kit'); });
    $('go-names').addEventListener('click', () => {
      $('n-syl').value = n.index + ':' + (n.pada - 1);
      renderNames();
      show('names');
    });
  }

  /* ---------- names ---------- */
  function fillNameControls() {
    const syl = $('n-syl'), keep = syl.value;
    syl.replaceChildren(h('option', { value: '' }, t('anySyllable')),
      ...D.NAKSHATRAS.map((nk, i) => h('optgroup', { label: L(nk) },
        ...nk.ak.map((a, p) => h('option', { value: i + ':' + p }, `${nk.ro[p]} · ${J.devToTelugu(a)} · ${a}`)))));
    syl.value = keep;
    const g = $('n-gender'), gk = g.value;
    g.replaceChildren(h('option', { value: '' }, t('any')), h('option', { value: 'm' }, t('boy')), h('option', { value: 'f' }, t('girl')));
    g.value = gk;
    const nu = $('n-num'), nk2 = nu.value;
    nu.replaceChildren(h('option', { value: '' }, t('any')), ...[1, 2, 3, 4, 5, 6, 7, 8, 9].map((x) => h('option', { value: String(x) }, String(x))));
    nu.value = nk2;
    renderNames();
    renderCheck();
  }
  function nameCard(r) {
    return h('li', { class: 'name' },
      h('p', { class: 'nm' }, h('strong', null, r.en), h('span', { lang: 'te' }, r.te), h('span', { lang: 'hi' }, r.hi)),
      h('p', { class: 'muted' }, r.meaning),
      h('p', { class: 'meta' }, `${r.g === 'm' ? t('boy') : r.g === 'f' ? t('girl') : t('any')} · ${r.numerology.total} → ${r.numerology.single}`));
  }
  function renderNames() {
    const v = $('n-syl').value;
    const [ni, pi] = v ? v.split(':').map(Number) : [null, null];
    const akshara = v ? D.NAKSHATRAS[ni].ak[pi] : '';
    const opts = { gender: $('n-gender').value, letter: $('n-letter').value, number: $('n-num').value };
    const rows = J.suggestNames(N, akshara, opts);
    const list = $('n-list');
    $('n-count').textContent = t('countNames', { n: rows.length });
    if (rows.length) { list.replaceChildren(h('ul', { class: 'name-list' }, rows.map(nameCard))); return; }
    if (!v) { list.replaceChildren(h('p', { class: 'card muted' }, t('noMatch'))); return; }
    // Fall back to the other padas of the same nakshatra.
    const nk = D.NAKSHATRAS[ni];
    const other = nk.ak.filter((_, p) => p !== pi).flatMap((a) => J.suggestNames(N, a, opts));
    list.replaceChildren(h('p', { class: 'card muted' }, J.suggestNames(N, akshara).length ? t('noMatch') : t('noNames')),
      other.length ? h('h3', null, t('otherSyl', { n: L(nk) })) : null,
      other.length ? h('ul', { class: 'name-list' }, other.map(nameCard)) : null);
  }
  function renderCheck() {
    const name = $('n-check').value.trim();
    if (!/[a-z]/i.test(name)) { $('n-check-out').textContent = ''; return; }
    const c = J.chaldean(name);
    $('n-check-out').textContent = t('total', { t: c.total, s: c.single });
  }

  /* ---------- naming kit (₹199, sold on the Kalpa site's pay page; the receipt is kept in this browser) ---------- */
  // The kit opens only with the Kalpa server's yes (POST /apps/api/unlock via src/unlock.js). A receipt typed by hand gets nothing.
  // The check runs once per page load, only when a receipt is stored, and sends only that receipt.
  const LS = (() => { try { return window.localStorage; } catch { return null; } })(); // null when the browser blocks storage
  let kitCheck = null; // null: not asked yet; 'busy'; or the answer {paid, why}
  function askServer() {
    if (kitCheck === 'busy') return;
    if (!U.readStored(LS)) { kitCheck = { paid: false, why: 'none' }; return; }
    kitCheck = 'busy';
    U.check(LS).then((r) => { kitCheck = r; }, () => { kitCheck = { paid: false, why: 'offline' }; })
      .then(() => { if (!$('view-kit').hidden) renderKit(); });
  }
  const WHY = { offline: 'kitR_offline', storage: 'kitR_storage', pending: 'kitR_pending', refunded: 'kitR_refunded', off: 'kitR_off',
    notFound: 'kitR_notFound', expired: 'kitR_expired', refused: 'kitR_refused', badId: 'kitR_badId' };
  const whyText = (w) => t(WHY[w] || WHY.offline);
  function kitPaid() {
    return !!(kitCheck && kitCheck !== 'busy' && K.kitUnlocked(store.get(U.KEY), kitCheck.paid === true));
  }
  function kitDate(iso) {
    return new Intl.DateTimeFormat(lang + '-IN', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }).format(new Date(iso + 'T00:00Z'));
  }
  function restoreForm() {
    const inp = h('input', { id: 'kit-pid', type: 'text', inputmode: 'text', autocomplete: 'off', autocapitalize: 'off', spellcheck: 'false',
      maxlength: '44', placeholder: 'pay_...', 'aria-describedby': 'kit-restore-msg' });
    const btn = h('button', { type: 'submit', class: 'btn ghost' }, t('kitRestoreBtn'));
    const msg = h('p', { id: 'kit-restore-msg', class: 'muted', 'aria-live': 'polite' });
    const f = h('form', { class: 'card noprint', id: 'kit-restore', novalidate: '' },
      h('label', { for: 'kit-pid' }, t('kitRestoreH')), inp, btn, msg);
    f.addEventListener('submit', (e) => {
      e.preventDefault();
      if (!U.PID.test(inp.value.trim())) { msg.className = 'err'; msg.textContent = whyText('badId'); inp.focus(); return; }
      btn.disabled = true; msg.className = 'muted'; msg.replaceChildren(h('span', { class: 'skel', 'aria-hidden': 'true' }), ' ', t('kitChecking'));
      U.restore(LS, inp.value).then((r) => {
        btn.disabled = false;
        if (r.ok) { kitCheck = null; renderKit(); return; }
        msg.className = 'err'; msg.textContent = whyText(r.why);
      }, () => { btn.disabled = false; msg.className = 'err'; msg.textContent = whyText('offline'); });
    });
    return f;
  }
  function renderKit() {
    const out = $('kit-out');
    if (!lastChart) { out.replaceChildren(h('p', { class: 'card muted' }, t('kitNeedStar'))); return; }
    const k = K.buildKit(J, D, N, lastChart.input);
    if (k.ready && kitCheck === null) askServer();
    const paid = kitPaid() && k.ready;
    const head = h('dl', { class: 'card kvs' },
      kv(t('nakshatra'), L(k.nakshatra.name), ', ', t('pada', { p: k.pada })),
      kv(t('rasi'), L(k.rasi.name)),
      kv(t('akshara'), h('span', { lang: 'te' }, k.syllable.te), ' · ', h('span', { lang: 'hi' }, k.syllable.dev), ' · ', h('span', { lang: 'en' }, k.syllable.ro)));
    const names = (paid ? k.names : k.names.slice(0, 3)).map((r) => {
      const li = nameCard(r);
      if (!r.own) li.append(h('p', { class: 'meta' }, t('kitOther')));
      return li;
    });
    const parts = [h('h2', { class: 'print-only' }, t('kitH')), head,
      h('h3', null, paid ? t('countNames', { n: k.names.length }) : t('kitPreview')), h('ul', { class: 'name-list' }, names)];
    if (paid) {
      parts.push(h('h3', null, t('kitDays')), h('p', { class: 'muted' }, t('kitDaysNote')),
        h('ol', { class: 'days' }, k.days.map((d) => h('li', { class: 'day card' }, h('p', { class: 'day-h' }, h('strong', null, kitDate(d.date))),
          h('p', null, L(d.tithi.pakshaName), ' ', L(d.tithi.name), ' · ', L(d.nakshatra.name))))),
        h('p', { class: 'disclaimer' }, t('disclaimer')));
      const pr = h('button', { type: 'button', class: 'btn gold noprint', id: 'kit-print' }, t('kitPrint'));
      pr.addEventListener('click', () => window.print());
      parts.push(pr);
    } else if (!k.ready) {
      parts.push(h('p', { class: 'card muted' }, t('kitThin', { n: k.ownCount, m: K.MIN_NAMES })));
    } else if (kitCheck === 'busy') {
      parts.push(h('p', { class: 'card muted', role: 'status' }, h('span', { class: 'skel', 'aria-hidden': 'true' }), ' ', t('kitChecking')));
    } else {
      if (kitCheck && kitCheck.why !== 'none') parts.push(h('p', { class: 'card err', role: 'status' }, whyText(kitCheck.why)));
      parts.push(h('a', { class: 'btn gold noprint', href: '/apps/pay/naming-kit/' }, t('kitPay')), restoreForm());
    }
    out.replaceChildren(...parts);
  }

  /* ---------- good days ---------- */
  function onDays(e) {
    e.preventDefault();
    $('days-err').textContent = '';
    try {
      const c = D.CITIES[Number($('d-city').value)];
      const days = J.muhuratDays($('d-from').value, Number($('d-days').value), c.lat, c.lon, c.tz);
      const hide = $('d-clear').checked;
      const shown = days.filter((d) => !hide || !d.flags.length);
      const items = shown.map((d) => {
        const flags = d.flags.map((f) => h('span', { class: 'flag' }, t(f === 'amavasya' ? 'avoidAmavasya' : 'avoidRikta')));
        const date = new Intl.DateTimeFormat(lang + '-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }).format(new Date(d.date + 'T00:00Z'));
        return h('li', { class: 'day card' + (d.flags.length ? ' avoid' : '') },
          h('p', { class: 'day-h' }, h('strong', null, date), h('span', null, L(d.vara.name))),
          h('p', null, L(d.tithi.pakshaName), ' ', L(d.tithi.name), ' ', h('span', { class: 'muted' }, d.tithi.endsAt ? t('until', { t: fmtTime(d.tithi.endsAt, c.tz) }) : '')),
          h('p', null, L(d.nakshatra.name), ' ', h('span', { class: 'muted' }, d.nakshatra.endsAt ? t('until', { t: fmtTime(d.nakshatra.endsAt, c.tz) }) : '')),
          h('p', { class: 'meta' }, t('sunrise', { t: fmtTime(d.sunrise.at, c.tz) }), d.sunrise.estimated ? ' ' + t('estimated') : ''),
          flags.length ? h('p', null, flags) : null);
      });
      $('d-list').replaceChildren(...(items.length ? items : [h('li', { class: 'card muted' }, t('noDays'))]));
    } catch (err) {
      $('days-err').textContent = errText(err);
    }
  }

  /* ---------- theme ---------- */
  function applyTheme(th) {
    if (th === 'light' || th === 'dark') document.documentElement.dataset.theme = th;
    else delete document.documentElement.dataset.theme;
  }
  function toggleTheme() {
    const dark = document.documentElement.dataset.theme
      ? document.documentElement.dataset.theme === 'dark'
      : matchMedia('(prefers-color-scheme: dark)').matches;
    const next = dark ? 'light' : 'dark';
    applyTheme(next);
    store.set(KEY.theme, next);
  }

  /* ---------- start ---------- */
  function init() {
    applyTheme(store.get(KEY.theme));
    $('d-from').value = todayISO();
    applyLabels();
    const saved = (() => { try { return JSON.parse(store.get(KEY.birth) || 'null'); } catch { return null; } })();
    if (saved) {
      $('b-date').value = saved.date || '';
      $('b-time').value = saved.time || '';
      $('b-city').value = saved.city || '0';
      if (saved.city === 'other') { $('b-lat').value = saved.lat; $('b-lon').value = saved.lon; $('b-tz').value = saved.tz; }
      $('b-remember').checked = true;
    }
    $('b-other').classList.toggle('hidden', $('b-city').value !== 'other');
    $('b-city').addEventListener('change', () => $('b-other').classList.toggle('hidden', $('b-city').value !== 'other'));
    $('star-form').addEventListener('submit', onStar);
    $('days-form').addEventListener('submit', onDays);
    ['n-syl', 'n-gender', 'n-num'].forEach((id) => $(id).addEventListener('change', renderNames));
    $('n-letter').addEventListener('input', renderNames);
    $('n-check').addEventListener('input', renderCheck);
    document.querySelectorAll('.tab').forEach((b) => b.addEventListener('click', () => show(b.dataset.view)));
    document.querySelectorAll('[data-lang]').forEach((b) => b.addEventListener('click', () => {
      lang = b.dataset.lang; store.set(KEY.lang, lang); applyLabels(); renderStar();
    }));
    $('theme').addEventListener('click', toggleTheme);
    // Delete keeps the old details in memory for 10 seconds with an Undo button (audit 17 Dec 2026, UX 19).
    let undoTimer = 0;
    $('clear').addEventListener('click', () => {
      const old = store.get(KEY.birth), out = $('cleared');
      store.del(KEY.birth); $('b-remember').checked = false;
      clearTimeout(undoTimer);
      if (!old) { out.textContent = t('cleared'); return; }
      const undo = h('button', { type: 'button', class: 'btn ghost', id: 'undo-clear' }, t('undo'));
      undo.addEventListener('click', () => {
        clearTimeout(undoTimer); store.set(KEY.birth, old); $('b-remember').checked = true; out.textContent = t('restored');
      });
      out.replaceChildren(t('cleared'), ' ', undo);
      undoTimer = setTimeout(() => { out.textContent = t('cleared'); }, 10000);
    });
    show(['names', 'days', 'about'].includes(location.hash.slice(1)) ? location.hash.slice(1) : 'star');
  }
  init();
})();
