/* Kalpa worldwide prices (22 Dec 2026, Akhil: "All our products are world wide so prepare them accordingly").
   Add <script src="/region.js" defer></script> to a page, then mark it up:
     data-region-only="in" | "intl"   shown only to visitors in India / outside India
     data-price-in="₹299" data-price-intl="$9"   text set to the visitor's price
     data-hold-hide                   hidden for EU/UK visitors while direct sales there wait (VAT, see below)
     data-hold-show                   shown only to EU/UK visitors while they wait (hidden attribute in the HTML)
     data-region-switch               an empty <button type="button">: lets a visitor switch India / outside India
     <time data-local datetime="2026-12-28T10:00:00+05:30">28 Dec, 10:00 AM IST</time>   shown in the visitor's own zone
   Without JavaScript, or until the region is known, the page shows everything, so nobody sees a blank price.
   Rules match netlify/functions/_region/core.mjs (tests/region.test.mjs checks the EU/UK list and India zones match).
   EU/UK hold: both charge VAT on a foreign seller's digital sales from the first sale (legal-tax.md section 5,
   00-hq/research/worldwide-2026-12-22/). Akhil chose Dodo (seller of record) for them; the server lifts the hold once Dodo is on,
   and the app pay page then shows Dodo, not PayPal, to EU/EEA/UK visitors. */
var KalpaRegion = (function () {
  'use strict';
  var EU_EEA_UK = ['AT','BE','BG','HR','CY','CZ','DK','EE','FI','FR','DE','GR','HU','IE','IT','LV','LT','LU','MT','NL',
    'PL','PT','RO','SK','SI','ES','SE','IS','LI','NO','GB'];
  var INDIA_TZ = ['Asia/Kolkata', 'Asia/Calcutta'];
  var KEY = 'kl-region';
  var state = { region: '', hold: false, country: '', chosen: false };

  function fromTimeZone(tz) {
    if (typeof tz !== 'string' || tz.indexOf('/') < 0) return '';
    return INDIA_TZ.indexOf(tz) >= 0 ? 'in' : 'intl';
  }
  function clean(r) { return r === 'in' || r === 'intl' ? r : ''; }

  function apply(doc, s) {
    var r = s.region;
    if (!r) return;
    doc.documentElement.setAttribute('data-region', r);
    var i, el, list;
    list = doc.querySelectorAll('[data-region-only]');
    for (i = 0; i < list.length; i++) { el = list[i]; el.hidden = el.getAttribute('data-region-only') !== r; }
    list = doc.querySelectorAll('[data-price-in][data-price-intl]');
    for (i = 0; i < list.length; i++) { el = list[i]; el.textContent = el.getAttribute(r === 'in' ? 'data-price-in' : 'data-price-intl'); }
    var hold = s.hold && r === 'intl';
    list = doc.querySelectorAll('[data-hold-hide]');
    for (i = 0; i < list.length; i++) { if (hold) list[i].hidden = true; }
    list = doc.querySelectorAll('[data-hold-show]');
    for (i = 0; i < list.length; i++) { list[i].hidden = !hold; }
    list = doc.querySelectorAll('[data-region-switch]');
    for (i = 0; i < list.length; i++) {
      list[i].textContent = r === 'in' ? 'Paying from outside India? Show US dollar prices' : 'Paying from India? Show rupee prices';
    }
  }

  function localTimes(doc) {
    var list = doc.querySelectorAll('time[data-local][datetime]');
    for (var i = 0; i < list.length; i++) {
      var el = list[i], iso = el.getAttribute('datetime'), d = new Date(iso);
      if (isNaN(d.getTime())) continue;
      var hasTime = /T\d\d:\d\d/.test(iso);
      try {
        var f = new Intl.DateTimeFormat(undefined, hasTime ? { dateStyle: 'medium', timeStyle: 'short', timeZoneName: 'short' } : { dateStyle: 'medium' });
        if (!el.title) el.title = el.textContent;   // the original (IST) wording stays one hover or long-press away
        el.textContent = f.format(d);
      } catch (e) { /* old browser: keep the IST text */ }
    }
  }

  function start() {
    var doc = document, saved = '';
    try { saved = clean(localStorage.getItem(KEY)); } catch (e) {}
    var guess = '';
    try { guess = fromTimeZone(Intl.DateTimeFormat().resolvedOptions().timeZone); } catch (e) {}
    localTimes(doc);
    var buttons = doc.querySelectorAll('[data-region-switch]');
    for (var i = 0; i < buttons.length; i++) {
      buttons[i].addEventListener('click', function () {
        state.region = state.region === 'in' ? 'intl' : 'in'; state.chosen = true;
        try { localStorage.setItem(KEY, state.region); } catch (e) {}
        apply(doc, state);
      });
    }
    var done = function (srv) {
      state.country = srv && srv.country || '';
      state.hold = !!(srv && srv.hold);
      state.region = saved || clean(srv && srv.region) || guess;
      state.chosen = !!saved;
      apply(doc, state);
      try { doc.dispatchEvent(new CustomEvent('kalpa:region', { detail: { region: state.region, hold: state.hold, country: state.country } })); } catch (e) {}
    };
    var ctrl = typeof AbortController === 'function' ? new AbortController() : null;
    var to = setTimeout(function () { if (ctrl) ctrl.abort(); }, 2500);
    fetch('/api/region', { credentials: 'omit', cache: 'no-store', signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (j) { clearTimeout(to); done(j); }, function () { clearTimeout(to); done(null); });
  }

  var api = { state: state, fromTimeZone: fromTimeZone, apply: apply, EU_EEA_UK: EU_EEA_UK, INDIA_TZ: INDIA_TZ };
  if (typeof document !== 'undefined' && typeof fetch === 'function') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
  }
  return api;
})();
