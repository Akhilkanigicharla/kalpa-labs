/* Kalpa Jyotish naming kit (Akhil, 12 Dec 2026: yes to a ₹199 one-time "Telugu naming kit").
   Pure data from the same calculations the app shows: birth star, pada, naming syllable in Telugu, Devanagari and English,
   names (own syllable first, then the star's other padas), and days for the naming ceremony from day 11 after birth that
   avoid amavasya and rikta tithi. The family priest picks the muhurtham; the kit says so.
   Sale gate: a kit is "ready" only when its own syllable has MIN_NAMES names (11 Dec: 33 of 108 syllables have none). */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.JyotishKit = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  const MIN_NAMES = 10, MAX_NAMES = 30, MAX_DAYS = 10, FROM_DAY = 11, SCAN_DAYS = 60;

  function buildKit(J, D, N, input) {
    const chart = J.birthChart(input);
    const nk = chart.nakshatra, star = D.NAKSHATRAS[nk.index];
    const seen = new Set(), names = [];
    const add = (rows, own, from) => { for (const r of rows) { if (names.length >= MAX_NAMES || seen.has(r.en)) continue; seen.add(r.en); names.push({ ...r, own, from }); } };
    const ownDev = star.ak[nk.pada - 1];
    add(J.suggestNames(N, ownDev, {}), true, ownDev);
    star.ak.forEach((a, p) => { if (p !== nk.pada - 1) add(J.suggestNames(N, a, {}), false, a); });
    const { y, mo, d } = J.parseDate(input.date);
    const start = new Date(Date.UTC(y, mo - 1, d + FROM_DAY)).toISOString().slice(0, 10);
    const days = J.muhuratDays(start, SCAN_DAYS, input.lat, input.lon, input.tz).filter((x) => !x.flags.length).slice(0, MAX_DAYS);
    const own = names.filter((x) => x.own).length;
    return { chart, nakshatra: nk, pada: nk.pada, rasi: chart.rasi, syllable: nk.akshara, names, days, ownCount: own, ready: own >= MIN_NAMES };
  }

  // How many of the 108 syllables could be sold today: ready (>= MIN_NAMES), thin (1 to MIN_NAMES-1), none.
  function coverage(J, D, N) {
    let ready = 0, thin = 0, none = 0;
    for (const star of D.NAKSHATRAS) for (const a of star.ak) {
      const n = J.suggestNames(N, a, {}).length;
      if (n >= MIN_NAMES) ready++; else if (n > 0) thin++; else none++;
    }
    return { total: ready + thin + none, ready, thin, none };
  }

  /* Paid kit unlock (audit 17 Dec 2026, engineering 6): the pay page stores a server-signed unlock in this browser, but only
     the Kalpa server can check its signature (POST /apps/api/unlock), and this app makes no network calls (connect-src 'none').
     So a stored unlock opens the kit only with the server's yes (serverOk === true); shape alone, or one typed by hand, never does. */
  function kitUnlocked(raw, serverOk) {
    if (serverOk !== true) return false;
    try {
      const u = JSON.parse(raw || 'null');
      return !!(u && u.item === 'naming-kit' && /^pay_[A-Za-z0-9]{6,40}$/.test(String(u.pid)) && /^[a-f0-9]{64}$/.test(String(u.sig)));
    } catch { return false; }
  }

  return { buildKit, coverage, kitUnlocked, MIN_NAMES, MAX_NAMES, MAX_DAYS, FROM_DAY };
});
