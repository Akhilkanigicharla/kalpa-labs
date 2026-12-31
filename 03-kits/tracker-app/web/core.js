// Kalpa exam tracker v2: pure logic (no DOM, no storage). Works in the browser (window.KT) and in Node tests (require).
// Dates are local 'YYYY-MM-DD' strings so a study day is the student's own calendar day.
(function (root) {
  'use strict';
  var STATUS = ['not', 'learning', 'revised', 'confident'];
  var MAX_IMPORT = 2 * 1024 * 1024;      // a real backup is a few KB; anything over 2 MB is not ours
  var REV_PER_DAY = 5, REV_MAX = 20;      // a missed week must not bury the student: oldest first, the rest tomorrow (see revCap)
  var MAX_MOCKS = 500, MAX_DAYS = 3700, NAME_MAX = 60, NUM_MAX = 10000;
  var ISO = /^\d{4}-\d{2}-\d{2}$/;

  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function iso(d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); }
  function parse(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function isIso(s) {
    if (typeof s !== 'string' || !ISO.test(s)) return false;
    var d = parse(s); return !isNaN(d) && iso(d) === s;
  }
  function addDays(s, n) { var d = parse(s); d.setDate(d.getDate() + n); return iso(d); }
  function daysBetween(a, b) { return Math.round((parse(b) - parse(a)) / 864e5); }

  function fresh(kit, today) {
    return { v: 2, exam: kit.id, lang: kit.lang || 'en', theme: 'system', welcomed: false, start: today, topics: {}, days: [], mocks: [], tm: {}, mins: {}, timer: null,
      target: '', load: 'normal', remind: '07:00', mistakes: [], skip: [], skipSub: [], picked: false, begin: '', cal: false, ticked: false, gsOff: false };
  }
  // Fresh start (Dai, Milkman & Riis 2014: a new week or month makes a new start easier). begin = the day the plan
  // starts: '' = today (the old behaviour). Only three choices are offered: today, next Monday, the 1st of next month.
  function nextMonday(day) {   // on a Monday, "next Monday" is the one a week later
    var n = (8 - parse(day).getDay()) % 7; return addDays(day, n || 7);
  }
  function firstOfNextMonth(day) { var d = parse(day); return iso(new Date(d.getFullYear(), d.getMonth() + 1, 1)); }   // December -> 1 January
  function startChoices(day) { return [['today', day], ['monday', nextMonday(day)], ['month', firstOfNextMonth(day)]]; }
  // '' or null -> ''; today -> ''; a later day up to 62 days ahead -> that day; anything else (junk, past, far future) -> null.
  function checkBegin(v, today) {
    if (v === '' || v == null) return '';
    return isIso(v) && v >= today && v <= addDays(today, 62) ? (v === today ? '' : v) : null;
  }
  function startDay(kit, state, today) {   // a start on or after the exam day is ignored (the app never offers one; an exam date can move)
    var c = countdown(kit, today, state.target);
    return isIso(state.begin) && state.begin > today && !(c && state.begin >= c.date) ? state.begin : today;
  }
  // "My papers": some kits hold papers a student does not take (TS DSC School Assistant: one subject of six; TET: Paper I or II).
  // skip = paper numbers left out of the plan. Never every paper, never an unknown one. Records of a skipped paper are kept.
  // skipSub does the same for one section inside a paper (TET Paper II: Mathematics and Science, or Social Studies).
  function checkSkip(v, kit, subs) {
    var n = subs ? (kit && kit.subjects ? kit.subjects.length : 0) : kit && kit.papers ? kit.papers.length : 0, seen = {}, out = [];
    (Array.isArray(v) ? v : []).forEach(function (i) { if (Number.isInteger(i) && i >= 0 && i < n && !seen[i]) { seen[i] = 1; out.push(i); } });
    return out.length && out.length < n && out.length === (Array.isArray(v) ? v.filter(function (x, j) { return v.indexOf(x) === j; }).length : -1) ? out.sort(function (a, b) { return a - b; }) : [];
  }
  function scope(kit, skip, skipSub) {   // the kit as this student takes it: same kit when nothing is skipped
    skip = skip || []; skipSub = skipSub || [];
    if (!skip.length && !skipSub.length) return kit;
    var off = {}, sub = {}, copy = {};
    skip.forEach(function (i) { off[i] = 1; }); skipSub.forEach(function (i) { sub[i] = 1; });
    kit.subjects.forEach(function (x, i) { if (x && off[x.p]) sub[i] = 1; });
    var mine = kit.topics.filter(function (t) { return !sub[t.sub]; });
    if (!mine.length) return kit;                                  // a choice that leaves nothing is ignored
    Object.keys(kit).forEach(function (k) { copy[k] = kit[k]; });
    copy.topics = mine;
    copy.dates = (kit.dates || []).filter(function (x) {   // a paper's own exam days (TG TET 2027: Paper I 3 and 5 Jan, Social 4 Jan, Maths & Science 6-7 Jan)
      if (!Number.isInteger(x.paper)) return true;
      if (off[x.paper]) return false;
      return !x.sub || kit.subjects.some(function (s, i) { return s && s.p === x.paper && !sub[i] && String(s.en).indexOf(x.sub) >= 0; });
    });
    return copy;
  }
  // A line that was later broken into sub-topics keeps the student's work: its saved record is copied to each sub-topic
  // that has none of its own (kit.moved = {old id: [new ids]}, written by build.py).
  function moveOld(t, kit) {
    var mv = kit.moved && typeof kit.moved === 'object' ? kit.moved : {}, out = Object.assign({}, t);
    Object.keys(mv).forEach(function (old) {
      if (!Object.prototype.hasOwnProperty.call(t, old) || !Array.isArray(mv[old])) return;
      var rank = function (x) { return x && typeof x === 'object' ? (x.s || 0) * 10 + (x.r || 0) : -1; };
      mv[old].forEach(function (n) {                     // several old lines may meet in one new item: the furthest-along record wins
        var own = Object.prototype.hasOwnProperty.call(t, n), have = Object.prototype.hasOwnProperty.call(out, n);
        if (!own && (!have || rank(t[old]) > rank(out[n]))) out[n] = JSON.parse(JSON.stringify(t[old]));
      });
      delete out[old];
    });
    return out;
  }
  function topicState(state, id) { return state.topics[id] || { s: 0, d: '', r: 0, rd: '' }; }
  function markActive(state, today) { if (state.days.indexOf(today) < 0) state.days.push(today); }
  function did(state, today) { markActive(state, today); state.ticked = true; }   // a topic ticked by the student (not the timer, not the welcome)

  // Countdown: the student's own exam date ("My exam date") if set and not past, else the first CONFIRMED official
  // exam day from today on (only official dates reach the kit, build.py). A multi-day window counts until its last day.
  // win = that window has started: each student's own day is on the admit card, so the app asks for it.
  function countdown(kit, today, target) {
    var own = isIso(target) && target >= today, next = own ? target : (kit.dates || []).filter(function (x) { return x.exam && (x.date >= today || (x.end || '') >= today); })
      .map(function (x) { return x.date >= today ? x.date : x.end; }).sort()[0];
    if (!next) return null;
    var days = daysBetween(today, next), win = !own && (kit.dates || []).some(function (x) { return x.exam && x.end === next && x.date < today; });
    return { date: next, days: days, finalStretch: days <= 90, own: own, win: win };
  }

  // "My exam date": '' clears it; otherwise a real date from today up to 3 years ahead. Returns the clean value or null.
  function checkTarget(v, today) {
    if (v === '' || v == null) return '';
    return isIso(v) && v >= today && v <= addDays(today, 3 * 366) ? v : null;
  }

  // Daily load picked at welcome: normal = the kit's pace, light one less, intense double.
  var LOADS = ['light', 'normal', 'intense'], MAX_PER_DAY = 10, DEPTH_MAX = 5, BUFFER = 14;
  function loadBase(kit, load) {
    var n = (kit.plan && kit.plan.perDay) || 2;
    return load === 'light' ? Math.max(1, n - 1) : load === 'intense' ? n * 2 : n;
  }

  // A topic is OPEN when it has been started but its days are not all done: status "learning" with no first-study
  // date, so no revision is scheduled yet. k = days done, q = days planned (fixed when started), kd = day of the last one.
  // (A backup with a broken date lands here too, with one day left, instead of being stranded.)
  function isOpen(x) { return !!x && x.s === 1 && !x.d; }
  function openK(x) { return Number.isInteger(x.k) && x.k > 0 ? x.k : 0; }
  function openQ(x) { return Number.isInteger(x.q) && x.q > openK(x) ? x.q : openK(x) + 1; }

  // The plan. A SITTING is one day's work on one topic; the load is sittings a day (1 / 2 / 4).
  //  - Exam date known and short of time: the pace rises so everything fits before the last 14 days, or the first half when under 28 days are left (cap 10 a day);
  //    `tight` says so, `unfit` counts what cannot fit even at the cap before the exam itself.
  //  - Exam date known and time to spare: each new topic gets `depth` days (cap 5) instead of the plan running dry.
  //  - No date: the load pace. `finish` is the day the first round ends if the pace is kept ('' when it cannot fit).
  function plan(kit, state, today) {
    var fresh_ = 0, open = 0, owed = 0, used = 0;                  // used = sittings already done today
    kit.topics.forEach(function (t) {
      var x = topicState(state, t.id);
      if (x.s === 0) fresh_++; else if (isOpen(x)) { open++; owed += openQ(x) - openK(x); if (x.kd === today) used++; }
      else if (x.d === today && x.r === 0) used++;
    });
    var m = loadBase(kit, state.load), c = countdown(kit, today, state.target), from = startDay(kit, state, today);
    var cd = c ? c.days - daysBetween(today, from) : null;          // days from the plan's first day to the exam
    var out = { left: fresh_ + open, days: cd, date: c ? c.date : '', start: from, load: m, perDay: Math.min(m, MAX_PER_DAY), depth: 1, tight: false, unfit: 0, finish: '', sittings: fresh_ + owed };
    if (c && cd <= 0) { out.perDay = 0; return out; }
    if (c) {
      var D = Math.max(1, cd - BUFFER, Math.ceil(cd / 2));   // study days: all but the last 14, or half the days when under 28 are left (no one-day cram at day 15)
      if (fresh_ + owed > m * D) {                                 // not enough sittings: one day per topic, open topics close at their next sitting
        if (fresh_ + open > m * D) { out.tight = true; out.perDay = Math.min(Math.ceil((fresh_ + open) / D), MAX_PER_DAY); }
        out.sittings = fresh_ + open;
        out.unfit = Math.max(0, out.sittings - MAX_PER_DAY * cd);
      } else if (fresh_) {                                         // extra days per topic come only out of the days before the last 14, never out of them
        var Ds = Math.max(0, cd - BUFFER);                    // a topic gets one sitting a day, so it cannot have more days than are left
        out.depth = Math.max(1, Math.min(DEPTH_MAX, Ds, Math.floor((m * Ds - used - owed) / fresh_)));
        out.sittings = owed + fresh_ * out.depth;
      }
    }
    out.squeeze = !!c && out.sittings === fresh_ + open && owed > open;   // open topics lose their extra days
    out.revs = Math.round(revNeed(kit, out)); out.revLate = revNeed(kit, out) > REV_MAX;   // revisions a day this pace creates; over 20 they will run late
    if (out.sittings && !out.unfit) out.finish = addDays(from, Math.ceil(out.sittings / out.perDay) - 1);
    return out;
  }
  function perDay(kit, state, today) { return plan(kit, state, today).perDay; }
  // What each day with a topic is for. The methods are the kit's 10 sourced ones (research/study-methods-…md);
  // putting them in this order over the days is the kit's own plan: try real questions and learn, say it and recall
  // with the book closed, solve past questions, work through the mistakes, one timed round.
  var ROLES = ['try', 'aloud', 'solve', 'fix', 'timed'];
  function dayRoles(q) {
    q = Number.isInteger(q) && q > 0 ? Math.min(q, DEPTH_MAX) : 1;
    return q === 1 ? ['one'] : q === 2 ? ['try', 'solve'] : ROLES.slice(0, q);
  }
  // Revisions shown in a day. Every studied topic comes back 4 times, so a student who studies 2 new topics a day owes
  // about 8 revisions a day; a flat cap of 5 made the pile grow for ever. The cap is 1.5 x what the pace creates
  // (room to catch up after a missed day), never under 5 and never over 20.
  function revNeed(kit, p) { return ((kit.plan && kit.plan.revision) || [1, 3, 7, 21]).length * p.perDay / p.depth; }
  function revCap(kit, p) { return Math.max(REV_PER_DAY, Math.min(REV_MAX, Math.ceil(1.5 * revNeed(kit, p)))); }

  // Welcome "start where you are": topics already studied become Revised (counted as done, revisions keep coming).
  // Not a study day, so the streak is untouched. Ids not in this kit are ignored.
  function startWhere(kit, state, ids, day) {
    var ok = {}, n = 0; kit.topics.forEach(function (t) { ok[t.id] = 1; });
    (Array.isArray(ids) ? ids : []).forEach(function (id) {
      if (typeof id !== 'string' || !Object.prototype.hasOwnProperty.call(ok, id) || topicState(state, id).s >= 2) return;
      state.topics[id] = { s: 2, d: day, r: 1, rd: '' }; n++;
    });
    return n;
  }

  // Revisions at 1/3/7/21 days after first study. Due = the next step's day has come.
  function revisionsDue(kit, state, today) {
    var rev = (kit.plan && kit.plan.revision) || [1, 3, 7, 21], out = [];
    kit.topics.forEach(function (t) {
      var x = state.topics[t.id];
      if (!x || !x.d || x.r >= rev.length) return;
      var due = addDays(x.d, rev[x.r]);                     // 1/3/7/21 days after first study...
      if (x.r && x.rd) { var gap = addDays(x.rd, rev[x.r] - rev[x.r - 1]); if (gap > due) due = gap; }   // ...but never right after a late revision
      if (due <= today && x.rd !== today) out.push({ topic: t, due: due, step: x.r + 1, late: daysBetween(due, today) });
    });
    return out.sort(function (a, b) { return a.due < b.due ? -1 : a.due > b.due ? 1 : a.topic.n - b.topic.n; });
  }

  // Today's list: what was studied/revised today (shown ticked) + what is still to do.
  function today(kit, state, day) {
    var p = plan(kit, state, day), sat = [], open = [];
    var learnt = kit.topics.filter(function (t) { var x = state.topics[t.id]; return x && x.d === day && x.r === 0; });
    kit.topics.forEach(function (t) { var x = state.topics[t.id]; if (isOpen(x)) (x.kd === day ? sat : open).push(t); });
    var wait = p.start > day, need = wait ? 0 : Math.max(0, p.perDay - learnt.length - sat.length - open.length);   // before a fresh start: no new topics
    var fresh_ = kit.topics.filter(function (t) { return topicState(state, t.id).s === 0; }).slice(0, need);
    function of(x) { return p.squeeze ? openK(x) + 1 : openQ(x); }
    var revised = kit.topics.filter(function (t) { var x = state.topics[t.id]; return x && x.rd === day; });
    var allDue = revisionsDue(kit, state, day), due = allDue.slice(0, Math.max(0, revCap(kit, p) - revised.length));
    var tasks = [];
    revised.forEach(function (t) { tasks.push({ kind: 'revise', topic: t, done: true }); });
    due.forEach(function (d) { tasks.push({ kind: 'revise', topic: d.topic, done: false, step: d.step, late: d.late }); });
    learnt.forEach(function (t) { var x = state.topics[t.id], q = x.q > 1 ? x.q : 1; tasks.push({ kind: 'learn', topic: t, done: true, sit: q, of: q }); });
    sat.forEach(function (t) { var x = state.topics[t.id]; tasks.push({ kind: 'learn', topic: t, done: true, sit: openK(x), of: Math.max(of(x), openK(x) + 1) }); });
    open.forEach(function (t) { var x = state.topics[t.id]; tasks.push({ kind: 'learn', topic: t, done: false, sit: openK(x) + 1, of: of(x) }); });
    fresh_.forEach(function (t) { tasks.push({ kind: 'learn', topic: t, done: false, sit: 1, of: p.depth }); });
    var left = tasks.filter(function (x) { return !x.done; }).length;
    return { tasks: tasks, left: left, done: tasks.length - left, later: allDue.length - due.length,
      finished: !p.left && !allDue.length, waiting: wait ? p.start : '' };
  }

  function learn(state, id, day) {
    var x = topicState(state, id);
    state.topics[id] = { s: Math.max(x.s, 1), d: day, r: 0, rd: '' };
    did(state, day);
  }
  // One day's work on a topic. The last planned day (or any day when time is short) closes it: first-study date set, revisions start.
  function study(kit, state, id, day) {
    var x = topicState(state, id);
    if (isOpen(x) && x.kd === day) return;                 // already done today (a quick double tap counts once)
    if (x.d === day && x.r === 0) return;
    if (x.s > 1 || x.d) return learn(state, id, day);
    var p = plan(kit, state, day), k = openK(x) + 1, q = isOpen(x) ? (p.squeeze ? k : openQ(x)) : p.depth;
    if (k >= q) { learn(state, id, day); if (q > 1) { state.topics[id].k = q; state.topics[id].q = q; } return; }
    state.topics[id] = { s: 1, d: '', r: 0, rd: '', k: k, q: q, kd: day };
    did(state, day);
  }
  function revise(kit, state, id, day) {
    var rev = (kit.plan && kit.plan.revision) || [1, 3, 7, 21], x = topicState(state, id);
    if (x.rd === day) return;                              // already revised today (a quick double tap counts once)
    if (!x.d) x.d = day;
    x.r = Math.min(x.r + 1, rev.length); x.rd = day;
    x.s = x.r >= rev.length ? 3 : Math.max(x.s, 2);
    state.topics[id] = x; did(state, day);
  }
  function undo(state, id, kind, day) {   // untick a task done by mistake today
    var x = state.topics[id]; if (!x) return;
    if (kind === 'learn' && x.d === day && x.r === 0) {            // the closing day: back to open with one day less, or to not started
      if (x.q > 1) state.topics[id] = { s: 1, d: '', r: 0, rd: '', k: x.q - 1, q: x.q, kd: '' }; else delete state.topics[id];
    } else if (kind === 'learn' && isOpen(x) && x.kd === day) {
      if (openK(x) > 1) { x.k = openK(x) - 1; x.kd = ''; } else delete state.topics[id];
    }
    else if (kind === 'revise' && x.rd === day) { x.r = Math.max(0, x.r - 1); x.rd = ''; x.s = x.r ? 2 : 1; }
  }
  function setStatus(state, id, s, day) {
    if (s === 0) { delete state.topics[id]; return; }
    var x = topicState(state, id);
    state.topics[id] = { s: s, d: x.d || day, r: s === 3 ? Math.max(x.r, 4) : s === 2 ? Math.max(x.r, 1) : x.r, rd: x.rd };
    did(state, day);
  }

  // Streak: days in a row with any study. Still alive until the end of today if yesterday counted.
  function streak(days, day) {
    var set = {}; (days || []).forEach(function (d) { set[d] = 1; });
    var doneToday = !!set[day], cur = doneToday ? day : addDays(day, -1), n = 0;
    while (set[cur]) { n++; cur = addDays(cur, -1); if (n > MAX_DAYS) break; }
    return { count: n, doneToday: doneToday };
  }

  function subjects(kit, state) {
    return kit.subjects.map(function (s, i) {
      var ts = kit.topics.filter(function (t) { return t.sub === i; }), c = [0, 0, 0, 0];
      ts.forEach(function (t) { c[topicState(state, t.id).s]++; });
      var started = ts.length - c[0], done = c[2] + c[3];   // done = revised + confident; "learning" is only started
      return { i: i, name: s, total: ts.length, counts: c, started: started, done: done,
        pct: ts.length ? Math.round(100 * started / ts.length) : 0, pctDone: ts.length ? Math.round(100 * done / ts.length) : 0,
        complete: ts.length > 0 && done === ts.length };   // earned badge: every topic revised or confident (the ring shows 100%)
    });
  }

  // "Getting started" (endowed progress, Nunes & Dreze 2006), true steps only: each one is read from what really happened.
  // cal = the calendar file was made on this phone; ticked = the student ticked a topic (Today or Progress). n = syllabus lines, a line split into study parts counts once, as on the kit's shop page (24 Dec 2026: 117 there, 126 here).
  function setupSteps(kit, state) {
    var s = [{ k: 'unlock', done: true }, { k: 'syllabus', done: kit.topics.length > 0, n: kit.topics.filter(function (t) { return !t.part || t.part[0] === 1; }).length },
      { k: 'cal', done: state.cal === true }, { k: 'first', done: state.ticked === true }];
    var n = s.filter(function (x) { return x.done; }).length;
    return { steps: s, done: n, all: n === s.length };
  }

  function mockRows(mocks) {
    return (mocks || []).slice().sort(function (a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : a.at - b.at; })
      .map(function (m) {
        return { m: m, score: Math.round(1000 * m.got / m.total) / 10, acc: m.tried ? Math.round(1000 * m.right / m.tried) / 10 : null };
      });
  }

  function paperIndex(v, kit) {   // which paper a mock was for; -1 = not said
    var n = v === '' || v == null ? -1 : Number(v), max = kit && kit.papers ? kit.papers.length : 0;
    return Number.isInteger(n) && n >= 0 && n < max ? n : -1;
  }
  // The paper with the lowest average %, once the student has scores in at least 2 papers.
  function weakestPaper(kit, mocks) {
    var by = {};
    (mocks || []).forEach(function (m) { if (m.p >= 0) (by[m.p] = by[m.p] || []).push(100 * m.got / m.total); });
    var keys = Object.keys(by); if (keys.length < 2) return null;
    var best = null;
    keys.forEach(function (k) {
      var avg = Math.round(by[k].reduce(function (a, b) { return a + b; }, 0) / by[k].length);
      if (!best || avg < best.avg) best = { p: Number(k), avg: avg, n: by[k].length };
    });
    return best;
  }

  // ---------- Mistake notebook: every wrong answer comes back after 1, 3 and 7 days until it is right 3 times in a row ----------
  var MISTAKE_GAPS = [1, 3, 7], MAX_MISTAKES = 400, TEXT_MAX = 300;
  function clean(v) { return Array.from(String(v == null ? '' : v).replace(/\s+/g, ' ').trim()).slice(0, TEXT_MAX).join(''); }
  function checkMistake(f, kit) {
    var q = clean(f.q), a = clean(f.a), e = {};
    if (!q) e.q = 'err_need';
    if (!a) e.a = 'err_need';
    if (Object.keys(e).length) return { ok: false, errors: e };
    var tid = kit.topics.some(function (t) { return t.id === f.tid; }) ? f.tid : '';
    var c = [1, 2, 3, 4].indexOf(Number(f.c)) >= 0 ? Number(f.c) : 0;
    return { ok: true, mistake: { id: 'x' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), q: q, a: a, tid: tid, c: c, step: 0, due: '', d: '' } };
  }
  function addMistake(state, m, day) {
    m.d = day; m.step = 0; m.due = addDays(day, MISTAKE_GAPS[0]);
    state.mistakes.push(m); if (state.mistakes.length > MAX_MISTAKES) state.mistakes.shift();
    markActive(state, day);
  }
  // Why the mistakes happen: counts per cause and the most common one (only once 3 mistakes carry a cause).
  function mistakeCauses(state) {
    var n = [0, 0, 0, 0, 0], t = 0, top = 0;
    (state.mistakes || []).forEach(function (m) { if (m.c >= 1 && m.c <= 4) { n[m.c]++; t++; } });
    for (var i = 1; i <= 4; i++) if (n[i] > n[top]) top = i;
    return { n: n, tagged: t, top: t >= 3 ? top : 0 };
  }
  function mistakesDue(state, day) { return (state.mistakes || []).filter(function (m) { return m.due && m.due <= day; }); }
  function retryMistake(state, id, ok, day) {
    var m = (state.mistakes || []).filter(function (x) { return x.id === id; })[0]; if (!m) return;
    if (ok) { m.step += 1; m.due = m.step >= MISTAKE_GAPS.length ? '' : addDays(day, MISTAKE_GAPS[m.step]); }
    else { m.step = 0; m.due = addDays(day, MISTAKE_GAPS[0]); }
    markActive(state, day);
  }
  function mistakeCount(state) {
    var done = (state.mistakes || []).filter(function (m) { return m.step >= MISTAKE_GAPS.length; }).length;
    return { open: (state.mistakes || []).length - done, mastered: done };
  }

  // Mock form check: plain-language problem keys (labels.json has the words), or the clean mock.
  function checkMock(f, day, kit) {
    var e = {}, n = function (v) { return v === '' || v == null ? null : Number(v); };
    var got = n(f.got), total = n(f.total), tried = n(f.tried), right = n(f.right);
    var name = String(f.name || '').replace(/\s+/g, ' ').trim().slice(0, NAME_MAX);
    if (!isIso(f.date) || f.date > day) e.date = 'err_date';
    if (total == null || !isFinite(total) || total <= 0 || total > NUM_MAX) e.total = 'err_total';
    if (got == null || !isFinite(got) || got < -NUM_MAX || got > NUM_MAX) e.got = 'err_got';   // negative marking can go below 0
    else if (!e.total && got > total) e.got = 'err_got_big';
    if (tried != null && (!isFinite(tried) || tried < 0 || tried > NUM_MAX || tried % 1)) e.tried = 'err_count';
    if (right != null && (!isFinite(right) || right < 0 || right % 1)) e.right = 'err_count';
    else if (right != null && (tried == null || right > tried)) e.right = 'err_right_big';
    if (Object.keys(e).length) return { ok: false, errors: e };
    return { ok: true, mock: { id: 'm' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), at: Date.now(), date: f.date, name: name,
      got: got, total: total, tried: tried == null ? 0 : tried, right: right == null ? 0 : right, p: paperIndex(f.paper, kit) } };
  }

  // Practice paper (a timed test the student takes inside the app). The file comes over the network, so it is
  // hostile until checked: a wrong shape anywhere and the whole paper is refused; strings are cut to a safe length.
  var TXT = 1200;
  function bi(x, max) {
    if (!x || typeof x !== 'object' || typeof x.en !== 'string' || !x.en.trim()) return null;
    return { en: x.en.slice(0, max || TXT), te: typeof x.te === 'string' ? x.te.slice(0, max || TXT) : '' };
  }
  function checkPaper(raw, kit) {
    if (!raw || typeof raw !== 'object' || raw.v !== 1 || raw.exam !== kit.id || typeof raw.id !== 'string' || !/^[a-z0-9-]{1,20}$/.test(raw.id)) return null;
    var mins = raw.minutes, secs = Array.isArray(raw.sections) ? raw.sections.map(function (x) { return bi(x, 120); }) : null;
    var pas = Array.isArray(raw.passages) ? raw.passages.map(function (x) { return bi(x, 4000); }) : [];
    if (typeof mins !== 'number' || mins < 1 || mins > 600 || mins % 1 || !secs || !secs.length || secs.length > 20 || secs.indexOf(null) >= 0 || pas.indexOf(null) >= 0 || pas.length > 40) return null;
    if (!Array.isArray(raw.questions) || !raw.questions.length || raw.questions.length > 300) return null;
    var qs = [];
    for (var i = 0; i < raw.questions.length; i++) {
      var q = raw.questions[i], o = q && Array.isArray(q.o) && q.o.length === 4 ? q.o.map(function (x) { return bi(x, 400); }) : null;
      if (!q || !o || o.indexOf(null) >= 0 || [0, 1, 2, 3].indexOf(q.a) < 0 || typeof q.s !== 'number' || !secs[q.s]) return null;
      var qq = bi(q.q), e = bi(q.e); if (!qq || !e) return null;
      if (q.p != null && (typeof q.p !== 'number' || !pas[q.p])) return null;
      var l = null;
      if (q.l != null) {
        if (!Array.isArray(q.l.en) || q.l.en.length > 8 || q.l.en.some(function (x) { return typeof x !== 'string'; })) return null;
        l = { en: q.l.en.map(function (x) { return x.slice(0, 400); }), te: Array.isArray(q.l.te) && q.l.te.length === q.l.en.length ? q.l.te.map(function (x) { return String(x).slice(0, 400); }) : [] };
      }
      qs.push({ n: i + 1, s: q.s, q: qq, o: o, a: q.a, e: e, p: q.p == null ? null : q.p, l: l });
    }
    return { id: raw.id, paper: typeof raw.paper === 'number' && raw.paper >= 0 && raw.paper % 1 === 0 ? raw.paper : -1, minutes: mins,
      title: bi(raw.title, 120) || { en: 'Practice paper', te: '' }, note: bi(raw.note, 600), sections: secs, passages: pas, questions: qs };
  }
  // Score: one mark a right answer, nothing taken off (the official notification states no minus marks).
  function scoreTest(paper, ans) {
    var out = { right: 0, wrong: 0, left: 0, n: paper.questions.length, bySec: paper.sections.map(function () { return { right: 0, n: 0 }; }) };
    paper.questions.forEach(function (q, i) {
      var a = ans && Object.prototype.hasOwnProperty.call(ans, i) ? ans[i] : null, b = out.bySec[q.s];
      b.n++;
      if (a === null || [0, 1, 2, 3].indexOf(a) < 0) out.left++; else if (a === q.a) { out.right++; b.right++; } else out.wrong++;
    });
    return out;
  }

  // Live updates. The host serves a small live.json per exam (dates + the build's fingerprints). Everything in it is
  // hostile until checked: wrong shape, a non-https link or one odd row and the whole file is refused; unknown keys are dropped.
  var REV = /^[a-f0-9]{6,40}$/;
  function checkLive(raw, kit) {
    if (!raw || typeof raw !== 'object' || Array.isArray(raw) || raw.v !== 1 || raw.id !== kit.id) return null;
    if (typeof raw.rev !== 'string' || !REV.test(raw.rev) || typeof raw.trev !== 'string' || !REV.test(raw.trev) || !isIso(raw.checked)) return null;
    if (!Array.isArray(raw.dates) || raw.dates.length > 40) return null;
    var dates = [];
    for (var i = 0; i < raw.dates.length; i++) {
      var x = raw.dates[i];
      if (!x || typeof x !== 'object' || !isIso(x.date) || typeof x.event !== 'string' || !x.event || x.event.length > 200 || typeof x.exam !== 'boolean') return null;
      if (typeof x.source !== 'string' || x.source.length > 300 || !/^https:\/\/[a-z0-9.-]+\.[a-z]{2,}(\/[^\s<>"']*)?$/i.test(x.source)) return null;
      if (x.event_te !== undefined && (typeof x.event_te !== 'string' || x.event_te.length > 200)) return null;
      if (x.end !== undefined && (!isIso(x.end) || x.end < x.date)) return null;
      var row = { date: x.date, event: x.event, source: x.source, exam: x.exam };
      if (x.event_te) row.event_te = x.event_te;
      if (x.end) row.end = x.end;
      if (x.paper !== undefined) { if (!Number.isInteger(x.paper) || x.paper < 0 || x.paper > 9) return null; row.paper = x.paper; }
      if (x.sub !== undefined) { if (typeof x.sub !== 'string' || x.sub.length > 40) return null; row.sub = x.sub; }
      dates.push(row);
    }
    return { rev: raw.rev, trev: raw.trev, checked: raw.checked, dates: dates };
  }
  // What changed for a student whose app holds `kit`: date rows that are new, how many old rows went, and whether the topic list changed (needs a refresh).
  function liveNews(kit, live) {
    if (!live || live.rev === kit.rev) return null;
    function key(x) { return x.date + '|' + (x.end || '') + '|' + x.event; }
    var old = {}, now = {};
    (kit.dates || []).forEach(function (x) { old[key(x)] = 1; }); live.dates.forEach(function (x) { now[key(x)] = 1; });
    return { rev: live.rev, added: live.dates.filter(function (x) { return !old[key(x)]; }), gone: (kit.dates || []).filter(function (x) { return !now[key(x)]; }).length, build: live.trev !== kit.trev };
  }

  // Backup import: everything from a file is hostile until checked. Unknown keys and topics are dropped.
  function importState(text, kit) {
    if (typeof text !== 'string') return { ok: false, error: 'imp_bad' };
    if (text.length > MAX_IMPORT) return { ok: false, error: 'imp_big' };
    var raw; try { raw = JSON.parse(text); } catch (e) { return { ok: false, error: 'imp_bad' }; }
    if (!raw || typeof raw !== 'object' || Array.isArray(raw) || raw.v !== 2 || typeof raw.exam !== 'string') return { ok: false, error: 'imp_bad' };
    if (raw.exam !== kit.id) return { ok: false, error: 'imp_other' };
    var ids = {}; kit.topics.forEach(function (t) { ids[t.id] = 1; });
    var out = fresh(kit, isIso(raw.start) ? raw.start : iso(new Date()));
    out.lang = ['en', 'te', 'hi'].indexOf(raw.lang) >= 0 ? raw.lang : out.lang;
    out.theme = ['system', 'light', 'dark'].indexOf(raw.theme) >= 0 ? raw.theme : 'system';
    out.welcomed = true;
    out.target = isIso(raw.target) ? raw.target : '';
    out.load = LOADS.indexOf(raw.load) >= 0 ? raw.load : 'normal';
    out.remind = typeof raw.remind === 'string' && TIME.test(raw.remind) ? raw.remind : '07:00';
    out.skip = checkSkip(raw.skip, kit); out.skipSub = checkSkip(raw.skipSub, kit, true); out.picked = raw.picked === true;
    out.begin = checkBegin(raw.begin, iso(new Date())) || '';    // a start day that has come (or junk) is simply today
    out.cal = raw.cal === true; out.gsOff = raw.gsOff === true;
    var t = raw.topics && typeof raw.topics === 'object' && !Array.isArray(raw.topics) ? raw.topics : {};
    t = moveOld(t, kit);
    Object.keys(t).forEach(function (k) {
      if (!Object.prototype.hasOwnProperty.call(ids, k)) return;
      var x = t[k]; if (!x || typeof x !== 'object') return;
      var s = x.s, r = x.r;
      if (!(s === 1 || s === 2 || s === 3)) return;
      out.topics[k] = { s: s, d: isIso(x.d) ? x.d : '', r: Number.isInteger(r) && r >= 0 && r <= 10 ? r : 0, rd: isIso(x.rd) ? x.rd : '' };
      var q = x.q, n = x.k, open = s === 1 && !out.topics[k].d;   // days-per-topic fields: whole numbers in range or not at all
      if (Number.isInteger(q) && q >= 2 && q <= DEPTH_MAX && Number.isInteger(n) && n >= 1 && (open ? n < q : n === q)) {
        out.topics[k].k = n; out.topics[k].q = q;
        if (open) out.topics[k].kd = isIso(x.kd) ? x.kd : '';
      }
    });
    var seen = {};
    (Array.isArray(raw.days) ? raw.days : []).slice(0, MAX_DAYS * 2).forEach(function (d) { if (isIso(d) && !seen[d]) { seen[d] = 1; out.days.push(d); } });
    out.days = out.days.sort().slice(-MAX_DAYS);
    (Array.isArray(raw.mocks) ? raw.mocks : []).slice(0, MAX_MOCKS).forEach(function (m) {
      if (!m || typeof m !== 'object') return;
      var c = checkMock({ date: m.date, name: typeof m.name === 'string' ? m.name : '', got: m.got, total: m.total,
        tried: m.tried || null, right: m.tried ? m.right : null, paper: m.p }, '9999-12-31', kit);
      if (!c.ok) return;
      c.mock.at = Number.isFinite(m.at) ? m.at : c.mock.at;
      if (typeof m.id === 'string' && /^[a-z0-9]{1,24}$/.test(m.id)) c.mock.id = m.id;
      out.mocks.push(c.mock);
    });
    (Array.isArray(raw.mistakes) ? raw.mistakes : []).slice(0, MAX_MISTAKES).forEach(function (m) {
      if (!m || typeof m !== 'object' || typeof m.q !== 'string' || typeof m.a !== 'string') return;
      var c = checkMistake({ q: m.q, a: m.a, tid: m.tid, c: m.c }, kit); if (!c.ok) return;
      var x = c.mistake;
      if (typeof m.id === 'string' && /^[a-z0-9]{1,24}$/.test(m.id)) x.id = m.id;
      x.step = Number.isInteger(m.step) && m.step >= 0 && m.step <= MISTAKE_GAPS.length ? m.step : 0;
      x.d = isIso(m.d) ? m.d : out.start;
      x.due = x.step >= MISTAKE_GAPS.length ? '' : isIso(m.due) ? m.due : addDays(x.d, MISTAKE_GAPS[x.step]);
      out.mistakes.push(x);
    });
    var tm = raw.tm && typeof raw.tm === 'object' && !Array.isArray(raw.tm) ? raw.tm : {};
    Object.keys(tm).forEach(function (k) {
      if (Object.prototype.hasOwnProperty.call(ids, k) && Number.isInteger(tm[k]) && tm[k] > 0 && tm[k] <= 100000) out.tm[k] = tm[k];
    });
    var mins = raw.mins && typeof raw.mins === 'object' && !Array.isArray(raw.mins) ? raw.mins : {};
    Object.keys(mins).slice(0, MAX_DAYS * 2).forEach(function (k) {
      if (isIso(k) && Number.isInteger(mins[k]) && mins[k] > 0 && mins[k] <= 1440) out.mins[k] = mins[k];
    });
    var tmr = raw.timer;
    if (tmr && typeof tmr === 'object' && Number.isFinite(tmr.start) && tmr.start > 0 && (tmr.topic === '' || Object.prototype.hasOwnProperty.call(ids, tmr.topic)))
      out.timer = { start: tmr.start, topic: tmr.topic };
    // ticked: saved since 22 Dec 2026; an older save with study days and topics was made by ticking (the only other day-maker is the timer)
    out.ticked = raw.ticked === true || (raw.ticked === undefined && out.days.length > 0 && Object.keys(out.topics).length > 0);
    return { ok: true, state: out };
  }

  // Study timer: one tap starts 25 minutes; minutes go to the topic and the day (a study day counts for the streak).
  var TIMER_MIN = 25;
  function timerLeft(state, now) {
    if (!state.timer) return null;
    var ms = state.timer.start + TIMER_MIN * 60000 - now;
    return ms > 0 ? ms : 0;
  }
  function logMinutes(state, id, day, mins) {
    mins = Math.max(0, Math.min(Math.round(mins), 1440));
    if (!mins) return 0;
    if (id) state.tm[id] = Math.min((state.tm[id] || 0) + mins, 100000);
    state.mins[day] = Math.min((state.mins[day] || 0) + mins, 1440);
    markActive(state, day);
    return mins;
  }
  function stopTimer(state, now) {   // returns the minutes logged (whole minutes actually studied, max 25)
    var t = state.timer; if (!t) return 0;
    state.timer = null;
    var mins = Math.floor(Math.min(now - t.start, TIMER_MIN * 60000) / 60000);
    return mins > 0 ? logMinutes(state, t.topic, iso(new Date(t.start)), mins) : 0;
  }

  function exportState(state) { return JSON.stringify(state); }

  // Daily study reminder as an .ics file, made on the phone (no server). One daily event with an alarm at the
  // student's time (floating local time, so it rings at that clock time), plus the exam day(s) with a 1-day alarm.
  var TIME = /^([01]\d|2[0-3]):[0-5]\d$/;
  function icsText(s) { return String(s).replace(/[\\;,]/g, function (c) { return '\\' + c; }).replace(/\r?\n|\r/g, '\\n'); }
  function fold(line) {   // RFC 5545: lines over 75 octets continue on the next line after a space; never split a character
    var out = '', n = 0;
    for (var ch of line) {
      var b = ch.codePointAt(0) < 0x80 ? 1 : ch.codePointAt(0) < 0x800 ? 2 : ch.codePointAt(0) < 0x10000 ? 3 : 4;
      if (n + b > 75) { out += '\r\n '; n = 1; }
      out += ch; n += b;
    }
    return out;
  }
  function stamp(d) { return d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, ''); }
  function reminderIcs(kit, state, o) {   // o = { time: 'HH:MM', today, now (ms), title, body, examTitle }
    if (!o || !TIME.test(o.time) || !isIso(o.today)) return { ok: false, error: 'rem_bad' };
    var ds = startDay(kit, state, o.today).replace(/-/g, ''), hm = o.time.replace(':', ''), now = stamp(new Date(o.now || Date.now()));
    var uid = function (k) { return 'kalpa-' + kit.id.replace(/[^a-z0-9-]/gi, '') + '-' + k + '@kalpa-tracker'; };
    var c = countdown(kit, o.today, state.target), L = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Kalpa Labs//Study tracker//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
      'BEGIN:VEVENT', 'UID:' + uid('daily'), 'DTSTAMP:' + now, 'DTSTART:' + ds + 'T' + hm + '00', 'DURATION:PT30M',
      'RRULE:FREQ=DAILY' + (c && c.days > 0 ? ';UNTIL=' + c.date.replace(/-/g, '') + 'T235959' : ''),
      'SUMMARY:' + icsText(o.title), 'DESCRIPTION:' + icsText(o.body),
      'BEGIN:VALARM', 'ACTION:DISPLAY', 'TRIGGER:PT0M', 'DESCRIPTION:' + icsText(o.title), 'END:VALARM', 'END:VEVENT'];
    if (c) {
      L.push('BEGIN:VEVENT', 'UID:' + uid('exam-' + c.date), 'DTSTAMP:' + now, 'DTSTART;VALUE=DATE:' + c.date.replace(/-/g, ''),
        'DTEND;VALUE=DATE:' + addDays(c.date, 1).replace(/-/g, ''), 'SUMMARY:' + icsText(o.examTitle), 'TRANSP:TRANSPARENT',
        'BEGIN:VALARM', 'ACTION:DISPLAY', 'TRIGGER:-P1D', 'DESCRIPTION:' + icsText(o.examTitle), 'END:VALARM', 'END:VEVENT');
    }
    L.push('END:VCALENDAR');
    return { ok: true, text: L.map(fold).join('\r\n') + '\r\n' };
  }

  var KT = { MISTAKE_GAPS: MISTAKE_GAPS, MAX_MISTAKES: MAX_MISTAKES, checkMistake: checkMistake, addMistake: addMistake, mistakesDue: mistakesDue, mistakeCauses: mistakeCauses, retryMistake: retryMistake, mistakeCount: mistakeCount, weakestPaper: weakestPaper, STATUS: STATUS, REV_PER_DAY: REV_PER_DAY, MAX_IMPORT: MAX_IMPORT, iso: iso, isIso: isIso, addDays: addDays, daysBetween: daysBetween, fresh: fresh,
    topicState: topicState, countdown: countdown, perDay: perDay, plan: plan, study: study, moveOld: moveOld, checkPaper: checkPaper, scoreTest: scoreTest, checkLive: checkLive, liveNews: liveNews, dayRoles: dayRoles, checkSkip: checkSkip, scope: scope, revCap: revCap, isOpen: isOpen, DEPTH_MAX: DEPTH_MAX, revisionsDue: revisionsDue, today: today, learn: learn, revise: revise,
    undo: undo, setStatus: setStatus, streak: streak, subjects: subjects, mockRows: mockRows, checkMock: checkMock,
    importState: importState, exportState: exportState,
    TIMER_MIN: TIMER_MIN, timerLeft: timerLeft, logMinutes: logMinutes, stopTimer: stopTimer,
    nextMonday: nextMonday, firstOfNextMonth: firstOfNextMonth, startChoices: startChoices, checkBegin: checkBegin, startDay: startDay, setupSteps: setupSteps,
    LOADS: LOADS, MAX_PER_DAY: MAX_PER_DAY, loadBase: loadBase, checkTarget: checkTarget, startWhere: startWhere, reminderIcs: reminderIcs, fold: fold };
  if (typeof module === 'object' && module.exports) module.exports = KT; else root.KT = KT;
})(this);
