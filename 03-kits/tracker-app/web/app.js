// Kalpa study tracker v2 (A368): screens, storage and wiring. Logic lives in core.js (KT), words in labels.json.
// No network except our own kit.json + labels.json; no accounts, no tracking. DOM is built with textContent only.
(function () {
  'use strict';
  var KT = window.KT, kit, L, S, view = 'today', canSave = true, KEY, installEvt = null, toastTimer = 0;
  var app = document.getElementById('app'), tabs = document.getElementById('tabs'), dlg = document.getElementById('dlg');
  var SVGNS = 'http://www.w3.org/2000/svg';
  var ICON = {   // 24px outline icons, currentColor (one set, 2px stroke beside semibold labels)
    today: 'M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM9 16l2 2 4-4',
    progress: 'M12 3a9 9 0 1 0 9 9M12 3v9h9M12 3a9 9 0 0 1 9 9',
    mocks: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
    more: 'M4 6h16M4 12h16M4 18h16',
    check: 'M5 12.5l4.5 4.5L19 7',
    flame: 'M12 22c4 0 7-3 7-7 0-3-2-6-4-8 0 3-2 4-3 4 0-3-1-6-4-9 0 4-5 7-5 13 0 4 4 7 9 7z',
    alert: 'M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z',
    trash: 'M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14',
    chev: 'M6 9l6 6 6-6',
    clock: 'M12 7v5l3 2M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z',
    plus: 'M12 5v14M5 12h14',
    party: 'M4 20l4-12 8 8-12 4zM14 4l1 2M19 9l2-1M17 3l-1 3M20 13l-3-1',
    book: 'M4 5a2 2 0 0 1 2-2h5v17H6a2 2 0 0 0-2 2V5zM20 5a2 2 0 0 0-2-2h-5v17h5a2 2 0 0 1 2 2V5z',
    back: 'M15 18l-6-6 6-6',
    bell: 'M6 8a6 6 0 1 1 12 0c0 7 3 8 3 8H3s3-1 3-8M10 21h4',
    close: 'M6 6l12 12M18 6L6 18'
  };

  // ---------- tiny DOM helpers (textContent only) ----------
  function h(tag, attrs, kids) {
    var e = document.createElement(tag);
    for (var k in attrs || {}) {
      if (k === 'text') e.textContent = attrs[k];
      else if (k === 'on') for (var ev in attrs.on) e.addEventListener(ev, attrs.on[ev]);
      else if (attrs[k] !== null && attrs[k] !== undefined && attrs[k] !== false) e.setAttribute(k, attrs[k] === true ? '' : attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return e;
  }
  function svg(name, cls) {
    var s = document.createElementNS(SVGNS, 'svg'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true');
    if (cls) s.setAttribute('class', cls);
    var p = document.createElementNS(SVGNS, 'path'); p.setAttribute('d', ICON[name]); p.setAttribute('fill', 'none'); p.setAttribute('stroke', 'currentColor');
    p.setAttribute('stroke-width', '2'); p.setAttribute('stroke-linecap', 'round'); p.setAttribute('stroke-linejoin', 'round'); s.appendChild(p);
    return s;
  }
  function sv(tag, attrs) { var e = document.createElementNS(SVGNS, tag); for (var k in attrs) e.setAttribute(k, attrs[k]); return e; }
  function t(key, vars) {
    var s = (L[S ? S.lang : 'en'] || L.en)[key]; if (s == null) s = L.en[key] || key;
    return s.replace(/\{(\w+)\}/g, function (_, k) { return vars && vars[k] != null ? vars[k] : ''; });
  }
  function day() { return KT.iso(new Date()); }
  function fmtDate(s) {
    try { return KT.isIso(s) ? new Date(s + 'T00:00:00').toLocaleDateString(S.lang === 'en' ? 'en-IN' : S.lang + '-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : s; }
    catch (e) { return s; }
  }
  function fmtDay(s) {   // "Mon, 28 Dec": the weekday matters when choosing a start day
    try { return new Date(s + 'T00:00:00').toLocaleDateString(S.lang === 'en' ? 'en-IN' : S.lang + '-IN', { weekday: 'short', day: 'numeric', month: 'short' }); }
    catch (e) { return s; }
  }
  function name(x) { return x && (S.lang !== 'en' && x[S.lang] ? x[S.lang] : x.en); }

  // ---------- storage: phone only, every access in try/catch ----------
  function load() {
    try {
      var raw = window.localStorage.getItem(KEY);
      if (raw) { var r = KT.importState(raw, kit); if (r.ok) { r.state.welcomed = JSON.parse(raw).welcomed === true; return r.state; } }
    } catch (e) { canSave = false; }
    return KT.fresh(kit, day());
  }
  function save() {
    if (!canSave) return warn(t('nosave'));
    try { window.localStorage.setItem(KEY, KT.exportState(S)); } catch (e) { canSave = false; warn(t('nosave')); }
  }
  function reload() {   // another open copy (a second tab or the installed app) may have saved since: take its progress, never a blank one
    try { var raw = window.localStorage.getItem(KEY); if (canSave && raw && KT.importState(raw, kit).ok) S = load(); } catch (e) { /* keep what is on screen */ }
  }
  function warn(msg) { var w = document.getElementById('warn'); w.textContent = msg; w.hidden = !msg; }

  // ---------- chrome ----------
  function applyLang() {
    document.documentElement.lang = S.lang;
    document.getElementById('appName').textContent = t('app');
  }
  function applyTheme() {
    var r = document.documentElement;
    if (S.theme === 'system') r.removeAttribute('data-theme'); else r.setAttribute('data-theme', S.theme);
    var metas = document.querySelectorAll('meta[name=theme-color]');
    for (var i = 0; i < metas.length; i++) {
      var dark = S.theme === 'dark' || (S.theme === 'system' && metas[i].media.indexOf('dark') >= 0);
      if (S.theme !== 'system') metas[i].setAttribute('content', dark ? '#17301F' : '#1D3A25');
    }
  }
  function streakChip() {
    var c = document.getElementById('streak'), s = KT.streak(S.days, day());
    c.textContent = ''; c.className = 'chip' + (s.doneToday ? '' : ' cold');
    c.appendChild(svg('flame'));
    c.appendChild(document.createTextNode(s.count === 0 ? t('streak_0') : s.count === 1 ? t('streak_1') : t('streak', { n: s.count })));
    c.setAttribute('aria-label', (s.count === 1 ? t('streak_1') : t('streak', { n: s.count })) + (s.doneToday ? '' : '. ' + (s.count ? t('streak_keep') : t('streak_0'))));
  }
  function buildTabs() {
    tabs.textContent = '';
    var inner = h('div', { class: 'tabs-in' });
    [['today', 'nav_today'], ['progress', 'nav_progress'], ['mocks', 'nav_mocks'], ['more', 'nav_more']].forEach(function (x) {
      var b = h('button', { class: 'tab', type: 'button', 'aria-current': (view === 'help' ? 'more' : view === 'guide' || view === 'methods' ? 'today' : view) === x[0] ? 'page' : null, on: { click: function () { go(x[0]); } } },
        [svg(x[0]), h('span', { text: t(x[1]) })]);
      inner.appendChild(b);
    });
    tabs.appendChild(inner); tabs.hidden = false;
  }
  function toast(msg, undoFn) {
    var el = document.getElementById('toast'); el.textContent = '';
    el.appendChild(h('span', { text: msg }));
    if (undoFn) el.appendChild(h('button', { type: 'button', text: t('undo'), on: { click: function () { undoFn(); el.hidden = true; } } }));
    el.hidden = false; clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.hidden = true; }, undoFn ? 10000 : 3500);
  }
  // The screen's name lives in the address (#mocks), so a reload stays on the same screen and the phone's Back button goes one screen back.
  var VIEWS = ['today', 'progress', 'mocks', 'more', 'help', 'guide', 'methods', 'test'];
  function fromHash() { var v = location.hash.slice(1); return VIEWS.indexOf(v) >= 0 ? v : 'today'; }
  function go(v) {
    if (v !== fromHash()) { try { history.pushState(null, '', v === 'today' ? location.pathname + location.search : '#' + v); } catch (e) { /* file: pages: stay without it */ } }
    view = v; clearTimeout(toastTimer); document.getElementById('toast').hidden = true; render(); window.scrollTo(0, 0);
  }
  function render() {
    applyLang(); streakChip(); buildTabs();
    app.textContent = ''; app.removeAttribute('aria-busy');
    clearInterval(tTimer); tTimer = null;
    var screen = { today: today, progress: progress, mocks: mocks, more: more, help: help, guide: guide, methods: methods, test: testView }[view]();
    screen.classList.add('screen'); app.appendChild(screen);
  }

  // ---------- Today: one job, tick what you finished ----------
  function hero() {
    var c = KT.countdown(K(), day(), S.target), past = S.target && S.target < day();
    if (!c) return h('section', { class: 'hero' }, [h('div', { class: 'stack' }, [h('b', { text: past ? t('date_past', { date: fmtDate(S.target) }) : t('no_date') }),
      h('p', { text: t('no_date_sub') }), h('button', { type: 'button', class: 'btn on-hero', text: t('date_add'), on: { click: dateDialog } })])]);
    if (c.days === 0) return h('section', { class: 'hero' }, [h('div', {}, [h('b', { text: t('exam_today') })])]);
    if (c.win) return h('section', { class: 'hero' }, [h('div', { class: 'stack' }, [h('b', { text: t('win_on', { date: fmtDate(c.date) }) }),   // a started window: the student's own day is on the admit card
      h('p', { text: t('win_sub') }), h('button', { type: 'button', class: 'btn on-hero', text: t('date_add'), on: { click: dateDialog } })])]);
    var tag = c.own ? ' ' + (officialNext() ? t('own_date') : t('tentative')) : tentative(c.date) ? ' ' + t('tentative') : '';   // a guessed date is tentative too
    return h('section', { class: 'hero', 'aria-label': c.days + ' ' + t('days_left') }, [
      h('span', { class: 'big num', text: String(c.days) }),
      h('div', {}, [h('b', { text: c.days === 1 ? t('days_left_1') : t('days_left') }), h('p', { text: t('exam_on', { date: fmtDate(c.date) }) + tag })])]);
  }
  // "My papers": the kit as this student takes it (a paper they do not take leaves the plan; nothing is deleted).
  function K() { return KT.scope(kit, (S && S.skip) || [], (S && S.skipSub) || []); }
  function subTopics(i) { return kit.topics.filter(function (x) { return x.sub === i; }).length; }
  function papersDialog() {
    var offP = {}, offS = {}, pb = [], sb = [], err = h('span', { class: 'err', role: 'alert' }), rows = [];
    (S.skip || []).forEach(function (i) { offP[i] = 1; }); (S.skipSub || []).forEach(function (i) { offS[i] = 1; });
    kit.papers.forEach(function (pp, i) {
      var subs = kit.subjects.map(function (x, j) { return x.p === i ? j : -1; }).filter(function (j) { return j >= 0; });
      var id = 'pk-' + i, cb = h('input', { type: 'checkbox', id: id, class: 'cb', checked: !offP[i] }), mine = [];
      pb.push(cb);
      rows.push(h('label', { class: 'w-row pk', for: id }, [cb, h('span', { class: 'tb' }, [h('b', { text: name(pp) }),
        h('span', { class: 'muted small num', text: (pp.m ? t('marks_n', { m: pp.m }) + ' · ' : '') + t('sub_count', { n: subs.reduce(function (a, j) { return a + subTopics(j); }, 0) }) })])]));
      if (kit.pick && subs.length > 1) subs.forEach(function (j) {          // sections of a paper, where a kit has either/or sections
        var sid = 'pks-' + j, c2 = h('input', { type: 'checkbox', id: sid, class: 'cb', checked: !offP[i] && !offS[j], disabled: !!offP[i] });
        sb.push([j, c2, cb]); mine.push(c2);
        rows.push(h('label', { class: 'w-row pk pks', for: sid }, [c2, h('span', { class: 'tb' }, [h('span', { text: name(kit.subjects[j]) }), h('span', { class: 'muted small num', text: t('sub_count', { n: subTopics(j) }) })])]));
      });
      cb.addEventListener('change', function () { mine.forEach(function (c) { c.disabled = !cb.checked; c.checked = cb.checked; }); });
    });
    openDialog(t('pick_title'), [h('p', { class: 'muted', text: t('pick_sub') }), h('div', { class: 'card w-card' }, rows), err], t('pick_save'), 'primary', function () {
      var skip = pb.map(function (b, i) { return b.checked ? -1 : i; }).filter(function (i) { return i >= 0; });
      var skipSub = sb.filter(function (x) { return x[2].checked && !x[1].checked; }).map(function (x) { return x[0]; });
      if (KT.scope(kit, skip, skipSub) === kit && (skip.length || skipSub.length)) { err.textContent = t('pick_one'); pb[0].focus(); return false; }
      S.skip = KT.checkSkip(skip, kit); S.skipSub = KT.checkSkip(skipSub, kit, true); S.picked = true; save(); render(); toast(t('pick_saved')); return true;
    }, pb[0]);
  }
  function papersBtn() {
    var on = kit.papers.length - (S.skip || []).length;
    return h('button', { type: 'button', class: 'btn wide', text: t('pick_state', { a: on, b: kit.papers.length }), on: { click: papersDialog } });
  }
  // ---------- live updates: new official dates reach a student who already has the app ----------
  // When the phone is online the app asks its own host for live.json (small, never cached). If the dates there are newer than
  // the app's, they are used at once and a card on Today says what changed; a changed topic list offers a refresh.
  // The accepted file is kept on the phone, so the news is still there offline until the app itself has updated.
  var LIVE = { busy: false, state: '', news: null }, LIVE_EVERY = 6 * 3600 * 1000;
  function liveKey() { return KEY + ':live'; }
  function liveGet() { try { var x = JSON.parse(localStorage.getItem(liveKey()) || '{}'); return x && typeof x === 'object' ? x : {}; } catch (e) { return {}; } }
  function liveSet(x) { try { localStorage.setItem(liveKey(), JSON.stringify(x)); } catch (e) { /* storage blocked: the check still works for this visit */ } }
  function liveApply(data) {            // data has passed KT.checkLive
    var news = KT.liveNews(kit, data);
    if (!news) { LIVE.news = null; return; }
    if (!kit.dates0) kit.dates0 = kit.dates;                 // the app's own rows, for "what is new"
    news = KT.liveNews({ rev: kit.rev, trev: kit.trev, dates: kit.dates0 }, data);
    kit.dates = data.dates; LIVE.news = news;
  }
  function liveBoot() {                 // offline or between checks: use what the phone already accepted for this build
    var m = liveGet(), d0 = m.data && typeof m.data === 'object' ? m.data : {};          // stored after checking; checked again on the way back in
    var data = m.base === kit.rev ? KT.checkLive({ v: 1, id: kit.id, rev: d0.rev, trev: d0.trev, checked: d0.checked, dates: d0.dates }, kit) : null;
    if (data) liveApply(data); else if (m.data) liveSet({ at: m.at, seen: m.seen });
  }
  function liveCheck(force, cb) {
    if (LIVE.busy || !kit.rev || location.protocol === 'file:') return;
    var m = liveGet(), now = Date.now();
    if (navigator.onLine === false) { LIVE.state = 'off'; if (cb) cb(); return; }
    if (!force && m.at && now - m.at < LIVE_EVERY && now >= m.at) return;
    LIVE.busy = true;
    getJSON('live.json?t=' + now).then(function (raw) {
      var data = KT.checkLive(raw, kit);
      if (!data) throw new Error('bad live file');
      var had = LIVE.news && LIVE.news.rev;
      liveSet({ at: now, seen: m.seen, base: kit.rev, data: data.rev === kit.rev ? undefined : data });
      if (data.rev === kit.rev) { if (kit.dates0) kit.dates = kit.dates0; LIVE.news = null; } else liveApply(data);
      LIVE.state = 'ok';
      if (LIVE.news && navigator.serviceWorker && navigator.serviceWorker.getRegistration) navigator.serviceWorker.getRegistration().then(function (r) { if (r) r.update(); }).catch(function () {});
      if (S.welcomed && !dlg.open && ((LIVE.news && LIVE.news.rev) !== had || view === 'more')) render();
    }).catch(function () { LIVE.state = navigator.onLine === false ? 'off' : 'fail'; }).then(function () { LIVE.busy = false; if (cb) cb(); });
  }
  function liveCard() {
    var n = LIVE.news, m = liveGet();
    if (!n || m.seen === n.rev) return null;
    var rows = n.added.slice(0, 4).map(function (x) {
      return h('li', {}, [h('b', { class: 'num', text: fmtDate(x.date) + (x.end ? ' – ' + fmtDate(x.end) : '') }), h('span', { text: S.lang === 'te' && x.event_te ? x.event_te : x.event }),
        h('a', { class: 'small', href: x.source, target: '_blank', rel: 'noopener noreferrer', text: t('live_source') })]);
    });
    var c = KT.countdown(kit, day(), ''), kids = [h('b', { text: t('live_title') }), rows.length ? h('ul', { class: 'live-rows' }, rows) : h('p', { class: 'muted', text: t('live_generic') })];
    if (S.target && c && n.added.some(function (x) { return x.exam; })) kids.push(h('p', { class: 'muted small', text: t('live_own', { date: fmtDate(S.target) }) }),
      h('button', { type: 'button', class: 'btn wide', text: t('live_use_official'), on: { click: function () { S.target = ''; save(); render(); } } }));
    if (n.build) kids.push(h('p', { class: 'muted small', text: t('live_refresh_sub') }), h('button', { type: 'button', class: 'btn wide', text: t('live_refresh'), on: { click: liveRefresh } }));
    kids.push(h('button', { type: 'button', class: 'btn primary wide', text: t('live_ok'), on: { click: function () { var z = liveGet(); z.seen = n.rev; liveSet(z); render(); } } }));
    return h('section', { class: 'card stack live', role: 'status' }, kids);
  }
  function liveRefresh() {              // fetch the new build, then reload once it is in charge (or after 6 s, whichever comes first)
    var done = false, go = function () { if (!done) { done = true; location.reload(); } };
    try { navigator.serviceWorker.addEventListener('controllerchange', go); navigator.serviceWorker.getRegistration().then(function (r) { if (r) r.update(); }); } catch (e) {}
    setTimeout(go, 6000);
  }
  function liveStatus() {
    var m = liveGet(), when = m.at ? new Date(m.at) : null, txt;
    try { txt = when ? t('live_checked', { when: fmtDate(KT.iso(when)) + ', ' + when.toLocaleTimeString(S.lang === 'en' ? 'en-IN' : S.lang + '-IN', { hour: 'numeric', minute: '2-digit' }) }) : t('live_never'); }
    catch (e) { txt = t('live_never'); }
    if (navigator.onLine === false) txt = t('live_off') + (when ? ' ' + txt : '');
    return h('p', { class: 'muted small live-status', text: txt });
  }
  function partLabel(tp) { return t('part_of', { head: S.lang === 'te' && tp.head_te ? tp.head_te : tp.head, a: tp.part[0], b: tp.part[1] }); }   // a long official line is cut into portions; this keeps its heading
  // The plan in plain words: pace, revisions a day, where the first round ends, and a straight warning when the days are too few.
  function planLines() {
    var p = KT.plan(K(), S, day()), out = [], k = (kit.plan.revision || []).length;
    function line(text, warn) { out.push(h('p', { class: warn ? 'stretch' : 'muted small', role: warn ? 'note' : null }, warn ? [svg('alert'), h('span', { text: text })] : [text])); }
    if (!p.left || !p.perDay) return out;
    if (p.start > day()) line(t('plan_begins', { date: fmtDay(p.start) }));
    line(p.tight ? t('load_fit', { n: p.perDay }) : p.depth > 1 ? t('plan_deep', { q: p.depth, n: p.perDay }) : t('load_sub', { n: p.perDay }));
    if (p.revs >= 1) line(t('plan_revs', { k: k, n: p.revs }));
    if (p.revLate) line(t('plan_rev_late'), true);
    if (p.unfit) line(t('plan_unfit', { n: p.perDay, x: p.unfit, date: fmtDate(p.date) }), true);
    else if (p.finish) line(t(p.days === null ? 'plan_finish' : p.finish <= KT.addDays(p.date, -14) ? 'plan_finish_ok' : 'plan_finish_late', { date: fmtDate(p.finish) }));
    if (p.days === null) line(t('plan_nodate'));
    return out;
  }
  function tentative(d) { return kit.dates.some(function (x) { return x.exam && x.date === d && /tentative/i.test(x.event); }); }
  function officialNext() { return KT.countdown(K(), day(), ''); }
  function today() {
    var d = day(), plan = KT.today(K(), S, d), c = KT.countdown(K(), d, S.target), out = h('div', {});
    out.appendChild(hero());
    var news = liveCard(); if (news) out.appendChild(news);
    var pl = KT.plan(K(), S, d);
    if (c && c.finalStretch && c.days > 0 && !pl.unfit) out.appendChild(h('p', { class: 'stretch', role: 'note' }, [svg('alert'), h('span', { text: t('final', { n: c.days }) })]));
    if (kit.pick && !S.picked) out.appendChild(h('section', { class: 'card stack papers-ask' }, [h('b', { text: t('pick_title') }), h('p', { class: 'muted', text: t('pick_prompt', { n: kit.papers.length }) }),
      h('ul', { class: 'papers-list' }, kit.papers.map(function (pp) { return h('li', { text: name(pp) }); })),   // name every paper, e.g. Paper II (Classes VI to VIII)
      h('button', { type: 'button', class: 'btn primary wide', text: t('pick_btn'), on: { click: papersDialog } })]));
    if (pl.unfit) out.appendChild(h('p', { class: 'stretch', role: 'note' }, [svg('alert'), h('span', { text: t('plan_unfit', { n: pl.perDay, x: pl.unfit, date: fmtDate(pl.date) }) })]));
    if (plan.waiting) out.appendChild(h('section', { class: 'card stack' }, [h('b', { text: t('wait_title', { date: fmtDay(plan.waiting) }) }), h('p', { class: 'muted', text: t('wait_sub') }),
      h('button', { type: 'button', class: 'btn wide', text: t('wait_now'), on: { click: function () { S.begin = ''; save(); render(); } } })]));
    var gs = gettingStarted(plan); if (gs) out.appendChild(gs);
    out.appendChild(h('button', { type: 'button', class: 'btn wide know', on: { click: function () { go('guide'); } } }, [svg('book'), h('span', { text: t('guide_title') + ': ' + t('guide_sub') }), svg('chev', 'go')]));
    out.appendChild(timerCard(plan));
    var due = KT.mistakesDue(S, d);
    if (due.length) {
      out.appendChild(h('div', { class: 'h' }, [h('h2', { text: t('mis_due_title') }), h('span', { class: 'num', text: t('left', { n: due.length }) })]));
      out.appendChild(h('p', { class: 'muted small', text: t('mis_due_sub') }));
      var ml = h('div', { class: 'stack' }); due.slice(0, 5).forEach(function (m) { ml.appendChild(retryCard(m)); });
      out.appendChild(ml);
      if (due.length > 5) out.appendChild(h('p', { class: 'muted small', text: t('later', { n: due.length - 5 }) }));
    }
    out.appendChild(h('div', { class: 'h' }, [h('h2', { text: t('today_title') }), plan.left ? h('span', { class: 'num', text: t('left', { n: plan.left }) }) : null]));
    if (!plan.left && !plan.waiting) {
      out.appendChild(h('div', { class: 'card empty' }, [svg('party'), h('b', { text: plan.finished ? t('finished') : t('all_done') }),
        h('p', { class: 'muted', text: plan.finished ? t('finished_sub') : t('all_done_sub') })]));
    }
    var nNew = plan.tasks.filter(function (x) { return !x.done && x.kind === 'learn'; }).length, nRev = plan.left - nNew;
    if (plan.left) out.appendChild(h('p', { class: 'muted coach', text: t(nNew && nRev ? 'coach' : nNew ? 'coach_new' : 'coach_rev', { a: nNew, b: nRev }) }));
    var list = h('ul', { class: 'tasks' });
    plan.tasks.forEach(function (x) {
      var meta = [h('span', { class: 'tag' + (x.kind === 'revise' ? ' rev' : ''), text: x.kind === 'learn' ? (x.of > 1 ? t('tag_sit', { a: x.sit, b: x.of }) + ' · ' + roleName(KT.dayRoles(x.of)[Math.min(x.sit, x.of) - 1]) : t('tag_new')) : t('tag_rev', { a: x.step || '', b: (kit.plan.revision || []).length }) }),
        h('span', { text: x.topic.part ? partLabel(x.topic) : name(kit.subjects[x.topic.sub]) })];
      if (x.kind === 'revise' && x.done) meta[0].textContent = t('tag_rev', { a: KT.topicState(S, x.topic.id).r, b: kit.plan.revision.length });
      if (x.late > 0 && !x.done) meta.push(h('span', { class: 'late', text: t('tag_late', { n: x.late }) }));
      var b = h('button', { type: 'button', class: 'task' + (x.done ? ' done' : ''), 'aria-pressed': x.done ? 'true' : 'false', 'data-fk': x.kind + ':' + x.topic.id,
        on: { click: function () { tap(x, b); } } }, [h('span', { class: 'tick' }, [svg('check')]), h('span', { class: 'tb' }, [h('span', { class: 'tn', text: name(x.topic) }), h('span', { class: 'tm' }, meta)])]);
      list.appendChild(h('li', { class: 'trow' }, [b, h('button', { type: 'button', class: 'icon-btn how', 'aria-label': t('g_btn') + ': ' + name(x.topic),
        on: { click: function () { topicGuide(x.topic, x); } } }, [svg('book'), h('span', { text: t('g_short') })])]));
    });
    if (plan.tasks.length) out.appendChild(list);
    if (plan.later) out.appendChild(h('p', { class: 'muted small', text: t('later', { n: plan.later }) }));
    out.appendChild(h('div', { class: 'stack acts' }, [
      h('button', { type: 'button', class: 'btn wide', on: { click: function () { mistakeForm(''); } } }, [svg('plus'), t('mis_add')]),
      methodCard((KT.daysBetween('2026-01-01', d) % METHODS + METHODS) % METHODS + 1, true)]));
    return out;
  }

  // "Getting started" (endowed progress): real steps only, each ticked from what the app knows has happened (KT.setupSteps).
  // It goes away once every step is done, or when the student closes it.
  function gettingStarted(plan) {
    var g = KT.setupSteps(K(), S);
    if (g.all || S.gsOff) return null;
    var next = plan.tasks.filter(function (x) { return !x.done; })[0];
    var act = { cal: function () { go('more'); var f = document.getElementById('f-remind'); if (f) { f.focus({ preventScroll: true }); f.scrollIntoView({ block: 'center' }); } },
      first: next ? function () { var b = app.querySelector('.task:not(.done)'); if (b) { b.focus({ preventScroll: true }); b.scrollIntoView({ block: 'center' }); } } : null };
    var rows = g.steps.map(function (x) {
      var txt = t('gs_' + x.k, { n: x.n }), kids = [h('span', { class: 'dot', role: 'img', 'aria-label': t(x.done ? 'gs_yes' : 'gs_no') }, x.done ? [svg('check')] : []),
        h('span', { class: 'gs-t', text: txt })];
      if (!x.done && act[x.k]) kids.push(h('button', { type: 'button', class: 'btn', 'aria-label': t('gs_do') + ': ' + txt, text: t('gs_do'), on: { click: act[x.k] } }));
      return h('li', { class: x.done ? 'ok' : '' }, kids);
    });
    var bar = h('i'); bar.style.transform = 'translateX(' + (Math.round(100 * g.done / g.steps.length) - 100) + '%)';   // CSSOM, not a style attribute (CSP)
    return h('section', { class: 'card stack gs', 'aria-labelledby': 'gs-h' }, [h('div', { class: 'gs-head' }, [h('h2', { id: 'gs-h', text: t('gs_title') }),
      h('button', { type: 'button', class: 'icon-btn', 'aria-label': t('gs_hide'), on: { click: function () { S.gsOff = true; save(); render(); } } }, [svg('close')])]),
      h('div', { class: 'gs-bar', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': String(g.steps.length), 'aria-valuenow': String(g.done), 'aria-label': t('gs_count', { a: g.done, b: g.steps.length }) },
        [bar]),
      h('p', { class: 'muted small num', text: t('gs_count', { a: g.done, b: g.steps.length }) }), h('ol', {}, rows)]);
  }

  // ---------- Mistake notebook: a wrong answer comes back after 1, 3 and 7 days; you answer from memory, then check ----------
  function retryCard(m) {
    var tp = m.tid ? topicById(m.tid) : null, ans = h('div', { class: 'ans', hidden: true });
    function done(ok) {
      KT.retryMistake(S, m.id, ok, day()); save();
      toast(t(ok ? (m.step >= KT.MISTAKE_GAPS.length ? 'mis_mastered' : 'mis_right') : 'mis_wrong')); render();
    }
    var show = h('button', { type: 'button', class: 'btn wide', text: t('mis_show'), on: { click: function () { ans.hidden = false; show.hidden = true; } } });
    ans.appendChild(h('p', { class: 'a' }, [h('b', { text: t('mis_a') + ' ' }), h('span', { text: m.a })]));
    ans.appendChild(h('div', { class: 'row2' }, [
      h('button', { type: 'button', class: 'btn', text: t('mis_no'), on: { click: function () { done(false); } } }),
      h('button', { type: 'button', class: 'btn primary', text: t('mis_yes'), on: { click: function () { done(true); } } })]));
    return h('section', { class: 'card stack mis' }, [tp ? h('span', { class: 'muted small', text: name(tp) }) : null,
      h('b', { class: 'q', text: m.q }), h('span', { class: 'muted small num', text: t('mis_try', { a: m.step + 1, b: KT.MISTAKE_GAPS.length }) }), show, ans]);
  }
  function mistakeForm(tid) {
    var f = { q: field('q', t('mis_q'), 'text', { maxlength: 300, autocomplete: 'off', enterkeyhint: 'next', placeholder: t('mis_q_ph') }),
      a: field('a', t('mis_a_label'), 'text', { maxlength: 300, autocomplete: 'off', enterkeyhint: 'done', placeholder: t('mis_a_ph') }) };
    var tp = tid ? topicById(tid) : null;
    var csel = h('select', { id: 'f-cause', name: 'cause' }, [0, 1, 2, 3, 4].map(function (n) { return h('option', { value: String(n), text: t(CAUSE[n]) }); }));
    openDialog(t('mis_add'), [tp ? h('p', { class: 'muted small', text: name(tp) }) : null, f.q.el, f.a.el, h('div', { class: 'field' }, [h('label', { for: 'f-cause', text: t('mis_why') }), csel]), h('p', { class: 'muted small', text: t('mis_how') })].filter(Boolean), t('save'), 'primary', function () {
      var c = KT.checkMistake({ q: f.q.inp.value, a: f.a.inp.value, tid: tid, c: csel.value }, kit);
      ['q', 'a'].forEach(function (k) { var e = !c.ok && c.errors[k] ? t(c.errors[k]) : ''; f[k].inp.setAttribute('aria-invalid', e ? 'true' : 'false'); document.getElementById('f-' + k + '-e').textContent = e; });
      if (!c.ok) { f[c.errors.q ? 'q' : 'a'].inp.focus(); return false; }
      KT.addMistake(S, c.mistake, day()); save(); render(); toast(t('mis_saved')); return true;
    }, f.q.inp);
  }
  function delMistake(m) {
    var i = S.mistakes.indexOf(m); if (i < 0) return;
    S.mistakes.splice(i, 1); save(); render();
    toast(t('deleted'), function () { S.mistakes.splice(i, 0, m); save(); render(); });
  }
  function notebook() {
    var c = KT.mistakeCount(S), out = h('section', { class: 'stack' });
    out.appendChild(h('div', { class: 'h' }, [h('h2', { text: t('mis_title') }), h('span', { class: 'num muted small', text: t('mis_count', { a: c.open, b: c.mastered }) })]));
    out.appendChild(h('p', { class: 'muted small', text: t('mis_how') }));
    out.appendChild(h('button', { type: 'button', class: 'btn wide', on: { click: function () { mistakeForm(''); } } }, [svg('plus'), t('mis_add')]));
    var cs = KT.mistakeCauses(S);
    if (cs.top) out.appendChild(h('section', { class: 'mem cause' }, [h('b', { text: t('mis_top', { c: t(CAUSE[cs.top]), n: cs.n[cs.top], t: cs.tagged }) }), h('p', { text: t(HINT[cs.top]) })]));
    S.mistakes.slice().reverse().slice(0, 100).forEach(function (m) {
      var st = m.step >= KT.MISTAKE_GAPS.length ? t('mis_done') : t('mis_next', { date: fmtDate(m.due) });
      out.appendChild(h('div', { class: 'mock mis-row' }, [h('span', { class: 'tb' }, [h('b', { text: m.q }), h('span', { class: 'small', text: t('mis_a') + ' ' + m.a }), h('span', { class: 'muted small num', text: (m.c ? t(CAUSE[m.c]) + ' · ' : '') + st })]),
        h('button', { type: 'button', class: 'icon-btn', 'aria-label': t('delete') + ': ' + m.q, on: { click: function () { delMistake(m); } } }, [svg('trash')])]));
    });
    return out;
  }

  // ---------- Topic guide: what to do with one topic, where it counts, and free places to learn it ----------
  function paperOf(sub) { return sub && sub.p >= 0 && kit.papers[sub.p] ? kit.papers[sub.p] : null; }
  function lt(r) { return S.lang === 'te' && r.te ? r.te : r.t; }
  function ext(label, url) { return h('a', { class: 'btn wide ext', href: url, target: '_blank', rel: 'noopener noreferrer' }, [h('span', { text: label }), svg('chev', 'go')]); }
  function readLinks(sub) {
    var p = paperOf(sub), pn = p ? p.en : '';
    return kit.res.read.filter(function (r) { return !r.p || (pn && (pn === r.p || pn.indexOf(r.p + ':') === 0)); });
  }
  // What each day with a topic is for: the kit's study methods, worded for this exam (paper mode and negative marking come from the kit).
  // Akhil, 5 Dec 2026: use the techniques, show no foreign words or method names to the student.
  function roleName(r) { return r === 'fix' ? t('m2_n') : t('r_' + r + '_n'); }
  function roleText(r) {
    var x = kit.x || {};
    return t('r_' + r + '_d', { exam: kit.short.replace(/\s*\b20\d\d\b/, ''), start: t('timer_start'), neg: x.neg === 0 || x.neg === 1 ? t('m10_neg' + x.neg) : '',
      mark: x.omr !== x.cbt ? t(x.omr ? 'm10_d_omr' : 'm10_d_cbt') : '' }).replace(/\s{2,}/g, ' ').trim();
  }
  function topicGuide(tp, task) {
    var sub = kit.subjects[tp.sub], p = paperOf(sub), n = kit.topics.filter(function (x) { return x.sub === tp.sub; }).length;
    var where = [p ? name(p) : '', name(sub)].filter(Boolean).join(' · ');
    var marks = sub.m ? t('g_marks', { m: sub.m, n: n }) : p && p.m ? t('g_marks_paper', { m: p.m }) : '';
    var yt = 'https://www.youtube.com/results?search_query=' + encodeURIComponent(name(tp) + ' ' + kit.short);
    var st = KT.topicState(S, tp.id), studied = st.s > 0 && !!st.d && !(task && task.kind === 'learn');
    var q = studied ? 0 : task && task.of ? task.of : KT.isOpen(st) ? Math.max(st.q || 0, (st.k || 0) + 1) : KT.plan(K(), S, day()).depth;
    var now = studied ? 0 : task && task.sit ? task.sit : (st.k || 0) + 1, roles = studied ? ['rev'] : KT.dayRoles(q);
    var days = h('ol', { class: 'steps days' }, roles.map(function (r, i) {
      var li = [h('b', {}, [roles.length > 1 ? t('r_day', { a: i + 1 }) + ' · ' : '', roleName(r), roles.length > 1 && i + 1 === now ? h('span', { class: 'now-tag', text: t('r_now') }) : null]),
        h('p', { text: roleText(r) })];
      if (r === 'try' || r === 'one') { li.push(ext(t('g_yt'), yt)); readLinks(sub).forEach(function (x) { li.push(ext(lt(x), x.u)); }); }
      if (r === 'solve' || r === 'one' || r === 'timed' || r === 'rev') kit.res.papers.slice(0, 2).forEach(function (x) { li.push(ext(lt(x), x.u)); });
      return h('li', { class: roles.length > 1 && i + 1 === now ? 'now' : '' }, li);
    }));
    var mem = tp.mem ? h('section', { class: 'mem' }, [h('b', { text: t('mem_title') }), h('p', { text: name(tp.mem) })]) : null;
    var early = q > 1 ? h('section', { class: 'stack early' }, [h('p', { class: 'muted small', text: t('g_done_early_sub', { q: q }) }),
      h('button', { type: 'button', class: 'btn wide', text: t('g_done_early'), on: { click: function () { KT.learn(S, tp.id, day()); save(); dlg.close(); render(); toast(t('marked')); } } })]) : null;
    if (tp.part) where = partLabel(tp) + ' · ' + where;
    openDialog(name(tp), [h('p', { class: 'muted small', text: where }), marks ? h('p', { class: 'marks num', text: marks }) : null, mem,
      h('h3', { class: 'days-h', text: q > 1 ? t('r_title', { q: q }) : studied ? roleName('rev') : t('r_title_1') }), days, early,
      h('p', { class: 'muted small', text: t('g_wrong') }), studied ? null : h('p', { class: 'muted small', text: t('r_note') })].filter(Boolean),
      t('mis_add'), 'primary', function () { setTimeout(function () { mistakeForm(tp.id); }, 0); return true; }, null, t('close'));
    dlg.scrollTop = 0; if (dlg.firstChild) dlg.firstChild.scrollTop = 0;   // focus lands on Close at the bottom; show the topic and step 1 first
  }

  // ---------- Know your exam: checked facts, target and free material, in the student's language ----------
  // 10 study methods, each worded for this exam (paper mode and negative marking come from the kit).
  var METHODS = 10, CAUSE = ['mis_c0', 'mis_c1', 'mis_c2', 'mis_c3', 'mis_c4'], HINT = ['', 'mis_h1', 'mis_h2', 'mis_h3', 'mis_h4'];
  function mt(i, part, vars) { var key = 'm' + i + '_' + part; return t(key, vars); }
  function methodDo(i) {
    var x = kit.x || {}, part = 'd';
    if (i === 10 && x.omr !== x.cbt) part = x.omr ? 'd_omr' : 'd_cbt';
    var s = mt(i, part, { exam: kit.short, days: (kit.plan.revision || []).join(', '), start: t('timer_start') });
    if (i === 10 && (x.neg === 1 || x.neg === 0)) s += ' ' + mt(10, 'neg' + x.neg);
    return s;
  }
  function methodCard(i, brief) {
    var kids = [brief ? h('span', { class: 'muted small', text: t('meth_today') }) : null, h('b', { text: i + '. ' + mt(i, 'n') }), h('p', { text: methodDo(i) })];
    if (brief) kids.push(h('button', { type: 'button', class: 'btn wide', text: t('meth_all'), on: { click: function () { go('methods'); } } }));
    else kids.push(h('p', { class: 'muted small' }, [h('b', { text: t('meth_why') + ' ' }), h('span', { text: mt(i, 'w') })]));
    return h('section', { class: 'card stack tip' }, kids.filter(Boolean));
  }
  function methods() {
    var out = h('div', { class: 'man' });
    out.appendChild(h('button', { type: 'button', class: 'btn back', on: { click: function () { go('today'); } } }, [svg('back'), t('nav_today')]));
    out.appendChild(h('h2', { text: t('meth_title') }));
    out.appendChild(h('p', { class: 'muted small', text: t('meth_sub', { exam: kit.short }) }));
    for (var i = 1; i <= METHODS; i++) out.appendChild(methodCard(i, false));
    out.appendChild(h('p', { class: 'foot', text: t('meth_note') }));
    return out;
  }
  function guide() {
    var out = h('div', { class: 'man' });
    out.appendChild(h('button', { type: 'button', class: 'btn back', on: { click: function () { go('today'); } } }, [svg('back'), t('nav_today')]));
    out.appendChild(h('h2', { text: t('guide_title') }));
    if (kit.guide.length) {
      kit.guide.forEach(function (sec) {
        var ul = h('ul', { class: 'facts' }); sec.items.forEach(function (it) { ul.appendChild(h('li', { text: name(it) })); });
        out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: name(sec) }), ul]));
      });
      if (kit.guide_checked) out.appendChild(h('p', { class: 'muted small', text: t('guide_checked', { date: fmtDate(kit.guide_checked) }) }));
    } else if (kit.pattern) out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('guide_pattern') }), h('p', { lang: 'en', text: kit.pattern })]));
    var links = [];
    kit.res.read.forEach(function (r) { links.push(ext(lt(r), r.u)); });
    kit.res.papers.forEach(function (r) { links.push(ext(lt(r), r.u)); });
    kit.res.channels.forEach(function (r) { var sj = S.lang === 'te' && r.s_te ? r.s_te : r.s; links.push(ext('YouTube: ' + r.t + (sj ? ' · ' + sj : ''), r.u)); });
    if (links.length) out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('guide_free') }), h('p', { class: 'muted small', text: t('guide_free_sub') })].concat(links)));
    out.appendChild(h('a', { class: 'btn wide', href: kit.official, target: '_blank', rel: 'noopener noreferrer', text: t('official') }));
    out.appendChild(h('p', { class: 'foot', text: t('not_official', { body: kit.body }) }));
    return out;
  }
  // Study timer: one tap, 25 minutes, minutes saved to the topic. The start time is saved, so closing the app is fine.
  var tick = 0;
  function mmss(ms) { var sec = Math.ceil(ms / 1000); return Math.floor(sec / 60) + ':' + ('0' + sec % 60).slice(-2); }
  function topicById(id) { for (var i = 0; i < kit.topics.length; i++) if (kit.topics[i].id === id) return kit.topics[i]; return null; }
  function finishTimer(auto) {
    var n = KT.stopTimer(S, Date.now()); save();
    if (auto && navigator.vibrate) try { navigator.vibrate([200, 100, 200]); } catch (e) {}
    render(); if (n) toast(t('timer_done', { n: n }));
  }
  function timerCard(plan) {
    clearInterval(tick);
    var next = plan.tasks.filter(function (x) { return !x.done; })[0], studied = S.mins[day()] || 0;
    if (S.timer) {
      var tp = topicById(S.timer.topic), left = KT.timerLeft(S, Date.now());
      if (left === 0) { setTimeout(function () { finishTimer(true); }, 0); }
      var clock = h('span', { class: 'clock num', role: 'timer', 'aria-label': t('timer_label'), text: mmss(left) });
      tick = setInterval(function () {
        var l = KT.timerLeft(S, Date.now());
        if (l === null) return clearInterval(tick);
        clock.textContent = mmss(l);
        if (l === 0) { clearInterval(tick); finishTimer(true); }
      }, 1000);
      return h('section', { class: 'card timer on' }, [clock, h('div', { class: 'tb' }, [h('b', { text: tp ? t('timer_run', { topic: name(tp) }) : t('timer_label') })]),
        h('button', { type: 'button', class: 'btn', text: t('timer_stop'), on: { click: function () { finishTimer(false); } } })]);
    }
    return h('section', { class: 'card timer' }, [
      h('button', { type: 'button', class: 'btn wide', on: { click: function () {
        S.timer = { start: Date.now(), topic: next ? next.topic.id : '' }; save(); render(); } } }, [svg('clock'), t('timer_start')]),
      h('p', { class: 'muted small' }, [next ? t('timer_for', { topic: name(next.topic) }) : '', studied ? (next ? ' · ' : '') + t('timer_today', { n: studied }) : ''])]);
  }
  function tap(x, btn) {
    if (btn.dataset.busy) return;                               // a quick second tap before the redraw counts once (the redraw makes a new button)
    btn.dataset.busy = 1;
    var d = day(), id = x.topic.id;
    btn.classList.toggle('done', !x.done); btn.setAttribute('aria-pressed', String(!x.done));   // optimistic: show it at once
    if (x.done) { KT.undo(S, id, x.kind, d); save(); toast(t('unmarked')); }
    else {
      var before = JSON.stringify(S.topics[id] || null), hadDay = S.days.indexOf(d) >= 0;
      if (x.kind === 'learn') KT.study(K(), S, id, d); else KT.revise(kit, S, id, d);
      save();
      toast(t('marked'), function () {
        var b = JSON.parse(before); if (b) S.topics[id] = b; else delete S.topics[id];
        if (!hadDay) S.days = S.days.filter(function (z) { return z !== d; });
        save(); render();
      });
    }
    var kept = document.activeElement === btn ? btn.getAttribute('data-fk') : '';   // keyboard users: the list is redrawn, keep their place
    setTimeout(function () {
      render();
      var again = kept && [].filter.call(app.querySelectorAll('.task'), function (e) { return e.getAttribute('data-fk') === kept; })[0];
      if (again) again.focus({ preventScroll: true });
    }, 260);
  }

  // ---------- Progress: rings per subject, open one to change a topic ----------
  function ring(pct, size, label) {
    var r = size / 2 - 6, s = sv('svg', { width: size, height: size, viewBox: '0 0 ' + size + ' ' + size, class: 'ring', role: 'img', 'aria-label': label });
    s.appendChild(sv('circle', { cx: size / 2, cy: size / 2, r: r, fill: 'none', 'stroke-width': 8, class: 'bg' }));
    s.appendChild(sv('circle', { cx: size / 2, cy: size / 2, r: r, fill: 'none', 'stroke-width': 8, class: 'fg', pathLength: 100, 'stroke-linecap': 'round',
      'stroke-dasharray': (pct ? Math.max(pct, 2) : 0) + ' 100', transform: 'rotate(-90 ' + size / 2 + ' ' + size / 2 + ')' }));
    var tx = sv('text', { x: '50%', y: '50%', 'text-anchor': 'middle', 'dominant-baseline': 'central' }); tx.textContent = pct + '%'; s.appendChild(tx);
    return s;
  }
  function progress() {
    var subs = KT.subjects(K(), S), all = K().topics.length, sum = function (k) { return subs.reduce(function (a, s) { return a + s[k]; }, 0); };
    var started = sum('started'), done = sum('done'), pct = all ? Math.round(100 * done / all) : 0, out = h('div', {});
    out.appendChild(h('h2', { text: t('prog_title') }));
    out.appendChild(h('div', { class: 'card overall' }, [ring(pct, 96, pct + '% ' + t('prog_overall')),
      h('div', { class: 'tb' }, [h('b', { text: pct + '% ' + t('prog_overall') }),
        h('span', { class: 'muted num', text: t('prog_started', { p: all ? Math.round(100 * started / all) : 0, a: started, b: all }) })])]));
    out.appendChild(h('p', { class: 'muted small', text: t('prog_hint') }));
    if (kit.papers.length > 1 && (kit.pick || (S.skip || []).length)) out.appendChild(papersBtn());
    var lines = planLines();
    if (lines.length) out.appendChild(h('section', { class: 'card stack plan' }, [h('h3', { text: t('plan_title') })].concat(lines)));
    var lastP = -2;
    subs.forEach(function (s) {
      var sj = kit.subjects[s.i], pp = paperOf(sj);
      var off = (S.skip || []).indexOf(sj.p) >= 0;                    // a paper this student does not take: named, not listed
      if (pp && sj.p !== lastP) { lastP = sj.p; out.appendChild(h('h3', { class: 'paper' + (off ? ' off' : '') }, [h('span', { text: name(pp) }), off ? h('span', { class: 'muted small', text: t('pick_off') }) : pp.m ? h('span', { class: 'num muted', text: t('marks_n', { m: pp.m }) }) : null])); }
      if (off) return;
      if ((S.skipSub || []).indexOf(s.i) >= 0) { out.appendChild(h('p', { class: 'muted small subj-off', text: name(sj) + ' · ' + t('pick_off') })); return; }
      var det = h('details', { class: 'subj' });
      det.appendChild(h('summary', {}, [ring(s.pctDone, 56, s.pctDone + '%'), h('span', { class: 'tb' }, [h('b', { text: name(kit.subjects[s.i]) }),
        h('span', { class: 'muted small num', text: (sj.m ? t('marks_n', { m: sj.m }) + ' · ' : '') + t('prog_sub', { d: s.done, a: s.started, b: s.total }) }), badge(s)]), svg('chev', 'chev')]));
      det.addEventListener('toggle', function () { if (det.open && det.children.length === 1) topicsInto(det, s.i); }, { once: false });
      out.appendChild(det);
    });
    return out;
  }
  function topicsInto(det, sub) {
    kit.topics.filter(function (x) { return x.sub === sub; }).forEach(function (x) {
      var id = 'st-' + x.id, cur = KT.topicState(S, x.id), sel = h('select', { id: id, class: 's' + cur.s });
      [0, 1, 2, 3].forEach(function (n) { sel.appendChild(h('option', { value: n, selected: cur.s === n, text: t('st' + n) })); });
      var dots = h('span', { class: 'dots', 'aria-hidden': 'true' }, [0, 1, 2, 3].map(function (n) { return h('i', { class: n < cur.r ? 'on' : '' }); }));
      sel.addEventListener('change', function () {
        KT.setStatus(S, x.id, +sel.value, day()); save(); sel.className = 's' + sel.value;
        var r = KT.topicState(S, x.id).r; Array.prototype.forEach.call(dots.children, function (d, n) { d.className = n < r ? 'on' : ''; });
        streakChip(); refreshSummary(det, sub);
      });
      det.appendChild(h('div', { class: 'topic' }, [h('label', { for: id }, [x.part ? h('span', { class: 'muted small pt', text: partLabel(x) }) : null, h('span', { text: name(x) })]), dots, sel]));
    });
  }
  function refreshSummary(det, sub) {
    var s = KT.subjects(K(), S)[sub], old = det.querySelector('summary .ring'), sj = kit.subjects[sub];
    old.parentNode.replaceChild(ring(s.pctDone, 56, s.pctDone + '%'), old);
    det.querySelector('summary .small').textContent = (sj.m ? t('marks_n', { m: sj.m }) + ' · ' : '') + t('prog_sub', { d: s.done, a: s.started, b: s.total });
    var b = det.querySelector('summary .badge'), nb = badge(s);
    if (b) b.remove(); if (nb) det.querySelector('summary .tb').appendChild(nb);
  }
  // Earned badge: shown only while every topic of the subject is done (revised or confident); unticking one takes it away.
  function badge(s) {
    if (!s.complete) return null;
    return h('span', { class: 'badge', role: 'img', 'aria-label': t('badge_aria', { name: name(kit.subjects[s.i]), n: s.total }) }, [svg('check'), h('span', { text: t('badge') })]);
  }

  // ---------- Mock tests: one button to add, a trend chart, a plain list ----------
  function chart(rows) {
    var W = 320, H = 170, P = { l: 34, r: 12, t: 12, b: 26 }, iw = W - P.l - P.r, ih = H - P.t - P.b, n = rows.length;
    var x = function (i) { return P.l + (n === 1 ? iw / 2 : i * iw / (n - 1)); }, y = function (v) { return P.t + ih - Math.max(0, Math.min(100, v)) * ih / 100; };
    var last = rows[n - 1], label = t('chart_label', { s: last.score }) + (last.acc != null ? t('chart_acc', { a: last.acc }) : '');
    var s = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': label });
    [0, 50, 100].forEach(function (v) {
      s.appendChild(sv('line', { x1: P.l, x2: W - P.r, y1: y(v), y2: y(v), class: 'grid' }));
      var tx = sv('text', { x: P.l - 6, y: y(v) + 4, 'text-anchor': 'end', class: 'ax' }); tx.textContent = v; s.appendChild(tx);
    });
    function line(key, cls, dot) {
      var pts = rows.map(function (r, i) { return r[key] == null ? null : [x(i), y(r[key])]; }).filter(Boolean);
      if (pts.length > 1) s.appendChild(sv('polyline', { points: pts.map(function (p) { return p.join(','); }).join(' '), class: cls }));
      pts.forEach(function (p) { s.appendChild(sv('circle', { cx: p[0], cy: p[1], r: 4.5, class: dot })); });
    }
    if (kit.target) {   // the score to aim for, as a dashed line (named in the key below the chart)
      s.appendChild(sv('line', { x1: P.l, x2: W - P.r, y1: y(kit.target), y2: y(kit.target), class: 'tgt' }));
    }
    line('acc', 'l2', 'd2'); line('score', 'l1', 'd1');
    var one = rows[0].m.date === last.m.date;   // all on one day: one label in the middle, not the same date twice
    (one ? [0] : [0, n - 1]).forEach(function (i) {
      var tx = sv('text', { x: one ? P.l + iw / 2 : x(i), y: H - 6, 'text-anchor': one ? 'middle' : i ? 'end' : 'start', class: 'ax' }); tx.textContent = fmtDate(rows[i].m.date); s.appendChild(tx);
    });
    var hasAcc = rows.some(function (r) { return r.acc != null; });
    return h('section', { class: 'card chart' }, [h('div', { class: 'h' }, [h('h3', { text: t('chart_title') })]), s,
      h('div', { class: 'key' }, [h('span', {}, [h('i'), t('k_score')]), hasAcc ? h('span', {}, [h('i', { class: 'k2' }), t('k_acc')]) : null, kit.target ? h('span', {}, [h('i', { class: 'k3' }), t('k_target', { p: kit.target })]) : null]),
      n === 1 ? h('p', { class: 'muted small', text: t('chart_one') }) : null]);
  }
  function mocks() {
    var rows = KT.mockRows(S.mocks), out = h('div', {});
    out.appendChild(h('h2', { text: t('mock_title') }));
    if (kit.target) out.appendChild(h('p', { class: 'target', role: 'note' }, [svg('alert'), h('span', { text: t('mock_target', { p: kit.target }) })]));
    (kit.tests || []).forEach(function (x) { out.appendChild(testCard(x)); });
    out.appendChild(h('button', { type: 'button', class: 'btn' + ((kit.tests || []).length ? '' : ' primary') + ' wide', on: { click: mockForm } }, [svg('plus'), t('add_mock')]));
    if (!rows.length) {
      out.appendChild(h('div', { class: 'card empty' }, [svg('mocks'), h('b', { text: t('mock_empty') }), h('p', { class: 'muted', text: t('mock_empty_sub') })]));
      out.appendChild(notebook());
      return out;
    }
    out.appendChild(chart(rows));
    var weak = KT.weakestPaper(kit, S.mocks);
    if (weak) out.appendChild(h('p', { class: 'target', role: 'note' }, [svg('alert'), h('span', { text: t('mock_weak', { paper: name(kit.papers[weak.p]), a: weak.avg }) })]));
    var list = h('div', { class: 'stack' });
    rows.slice().reverse().forEach(function (r) {
      var nm = r.m.name || t('unnamed');
      var hit = kit.target ? r.score >= kit.target : null, pn = r.m.p >= 0 && kit.papers[r.m.p] ? name(kit.papers[r.m.p]) : '';
      list.appendChild(h('div', { class: 'mock' }, [h('span', { class: 'pc' + (hit === null ? '' : hit ? ' hit' : ' miss'), text: Math.round(r.score) + '%' }),
        h('span', { class: 'tb' }, [h('b', { text: nm }), pn ? h('span', { class: 'small', text: pn }) : null, h('span', { class: 'muted small num', text: (hit === null ? '' : t(hit ? 'on_target' : 'below_target') + ' · ') + fmtDate(r.m.date) + ' · ' + t('mock_row', { got: r.m.got, total: r.m.total }) +
          (r.acc != null ? ' · ' + t('mock_acc', { a: Math.round(r.acc) }) : '') })]),
        h('button', { type: 'button', class: 'icon-btn', 'aria-label': t('delete') + ': ' + nm, on: { click: function () { delMock(r.m); } } }, [svg('trash')])]));
    });
    out.appendChild(list);
    out.appendChild(notebook());
    return out;
  }
  // ---------- Practice paper: a timed test inside the app (the paper file is fetched once, then works offline) ----------
  var PAPER = {}, tTimer = null, tCur = null;
  function tKey(id) { return KEY + ':test:' + id; }
  function tGet(id) {
    try { var x = JSON.parse(localStorage.getItem(tKey(id)) || 'null'); if (x && typeof x === 'object' && x.ans && typeof x.ans === 'object') return x; } catch (e) { /* storage off */ }
    return { used: 0, ans: {}, cur: 0, done: false, mock: '' };
  }
  function tSet(id, x) { try { localStorage.setItem(tKey(id), JSON.stringify(x)); } catch (e) { warn(t('nosave')); } }
  function nAns(x) { return Object.keys(x.ans).length; }
  function testCard(x) {
    var st = tGet(x.id), n = nAns(st);
    var btn = st.done ? t('test_result_btn') : n || st.used ? t('test_continue', { n: n }) : t('test_start');
    return h('section', { class: 'card stack tcard' }, [h('div', { class: 'h' }, [svg('book'), h('h3', { text: name(x.title) })]),
      h('p', { class: 'muted small num', text: t('test_meta', { n: x.n, m: x.minutes }) }),
      h('button', { type: 'button', class: 'btn primary wide', on: { click: function () { tCur = x.id; go('test'); } } }, [btn])]);
  }
  function loadPaper(x, cb) {
    if (PAPER[x.id]) return cb(PAPER[x.id]);
    fetch(x.file, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (raw) {
      var p = raw && KT.checkPaper(raw, kit); if (p) PAPER[x.id] = p; cb(p);
    }).catch(function () { cb(null); });
  }
  function tClock(sec) { sec = Math.max(0, Math.round(sec)); var m = Math.floor(sec / 60), s2 = sec % 60; return m + ':' + (s2 < 10 ? '0' : '') + s2; }
  function bt(x) { return S.lang === 'te' && x.te ? x.te : x.en; }   // the paper is written in English and Telugu
  function testView() {
    var x = (kit.tests || []).filter(function (y) { return y.id === tCur; })[0] || (kit.tests || [])[0], out = h('div', { class: 'test' });
    if (!x) { setTimeout(function () { go('mocks'); }); return out; }
    tCur = x.id;
    out.appendChild(h('p', { class: 'muted', role: 'status', text: t('test_loading') }));
    loadPaper(x, function (p) {
      if (view !== 'test' || tCur !== x.id) return;
      out.textContent = '';
      if (!p) {
        out.appendChild(h('div', { class: 'card stack' }, [h('p', { role: 'alert', text: t('test_fail') }),
          h('button', { type: 'button', class: 'btn primary wide', text: t('retry'), on: { click: function () { render(); } } }),
          h('button', { type: 'button', class: 'btn wide', text: t('test_back'), on: { click: function () { go('mocks'); } } })]));
        return;
      }
      var st = tGet(x.id);
      out.appendChild(st.done ? testResult(p, st) : testScreen(p, st));
    });
    return out;
  }
  function testSubmit(p, st, timeUp) {
    st.done = true; st.at = Date.now();
    var sc = KT.scoreTest(p, st.ans);
    if (!st.mock) {
      var c = KT.checkMock({ name: bt(p.title).slice(0, 60), date: day(), got: sc.right, total: sc.n, tried: sc.right + sc.wrong, right: sc.right, paper: p.paper >= 0 ? String(p.paper) : '' }, day(), kit);
      if (c.ok) { S.mocks.push(c.mock); if (S.mocks.length > 500) S.mocks.shift(); st.mock = c.mock.id; if (S.days.indexOf(day()) < 0) S.days.push(day()); save(); }
    }
    tSet(p.id, st); render(); window.scrollTo(0, 0);
    toast(timeUp ? t('test_timeup') : t('test_saved_mock'));
  }
  function testScreen(p, st) {
    var total = p.minutes * 60, N = p.questions.length, wrap = h('div', { class: 'stack' });
    if (st.cur < 0 || st.cur >= N) st.cur = 0;
    var clock = h('span', { class: 'tclock num', role: 'timer', 'aria-label': t('test_left') }, [tClock(total - st.used)]);
    function store() { tSet(p.id, st); }
    tTimer = setInterval(function () {
      if (document.hidden || view !== 'test') return;
      st.used++; clock.textContent = tClock(total - st.used);
      if (total - st.used === 300) clock.classList.add('low');
      if (st.used % 10 === 0) store();
      if (st.used >= total) { clearInterval(tTimer); testSubmit(p, st, true); }
    }, 1000);
    function draw(focus) {
      wrap.textContent = '';
      var q = p.questions[st.cur], pick = Object.prototype.hasOwnProperty.call(st.ans, st.cur) ? st.ans[st.cur] : null;
      wrap.appendChild(h('div', { class: 'tbar' }, [
        h('button', { type: 'button', class: 'btn tleave', on: { click: function () { store(); go('mocks'); } } }, [svg('back'), t('test_leave')]),
        h('span', { class: 'tb' }, [h('span', { class: 'muted small', text: t('test_left') }), clock])]));
      wrap.appendChild(h('p', { class: 'muted small num', text: t('test_q', { a: st.cur + 1, b: N }) + ' · ' + bt(p.sections[q.s]) }));
      if (q.p != null) wrap.appendChild(h('details', { class: 'card tpass', open: true }, [h('summary', { text: t('test_passage') }), h('p', { text: bt(p.passages[q.p]) })]));
      var qh = h('h2', { class: 'tq', tabindex: '-1', text: bt(q.q) });
      wrap.appendChild(qh);
      if (q.l) wrap.appendChild(h('ul', { class: 'card tlines' }, (S.lang === 'te' && q.l.te.length ? q.l.te : q.l.en).map(function (line) { return h('li', { text: line }); })));
      var grp = h('div', { class: 'topts', role: 'radiogroup', 'aria-label': bt(q.q).slice(0, 120) });
      q.o.forEach(function (o, i) {
        grp.appendChild(h('button', { type: 'button', role: 'radio', class: 'topt', 'aria-checked': String(pick === i), 'data-i': String(i),
          on: { click: function () { st.ans[st.cur] = i; store(); draw(i); } } }, [h('b', { text: 'ABCD'[i] }), h('span', { text: bt(o) })]));
      });
      wrap.appendChild(grp);
      wrap.appendChild(h('div', { class: 'tnav' }, [
        h('button', { type: 'button', class: 'btn', disabled: st.cur === 0, text: t('test_prev'), on: { click: function () { st.cur--; store(); draw(); } } }),
        pick !== null ? h('button', { type: 'button', class: 'btn', text: t('test_clear'), on: { click: function () { delete st.ans[st.cur]; store(); draw(); } } }) : h('span'),
        h('button', { type: 'button', class: 'btn primary', disabled: st.cur === N - 1, text: t('test_next'), on: { click: function () { st.cur++; store(); draw(); window.scrollTo(0, 0); } } })]));
      wrap.appendChild(h('div', { class: 'tnav two' }, [
        h('button', { type: 'button', class: 'btn', text: t('test_list'), on: { click: grid } }),
        h('button', { type: 'button', class: 'btn danger', text: t('test_submit'), on: { click: ask } })]));
      if (focus != null) { var b = grp.querySelector('[data-i="' + focus + '"]'); if (b) b.focus(); } else qh.focus({ preventScroll: true });
    }
    function grid() {
      var cells = p.questions.map(function (q, i) {
        var done = Object.prototype.hasOwnProperty.call(st.ans, i);
        return h('button', { type: 'button', class: 'tcell num' + (done ? ' on' : '') + (i === st.cur ? ' cur' : ''), 'aria-label': t('test_q', { a: i + 1, b: N }) + ', ' + (done ? t('test_done') : t('test_none')),
          text: String(i + 1), on: { click: function () { st.cur = i; store(); dlg.close(); draw(); window.scrollTo(0, 0); } } });
      });
      openDialog(t('test_list'), [h('p', { class: 'muted small num', text: t('test_count', { a: nAns(st), b: N }) }), h('div', { class: 'tgrid' }, cells)], t('test_close'), 'primary', function () { return true; });
    }
    function ask() {
      openDialog(t('test_submit_q', { a: nAns(st), b: N }), [h('p', { class: 'muted', text: t('test_submit_sub') })], t('test_submit'), 'primary', function () { clearInterval(tTimer); testSubmit(p, st, false); return true; });
    }
    draw();
    return wrap;
  }
  function testResult(p, st) {
    var sc = KT.scoreTest(p, st.ans), out = h('div', { class: 'stack' }), filt = 'wrong', list = h('div', { class: 'stack' });
    out.appendChild(h('h2', { text: bt(p.title) }));
    out.appendChild(h('section', { class: 'card stack tres' }, [h('b', { class: 'big num', text: sc.right + ' / ' + sc.n }), h('p', { text: t('test_score', { r: sc.right, n: sc.n }) }),
      h('p', { class: 'muted small num', text: t('test_stats', { a: sc.right + sc.wrong, w: sc.wrong, s: sc.left, m: Math.round(st.used / 60) }) })]));
    out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('test_by_sec') })].concat(p.sections.map(function (x, i) {
      var b = sc.bySec[i]; return h('p', { class: 'trow' }, [h('span', { text: bt(x) }), h('b', { class: 'num', text: b.right + ' / ' + b.n })]);
    }))));
    if (p.note) out.appendChild(h('p', { class: 'muted small', text: bt(p.note) }));
    out.appendChild(h('h3', { text: t('test_review') }));
    var FL = [['wrong', t('test_f_wrong')], ['left', t('test_f_left')], ['all', t('test_f_all')]], bar = h('div');
    function pickF(v) { filt = v; bar.textContent = ''; bar.appendChild(seg(FL, filt, pickF, t('test_review'))); fill(); var b = bar.querySelector('[aria-pressed=true]'); if (b) b.focus(); }
    bar.appendChild(seg(FL, filt, pickF, t('test_review'))); out.appendChild(bar);
    function fill() {
      list.textContent = ''; var shown = 0;
      p.questions.forEach(function (q, i) {
        var a = Object.prototype.hasOwnProperty.call(st.ans, i) ? st.ans[i] : null, ok = a === q.a;
        if ((filt === 'wrong' && (a === null || ok)) || (filt === 'left' && a !== null)) return;
        shown++;
        list.appendChild(h('article', { class: 'card stack trev' + (ok ? ' ok' : '') }, [
          h('p', { class: 'muted small num', text: t('test_q', { a: i + 1, b: sc.n }) + ' · ' + bt(p.sections[q.s]) }),
          q.p != null ? h('details', { class: 'tpass' }, [h('summary', { text: t('test_passage') }), h('p', { text: bt(p.passages[q.p]) })]) : null,
          h('b', { text: bt(q.q) }),
          q.l ? h('ul', { class: 'tlines' }, (S.lang === 'te' && q.l.te.length ? q.l.te : q.l.en).map(function (line) { return h('li', { text: line }); })) : null,
          h('p', { class: a === null ? 'muted' : ok ? 'tok' : 'tbad' }, [h('span', { class: 'small', text: t('test_yours') + ': ' }), a === null ? t('test_none') : 'ABCD'[a] + '. ' + bt(q.o[a])]),
          ok ? null : h('p', { class: 'tok' }, [h('span', { class: 'small', text: t('test_right') + ': ' }), 'ABCD'[q.a] + '. ' + bt(q.o[q.a])]),
          h('p', { class: 'small' }, [h('b', { text: t('test_why') + ': ' }), bt(q.e)])]));
      });
      if (!shown) list.appendChild(h('p', { class: 'muted', text: t('test_none_review') }));
    }
    fill(); out.appendChild(list);
    out.appendChild(h('button', { type: 'button', class: 'btn wide', text: t('test_again'), on: { click: function () {
      openDialog(t('test_again_q'), [], t('test_again'), 'primary', function () { tSet(p.id, { used: 0, ans: {}, cur: 0, done: false, mock: '' }); render(); return true; });
    } } }));
    out.appendChild(h('button', { type: 'button', class: 'btn wide', text: t('test_back'), on: { click: function () { go('mocks'); } } }));
    return out;
  }
  function field(key, label, type, attrs) {
    var id = 'f-' + key, inp = h('input', Object.assign({ id: id, name: key, type: type, 'aria-describedby': id + '-e' }, attrs || {}));
    return { el: h('div', { class: 'field' }, [h('label', { for: id, text: label }), inp, h('span', { class: 'err', id: id + '-e', role: 'alert' })]), inp: inp };
  }
  function mockForm() {
    var d = day(), f = {
      name: field('name', t('f_name'), 'text', { maxlength: 60, placeholder: t('f_name_ph'), autocomplete: 'off', enterkeyhint: 'next' }),
      date: field('date', t('f_date'), 'date', { value: d, max: d }),
      got: field('got', t('f_got'), 'text', { inputmode: 'decimal', autocomplete: 'off', enterkeyhint: 'next' }),
      total: field('total', t('f_total'), 'text', { inputmode: 'decimal', autocomplete: 'off', enterkeyhint: 'next', value: (S.mocks.length ? S.mocks[S.mocks.length - 1].total : '') }),
      tried: field('tried', t('f_tried'), 'text', { inputmode: 'numeric', autocomplete: 'off' }),
      right: field('right', t('f_right'), 'text', { inputmode: 'numeric', autocomplete: 'off', enterkeyhint: 'done' })
    };
    var psel = null, pel = null;
    if (kit.papers.length > 1) {
      psel = h('select', { id: 'f-paper', name: 'paper' }, [h('option', { value: '', text: t('f_paper_any') })].concat(kit.papers.map(function (p, i) { return h('option', { value: String(i), text: name(p) }); })));
      pel = h('div', { class: 'field' }, [h('label', { for: 'f-paper', text: t('f_paper') }), psel]);
    }
    function vals() { var o = {}; for (var k in f) o[k] = f[k].inp.value.trim(); o.paper = psel ? psel.value : ''; return o; }
    function show(errs, only) {
      for (var k in f) {
        if (only && k !== only) continue;
        var e = errs[k] ? t(errs[k]) : ''; f[k].inp.setAttribute('aria-invalid', e ? 'true' : 'false');
        document.getElementById('f-' + k + '-e').textContent = e;
      }
    }
    for (var k in f) (function (k) { f[k].inp.addEventListener('blur', function () { if (f[k].inp.value) show(KT.checkMock(vals(), d, kit).errors || {}, k); }); })(k);
    var busy = false;
    openDialog(t('add_mock'), [pel, f.name.el, f.date.el, h('div', { class: 'row2' }, [f.got.el, f.total.el]), f.tried.el, f.right.el].filter(Boolean), t('save'), 'primary', function () {
      if (busy) return false;
      var c = KT.checkMock(vals(), d, kit);
      if (!c.ok) { show(c.errors); var first = Object.keys(c.errors)[0]; f[first].inp.focus(); return false; }
      busy = true; S.mocks.push(c.mock); if (S.mocks.length > 500) S.mocks.shift();
      if (S.days.indexOf(d) < 0 && c.mock.date === d) S.days.push(d);
      save(); render(); return true;
    }, f.got.inp);
  }
  function delMock(m) {
    openDialog(t('del_q', { name: m.name || t('unnamed'), date: fmtDate(m.date) }), [], t('del_yes'), 'danger-fill', function () {
      var i = S.mocks.indexOf(m); if (i < 0) return true;
      S.mocks.splice(i, 1); save(); render();
      toast(t('deleted'), function () { S.mocks.splice(i, 0, m); save(); render(); });
      return true;
    });
  }

  // ---------- More: language, colours, dates, backup, clear ----------
  function seg(opts, cur, pick, label) {
    return h('div', { class: 'seg', role: 'group', 'aria-label': label }, opts.map(function (o) {
      return h('button', { type: 'button', 'aria-pressed': String(o[0] === cur), lang: o[2] || null, text: o[1], on: { click: function () { pick(o[0]); } } });
    }));
  }
  function more() {
    var out = h('div', {});
    out.appendChild(h('h2', { text: t('more_title') }));
    out.appendChild(h('button', { type: 'button', class: 'btn wide help-btn', on: { click: function () { go('help'); } } }, [svg('book'), t('help_btn')]));
    out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('set_lang') }),
      seg([['en', L.en.lang_name, 'en'], ['te', L.te.lang_name, 'te'], ['hi', L.hi.lang_name, 'hi']], S.lang, function (v) { S.lang = v; save(); render(); }, t('set_lang')),
      h('h3', { text: t('set_theme') }),
      seg([['system', t('th_system')], ['light', t('th_light')], ['dark', t('th_dark')]], S.theme, function (v) { S.theme = v; save(); applyTheme(); render(); }, t('set_theme'))]));
    out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('date_title') }), dateNote(),
      h('button', { type: 'button', class: 'btn wide', text: S.target ? fmtDate(S.target) + ' · ' + t('date_title') : t('date_add'), on: { click: dateDialog } }),
      liveStatus(), kit.rev && location.protocol !== 'file:' ? h('button', { type: 'button', class: 'btn wide', text: t('live_now'), on: { click: function () {
        liveCheck(true, function () { if (view === 'more') render(); toast(t(LIVE.state === 'ok' ? (LIVE.news ? 'live_title' : 'live_none') : LIVE.state === 'off' ? 'live_off' : 'live_fail')); }); } } }) : null,
      h('h3', { text: t('set_load') }), loadSeg(function () { save(); render(); }), startPick(function () { save(); render(); }), loadFit()]));
    if (kit.papers.length > 1) out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('pick_h') }), h('p', { class: 'muted', text: t('pick_sub') }), papersBtn()]));
    out.appendChild(reminderCard());
    if (installEvt) out.appendChild(h('button', { type: 'button', class: 'btn primary wide', text: t('install'), on: { click: function () {
      installEvt.prompt(); installEvt.userChoice.then(function () { installEvt = null; render(); }, function () {}); } } }));
    var dl = h('ul', { class: 'dates' });
    kit.dates.forEach(function (x) { dl.appendChild(h('li', {}, [h('span', { text: name({ en: x.event, te: x.event_te }) }), h('b', { text: fmtDate(x.date) + (x.end ? ' – ' + fmtDate(x.end) : '') })])); });
    out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('dates_title') }), kit.dates.length ? dl : h('p', { class: 'muted', text: t('dates_none') }),
      h('a', { class: 'btn wide', href: kit.official, target: '_blank', rel: 'noopener noreferrer', text: t('official') })]));
    var file = h('input', { type: 'file', accept: 'application/json,.json', hidden: true, 'aria-label': t('restore') });
    file.addEventListener('change', function () { importFile(file); });
    out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('backup_title') }), h('p', { class: 'muted', text: t('backup_note') }),
      h('button', { type: 'button', class: 'btn wide', text: t('backup'), on: { click: exportFile } }),
      h('button', { type: 'button', class: 'btn wide', text: t('restore'), on: { click: function () { file.click(); } } }), file]));
    if (kit.contact) out.appendChild(h('section', { class: 'card stack' }, [h('h3', { text: t('help_title') }), h('p', { class: 'muted', text: t('help_note') }), mailLink(kit.contact, 'btn wide')]));
    out.appendChild(h('button', { type: 'button', class: 'btn danger wide', text: t('reset'), on: { click: resetAll } }));
    out.append(h('p', { class: 'foot', text: t('privacy') + ' ' + t('not_official', { body: kit.body }) }), h('p', { class: 'foot', text: 'Kalpa Labs · Udyam UDYAM-TS-02-0382711' }),
      h('p', { class: 'foot legal' }, ['Privacy', 'Terms', 'Refunds', 'Cookies'].map(function (x) { return h('a', { href: 'https://kalpalabs.dpdns.org/' + x.toLowerCase(), target: '_blank', rel: 'noopener noreferrer', text: x }); })));
    return out;
  }
  function mailLink(email, cls) {
    return /^[^\s@<>"']+@[^\s@<>"']+\.[a-z]{2,}$/i.test(email) ? h('a', { class: cls, href: 'mailto:' + email, text: email }) : h('span', { text: email });
  }
  // ---------- My exam date, daily load, reminder (audit 4 Dec 2026) ----------
  function dateNote() {
    var o = officialNext();
    return h('p', { class: 'muted', text: o ? t('date_off', { date: fmtDate(o.date) }) : t('date_none') });
  }
  function dateField(cur) {
    var o = officialNext();
    return field('target', t('date_title'), 'date', { value: cur || (o ? o.date : ''), min: day(), max: KT.addDays(day(), 3 * 366) });
  }
  function setTarget(v) {   // the official date itself is not stored: if the board moves it, the app follows
    var o = officialNext();
    S.target = v && !(o && o.date === v) ? v : '';
  }
  function dateDialog() {
    var f = dateField(S.target);
    var body = [dateNote(), f.el];
    if (S.target) body.push(h('button', { type: 'button', class: 'btn wide', text: t('date_clear'), on: { click: function () { S.target = ''; save(); dlg.close(); render(); toast(t('date_saved')); } } }));
    openDialog(t('date_title'), body, t('date_save'), 'primary', function () {
      var v = KT.checkTarget(f.inp.value.trim(), day());
      if (v === null) { f.inp.setAttribute('aria-invalid', 'true'); document.getElementById('f-target-e').textContent = t('err_target'); f.inp.focus(); return false; }
      setTarget(v); save(); render(); toast(t('date_saved')); return true;
    }, f.inp);
  }
  function loadSeg(after) {
    return seg(KT.LOADS.map(function (l) { return [l, t('load_' + l)]; }), S.load, function (v) { S.load = v; after(); }, t('set_load'));
  }
  // Fresh start: today (default), next Monday or the 1st of next month, each with its real date. A day on or after the
  // exam is not offered. Nothing to choose when only today is left.
  function startPick(after) {
    var d = day(), c = KT.countdown(kit, d, S.target), cur = KT.startDay(kit, S, d), seen = {};
    var opts = KT.startChoices(d).filter(function (o) { var ok = !seen[o[1]] && (o[1] === d || !c || o[1] < c.date); seen[o[1]] = 1; return ok; });
    if (opts.length < 2) return null;
    return h('div', { class: 'stack' }, [h('h3', { text: t('begin_title') }), h('p', { class: 'muted small', text: t('begin_sub') }),
      h('div', { class: 'langs starts', role: 'group', 'aria-label': t('begin_title') }, opts.map(function (o) {
        return h('button', { type: 'button', 'aria-pressed': String(o[1] === cur), text: t('begin_' + o[0], { date: fmtDay(o[1]) }),
          on: { click: function () { S.begin = KT.checkBegin(o[1], d) || ''; after(); } } });
      }))]);
  }
  function loadFit() { return h('div', { class: 'stack plan' }, planLines()); }   // plain words for the pace under the load picker
  function reminderCard() {
    var f = field('remind', t('rem_time'), 'time', { value: S.remind || '07:00', step: 60 });
    var from = KT.startDay(K(), S, day());
    return h('section', { class: 'card stack' }, [h('h3', {}, [svg('bell', 'h-ic'), t('rem_title')]), h('p', { class: 'muted', text: t('rem_note') }),
      from > day() ? h('p', { class: 'muted small', text: t('rem_from', { date: fmtDay(from) }) }) : null, f.el,
      h('button', { type: 'button', class: 'btn primary wide', text: t('rem_btn'), on: { click: function () {
        var tm = f.inp.value.trim().slice(0, 5), ex = name({ en: kit.short, te: kit.name_te });
        var r = KT.reminderIcs(kit, S, { time: tm, today: day(), now: Date.now(), title: t('rem_ev', { exam: ex }), body: t('rem_ev_body'), examTitle: t('rem_exam', { exam: ex }) });
        if (!r.ok) { f.inp.setAttribute('aria-invalid', 'true'); document.getElementById('f-remind-e').textContent = t('rem_bad'); return; }
        f.inp.setAttribute('aria-invalid', 'false'); document.getElementById('f-remind-e').textContent = '';
        S.remind = tm; S.cal = true; save();
        download(new Blob([r.text], { type: 'text/calendar;charset=utf-8' }), 'kalpa-' + kit.id + '-study-reminder.ics');
        toast(t('rem_done'));
      } } })]);
  }
  function download(blob, fname) {
    var url = URL.createObjectURL(blob), a = h('a', { href: url, download: fname });
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }

  // ---------- How to use (A369): manual.json = 03-kits/manual/content.json (app sections only), cached for offline ----------
  var MAN = null, manFailed = false;
  function rich(str) {   // "{{key}}" = an app button name, "[[text]]" = a word on another app's screen; both shown bold
    var out = [], re = /\{\{(\w+)\}\}|\[\[([^\]]+)\]\]/g, last = 0, m;
    while ((m = re.exec(str))) {
      if (m.index > last) out.push(str.slice(last, m.index));
      out.push(m[2] && m[2].indexOf('mailto:') === 0 ? mailLink(m[2].slice(7), 'ui') : h('b', { class: 'ui', text: m[1] ? t(m[1]) : m[2] }));
      last = re.lastIndex;
    }
    if (last < str.length) out.push(str.slice(last));
    return out;
  }
  function help() {
    var out = h('div', { class: 'man' });
    out.appendChild(h('button', { type: 'button', class: 'btn back', on: { click: function () { go('more'); } } }, [svg('back'), t('help_back')]));
    if (!MAN) {
      if (manFailed) {
        out.appendChild(h('div', { class: 'card empty', role: 'alert' }, [svg('alert'), h('b', { text: t('help_err') }),
          h('button', { type: 'button', class: 'btn primary', text: t('retry'), on: { click: function () { manFailed = false; render(); } } })]));
        return out;
      }
      out.appendChild(h('div', { class: 'skel', 'aria-hidden': 'true' }, [h('div', { class: 'sk sk-line' }), h('div', { class: 'sk sk-row' }), h('div', { class: 'sk sk-row' })]));
      getJSON('manual.json').then(function (m) { MAN = m; }, function () { manFailed = true; }).then(function () { if (view === 'help') render(); });
      return out;
    }
    var M = MAN[S.lang] || MAN.en;
    out.appendChild(h('h2', { text: M.title }));
    out.appendChild(h('p', { class: 'muted', text: M.intro }));
    M.sections.forEach(function (sec, si) {
      var box = h('section', { class: 'card stack', 'aria-labelledby': 'man-' + sec.id }, [h('h3', { id: 'man-' + sec.id }, [h('span', { class: 'sn num', text: String(si + 1) }), sec.title])]);
      if (sec.intro) box.appendChild(h('p', { class: 'muted' }, rich(sec.intro)));
      if (sec.kind === 'faq') {
        sec.items.forEach(function (it) {
          box.appendChild(h('details', { class: 'qa' }, [h('summary', {}, [h('span', {}, rich(it.title)), svg('chev', 'chev')])].concat(it.lines.map(function (l) { return h('p', {}, rich(l)); }))));
        });
      } else {
        var list = h(sec.kind === 'steps' ? 'ol' : 'ul', { class: 'man-list' + (sec.kind === 'steps' ? ' steps-n' : '') });
        sec.items.filter(function (it) { return !it.pdf; }).forEach(function (it) {   // pdf: true = printed guide only
          var body = h('div', { class: 'tb' }, [it.title ? h('b', {}, rich(it.title)) : null].concat(it.lines.map(function (l) { return h('p', {}, rich(l)); })));
          list.appendChild(h('li', {}, [ICON[it.icon] ? h('span', { class: 'mi' }, [svg(it.icon)]) : null, body]));
        });
        box.appendChild(list);
      }
      out.appendChild(box);
    });
    out.appendChild(h('p', { class: 'foot', text: M.honest }));
    return out;
  }

  function exportFile() {
    try {
      download(new Blob([KT.exportState(S)], { type: 'application/json' }), 'kalpa-' + kit.id + '-backup-' + day() + '.json');
      toast(t('saved_file'));
    } catch (e) { toast(t('load_err')); }
  }
  function importFile(input) {
    var fl = input.files && input.files[0]; input.value = '';
    if (!fl) return;
    if (fl.size > KT.MAX_IMPORT) return toast(t('imp_big'));
    var rd = new FileReader();
    rd.onload = function () {
      var r = KT.importState(String(rd.result), kit);
      if (!r.ok) return toast(t(r.error));
      var prev = S;
      S = r.state; save(); applyTheme(); render();
      toast(t('restored'), function () { S = prev; save(); applyTheme(); render(); });
    };
    rd.onerror = function () { toast(t('imp_bad')); };
    rd.readAsText(fl);
  }
  function resetAll() {
    openDialog(t('reset_q', { exam: kit.short }), [], t('reset_yes'), 'danger-fill', function () {
      var keep = { lang: S.lang, theme: S.theme };
      S = KT.fresh(kit, day()); S.lang = keep.lang; S.theme = keep.theme; S.welcomed = true;
      save(); go('today'); toast(t('reset_done')); return true;
    });
  }

  // ---------- dialog (never the browser confirm()) ----------
  function openDialog(title, body, okText, okClass, onOk, focusEl, noText) {
    dlg.textContent = '';
    var ok = h('button', { type: 'button', class: 'btn ' + okClass, text: okText }), no = h('button', { type: 'button', class: 'btn', text: noText || t('cancel') });
    ok.addEventListener('click', function () { if (onOk() !== false) dlg.close(); });
    no.addEventListener('click', function () { dlg.close(); });
    dlg.appendChild(h('div', { class: 'dlg' }, [h('h2', { id: 'dlgTitle', text: title })].concat(body, [h('div', { class: 'actions' }, [no, ok])])));
    if (typeof dlg.showModal === 'function') dlg.showModal(); else dlg.setAttribute('open', '');
    (focusEl || no).focus();
  }

  // ---------- first run: 4 steps, one choice each, every choice has a default ----------
  // 1 language (TS/AP kits open in Telugu) · 2 exam date · 3 start where you are · 4 daily load
  var W = { done: {}, some: false, date: null };
  function welcome(step) {
    var old = document.querySelector('.welcome'); if (old) old.remove();
    var N = 4, steps = h('div', { class: 'steps', 'aria-hidden': 'true' }, [1, 2, 3, 4].map(function (n) { return h('i', { class: n <= step ? 'on' : '' }); }));
    var body = [steps, h('p', { class: 'small', text: t('w_step', { a: step, b: N }) })], check = null;
    if (step === 1) {
      body.push(h('h2', { class: 'w-t', text: t('w1_title', { exam: kit.short }) }), h('p', { text: t('w1_body') }), h('h3', { class: 'w-h', text: t('w2_title') }));
      body.push(h('div', { class: 'langs', role: 'group', 'aria-label': t('w2_title') }, ['en', 'te', 'hi'].map(function (l) {
        return h('button', { type: 'button', lang: l, 'aria-pressed': String(S.lang === l), text: L[l].lang_name, on: { click: function () { S.lang = l; applyLang(); welcome(1); } } });
      })));
      body.push(h('p', { class: 'small', text: t('w2_body') }));
    }
    if (step === 2) {
      if (W.date === null) W.date = S.target;
      var f = dateField(W.date);
      body.push(svg('today', 'w-art'), h('h2', { class: 'w-t', text: t('w_date_title') }), dateNote(), f.el, h('p', { class: 'small', text: t('w_date_body') }));
      check = function () {
        var v = KT.checkTarget(f.inp.value.trim(), day());
        if (v === null) { f.inp.setAttribute('aria-invalid', 'true'); document.getElementById('f-target-e').textContent = t('err_target'); f.inp.focus(); return false; }
        W.date = v; setTarget(v); return true;
      };
    }
    if (step === 3) body.push.apply(body, whereStep());
    if (step === 4) body.push(h('h2', { class: 'w-t', text: t('w_load_title') }), loadSeg(function () { welcome(4); }), startPick(function () { welcome(4); }), loadFit(),
      h('p', { class: 'small', text: t('w3_title') + '. ' + t('w3_body') }));
    var next = h('button', { type: 'button', class: 'btn primary wide', text: step < N ? t('next') : t('start'), on: { click: function () {
      if (check && !check()) return;
      if (step < N) return welcome(step + 1);
      KT.startWhere(kit, S, W.some ? Object.keys(W.done) : [], day());
      S.welcomed = true; save(); document.querySelector('.welcome').remove(); render(); app.focus();
    } } });
    var actions = step > 1 ? h('div', { class: 'actions' }, [h('button', { type: 'button', class: 'btn', text: t('back'), on: { click: function () { welcome(step - 1); } } }), next]) : next;
    body.push(actions);
    var w = h('section', { class: 'welcome', role: 'dialog', 'aria-modal': 'true', 'aria-label': t('app') }, [h('div', { class: 'w-in' }, body)]);
    document.body.appendChild(w); w.setAttribute('tabindex', '-1'); w.focus({ preventScroll: true });
  }
  // Step 3: "I'm starting fresh" (default) or tick whole subjects / single topics already finished.
  function whereStep() {
    var out = [h('h2', { class: 'w-t', text: t('w_where_title') }), h('p', { text: t('w_where_body') }),
      h('div', { class: 'langs', role: 'group', 'aria-label': t('w_where_title') }, [[false, 'w_fresh'], [true, 'w_some']].map(function (o) {
        return h('button', { type: 'button', 'aria-pressed': String(W.some === o[0]), text: t(o[1]), on: { click: function () { W.some = o[0]; welcome(3); } } });
      }))];
    if (!W.some) return out;
    var count = h('p', { class: 'small num', role: 'status' });
    function recount() { count.textContent = t('w_ticked', { n: Object.keys(W.done).length }); }
    var list = h('div', { class: 'stack' });
    kit.subjects.forEach(function (sub, i) {
      var ts = kit.topics.filter(function (x) { return x.sub === i; }), all = function () { return ts.every(function (x) { return W.done[x.id]; }); };
      var boxes = [], sid = 'ws-' + i;
      var sb = h('input', { type: 'checkbox', id: sid, class: 'cb' });
      function sync() { var n = ts.filter(function (x) { return W.done[x.id]; }).length; sb.checked = n === ts.length; sb.indeterminate = n > 0 && n < ts.length; recount(); }
      sb.addEventListener('change', function () { ts.forEach(function (x, k) { if (sb.checked) W.done[x.id] = 1; else delete W.done[x.id]; boxes[k].checked = sb.checked; }); sync(); });
      var det = h('details', { class: 'w-sub' }, [h('summary', {}, [h('span', { text: t('w_pick') }), svg('chev', 'chev')])]);
      ts.forEach(function (x) {
        var id = 'wt-' + x.id, cb = h('input', { type: 'checkbox', id: id, class: 'cb', checked: !!W.done[x.id] });
        cb.addEventListener('change', function () { if (cb.checked) W.done[x.id] = 1; else delete W.done[x.id]; sync(); });
        boxes.push(cb); det.appendChild(h('label', { class: 'w-row', for: id }, [cb, h('span', { text: name(x) })]));
      });
      list.appendChild(h('div', { class: 'card w-card' }, [h('label', { class: 'w-row w-subj', for: sid }, [sb, h('span', { class: 'tb' }, [h('b', { text: name(sub) }),
        h('span', { class: 'muted small num', text: t('sub_count', { n: ts.length }) })])]), det]));
      sync();
    });
    recount();
    out.push(list, count);
    return out;
  }

  // ---------- start: skeleton is in the HTML until both files arrive ----------
  function fail() {
    app.textContent = '';
    var lt = (L && L.en) || {}, msg = lt.load_err || 'Could not open your plan. Your progress is safe on this phone.';
    app.appendChild(h('div', { class: 'card empty screen', role: 'alert' }, [svg('alert'), h('b', { text: msg }),
      h('button', { type: 'button', class: 'btn primary', text: lt.retry || 'Try again', on: { click: function () { location.reload(); } } })]));
    app.removeAttribute('aria-busy');
  }
  function getJSON(u) {
    var ctl = 'AbortController' in window ? new AbortController() : null, tm = ctl ? setTimeout(function () { ctl.abort(); }, 10000) : 0;
    return fetch(u, ctl ? { signal: ctl.signal } : {}).then(function (r) { clearTimeout(tm); if (!r.ok) throw new Error(r.status); return r.json(); });
  }
  Promise.all([getJSON('kit.json'), getJSON('labels.json')]).then(function (res) {
    kit = res[0]; L = res[1]; KEY = 'kalpa-tracker:' + kit.id + ':v2';
    S = load(); applyTheme();
    if (!canSave) warn(t('nosave'));
    liveBoot();
    view = fromHash();
    if (S.welcomed) render(); else { app.textContent = ''; app.removeAttribute('aria-busy'); applyLang(); welcome(1); }   // nothing tappable behind the welcome
    try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(function () {}); } catch (e) {}   // ask the phone not to clear our data
    liveCheck(false);
  }).catch(fail);

  window.addEventListener('beforeinstallprompt', function (e) { e.preventDefault(); installEvt = e; if (S && view === 'more') render(); });
  window.addEventListener('popstate', function () { view = fromHash(); if (S && S.welcomed && !dlg.open) { render(); window.scrollTo(0, 0); } });
  window.addEventListener('offline', function () { if (L) toast(t('offline')); });
  document.addEventListener('visibilitychange', function () { if (!document.hidden && S && S.welcomed && !dlg.open) { reload(); applyTheme(); render(); } if (!document.hidden && S) liveCheck(false); });  // a new day when the phone wakes
  window.addEventListener('storage', function (e) {   // the same exam open twice: each copy shows the other's ticks instead of overwriting them
    if (!KEY || e.key !== KEY || !S || !S.welcomed) return;
    reload(); if (!dlg.open && view !== 'test') { applyTheme(); render(); }
  });
  window.addEventListener('online', function () { if (S) liveCheck(false); });
  if ('serviceWorker' in navigator && location.protocol !== 'file:') navigator.serviceWorker.register('sw.js').catch(function () {});
})();
