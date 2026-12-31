// node --test 03-kits/tracker-app/tests/  (scheduling, streak, mock checks, backup import with hostile input)
const test = require('node:test');
const assert = require('node:assert/strict');
const KT = require('../web/core.js');

const kit = {
  id: 'demo-exam', lang: 'en', plan: { perDay: 2, revision: [1, 3, 7, 21] },
  subjects: ['Maths', 'తెలుగు 📚'],
  topics: Array.from({ length: 10 }, (_, i) => ({ id: 't' + i, n: i + 1, sub: i < 6 ? 0 : 1, en: 'Topic ' + i })),
  dates: [{ exam: true, date: '2027-02-06', event: 'Exam' }],
};
const S = (day = '2026-12-01') => KT.fresh(kit, day);

test('dates: iso helpers reject impossible dates', () => {
  assert.equal(KT.addDays('2026-12-31', 1), '2027-01-01');
  assert.equal(KT.addDays('2028-02-28', 1), '2028-02-29');
  assert.equal(KT.isIso('2026-02-30'), false);
  assert.equal(KT.isIso('2026-1-1'), false);
  assert.equal(KT.isIso(20261201), false);
});

test('today: a new student gets the first topics in syllabus order', () => {
  const t = KT.today(kit, S(), '2026-12-01');
  assert.deepEqual(t.tasks.map(x => x.topic.id), ['t0', 't1']);
  assert.equal(t.left, 2);
});

test('today: ticked topics stay on the list as done and are not replaced', () => {
  const s = S(); KT.learn(s, 't0', '2026-12-01');
  const t = KT.today(kit, s, '2026-12-01');
  assert.deepEqual(t.tasks.map(x => [x.topic.id, x.done]), [['t0', true], ['t1', false]]);
});

test('revisions fall due at 1, 3, 7 and 21 days after first study, then the topic is confident', () => {
  const s = S(); KT.learn(s, 't0', '2026-12-01');
  const due = d => KT.revisionsDue(kit, s, d).map(x => x.topic.id);
  assert.deepEqual(due('2026-12-01'), []);
  assert.deepEqual(due('2026-12-02'), ['t0']);
  KT.revise(kit, s, 't0', '2026-12-02');
  assert.deepEqual(due('2026-12-03'), []);
  assert.deepEqual(due('2026-12-04'), ['t0']);
  KT.revise(kit, s, 't0', '2026-12-04');
  assert.deepEqual(due('2026-12-08'), ['t0']);
  KT.revise(kit, s, 't0', '2026-12-08');
  assert.deepEqual(due('2026-12-21'), []);
  assert.deepEqual(due('2026-12-22'), ['t0']);
  KT.revise(kit, s, 't0', '2026-12-22');
  assert.equal(s.topics.t0.s, 3);
  assert.deepEqual(due('2027-06-01'), []);
});

test('a missed revision stays due (late) until done, oldest first', () => {
  const s = S(); KT.learn(s, 't3', '2026-12-01'); KT.learn(s, 't1', '2026-12-03');
  const d = KT.revisionsDue(kit, s, '2026-12-10');
  assert.deepEqual(d.map(x => x.topic.id), ['t3', 't1']);
  assert.equal(d[0].late, 8);
});

test('pace rises when the exam is near (last 14 days kept for mocks), capped at 10', () => {
  assert.equal(KT.perDay(kit, S(), '2026-12-01'), 2);
  assert.equal(KT.perDay(kit, S(), '2027-01-20'), 2);            // 10 left, 17 days: under 28 days the first half (9 days) is for new topics
  assert.equal(KT.perDay(kit, S(), '2027-02-03'), 5);            // 3 days left: 2 study days
  const big = { ...kit, topics: Array.from({ length: 400 }, (_, i) => ({ id: 'x' + i, n: i + 1, sub: 0, en: 'x' })) };
  assert.equal(KT.perDay(big, KT.fresh(big, '2027-01-30'), '2027-01-30'), 10);
});

test('undo removes a mistaken tick', () => {
  const s = S(); KT.learn(s, 't0', '2026-12-01'); KT.undo(s, 't0', 'learn', '2026-12-01');
  assert.equal(s.topics.t0, undefined);
  KT.learn(s, 't1', '2026-12-01'); KT.revise(kit, s, 't1', '2026-12-02'); KT.undo(s, 't1', 'revise', '2026-12-02');
  assert.equal(s.topics.t1.r, 0); assert.equal(s.topics.t1.s, 1);
});

test('countdown: final stretch at 90 days or less; past exams ignored', () => {
  assert.equal(KT.countdown(kit, '2026-11-01').finalStretch, false);
  assert.deepEqual(KT.countdown(kit, '2026-11-08'), { date: '2027-02-06', days: 90, finalStretch: true, own: false, win: false });
  assert.equal(KT.countdown(kit, '2027-02-07'), null);
  assert.equal(KT.countdown({ ...kit, dates: [] }, '2026-11-08'), null);
});

test('streak: counts days in a row, survives until today ends, breaks on a gap', () => {
  const days = ['2026-12-01', '2026-12-02', '2026-12-03'];
  assert.deepEqual(KT.streak(days, '2026-12-03'), { count: 3, doneToday: true });
  assert.deepEqual(KT.streak(days, '2026-12-04'), { count: 3, doneToday: false });
  assert.deepEqual(KT.streak(days, '2026-12-05'), { count: 0, doneToday: false });
  assert.deepEqual(KT.streak([], '2026-12-05'), { count: 0, doneToday: false });
  assert.equal(KT.streak(['2026-12-31', '2027-01-01'], '2027-01-01').count, 2);   // over the new year
  assert.equal(KT.streak(['2026-12-01', '2026-12-01', 'junk'], '2026-12-01').count, 1);
});

test('subject progress counts every status', () => {
  const s = S(); KT.learn(s, 't0', '2026-12-01'); KT.setStatus(s, 't1', 3, '2026-12-01');
  const p = KT.subjects(kit, s)[0];
  assert.deepEqual(p.counts, [4, 1, 0, 1]); assert.equal(p.pct, 33);
  KT.setStatus(s, 't1', 0, '2026-12-01'); assert.equal(KT.subjects(kit, s)[0].started, 1);
});

test('mock check: plain errors, negative marking allowed, emoji and long names trimmed', () => {
  const ok = KT.checkMock({ date: '2026-12-01', name: '  Mock 🔥 ' + 'x'.repeat(500), got: '-3.5', total: '100', tried: '', right: '' }, '2026-12-01');
  assert.equal(ok.ok, true); assert.equal(ok.mock.got, -3.5); assert.equal(ok.mock.name.length, 60); assert.ok(ok.mock.name.startsWith('Mock 🔥'));
  const bad = KT.checkMock({ date: '2026-12-09', got: '120', total: '100', tried: '10', right: '11' }, '2026-12-01');
  assert.deepEqual(bad.errors, { date: 'err_date', got: 'err_got_big', right: 'err_right_big' });
  assert.equal(KT.checkMock({ date: '2026-12-01', got: 'abc', total: '0' }, '2026-12-01').ok, false);
  assert.equal(KT.checkMock({ date: '2026-12-01', got: '1', total: 'Infinity' }, '2026-12-01').ok, false);
  const rows = KT.mockRows([ok.mock, { ...ok.mock, date: '2026-11-01', got: 50, total: 200, tried: 80, right: 60 }]);
  assert.equal(rows[0].score, 25); assert.equal(rows[0].acc, 75); assert.equal(rows[1].acc, null);
});

test('backup: export then import gives the same progress', () => {
  const s = S(); KT.learn(s, 't0', '2026-12-01'); s.mocks.push(KT.checkMock({ date: '2026-12-01', got: 50, total: 100 }, '2026-12-01').mock);
  const r = KT.importState(KT.exportState(s), kit);
  assert.equal(r.ok, true); assert.deepEqual(r.state.topics, s.topics); assert.equal(r.state.mocks.length, 1); assert.deepEqual(r.state.days, s.days);
});

test('backup import rejects hostile files', () => {
  assert.equal(KT.importState('x'.repeat(KT.MAX_IMPORT + 1), kit).error, 'imp_big');
  for (const t of ['', 'not json', '{', '[]', 'null', '42', '"str"', '{"v":1,"exam":"demo-exam"}', '{"v":2}'])
    assert.equal(KT.importState(t, kit).error, 'imp_bad', t);
  assert.equal(KT.importState('{"v":2,"exam":"other-exam"}', kit).error, 'imp_other');
  assert.equal(KT.importState(null, kit).error, 'imp_bad');
});

test('backup import drops what does not belong and keeps the rest', () => {
  const evil = {
    v: 2, exam: 'demo-exam', lang: '<script>', theme: 'neon', start: 'yesterday',
    topics: { t0: { s: 2, d: '2026-12-01', r: 1, rd: '2026-12-02' }, t1: { s: 9 }, nope: { s: 1 }, __proto__: { s: 1 }, constructor: { s: 1 }, t2: 'x', t3: { s: 1, d: '<img>', r: -4 } },
    days: ['2026-12-01', '2026-12-01', 'DROP TABLE', 5, '2026-02-30'],
    mocks: [{ date: '2026-12-01', name: '😀'.repeat(400), got: 10, total: 20 }, { date: 'x', got: 1, total: 1 }, { date: '2026-12-01', got: 5, total: 1 }, 'junk', null,
      { id: '<b>', date: '2026-12-02', got: 1, total: 2, tried: 5, right: 9 }],
  };
  const r = KT.importState(JSON.stringify(evil), kit);
  assert.equal(r.ok, true);
  assert.deepEqual(Object.keys(r.state.topics).sort(), ['t0', 't3']);
  assert.deepEqual(r.state.topics.t3, { s: 1, d: '', r: 0, rd: '' });
  assert.equal(r.state.lang, 'en'); assert.equal(r.state.theme, 'system'); assert.equal(KT.isIso(r.state.start), true);
  assert.deepEqual(r.state.days, ['2026-12-01']);
  assert.equal(r.state.mocks.length, 1); assert.ok(r.state.mocks[0].name.length <= 60);
  assert.equal(Object.prototype.polluted, undefined); assert.equal({}.s, undefined);
  const proto = KT.importState('{"v":2,"exam":"demo-exam","topics":{"__proto__":{"s":1},"t0":{"s":1}},"__proto__":{"polluted":1}}', kit);
  assert.deepEqual(Object.keys(proto.state.topics), ['t0']); assert.equal({}.polluted, undefined);
});

test('backup import caps huge lists', () => {
  const many = { v: 2, exam: 'demo-exam', mocks: Array.from({ length: 5000 }, () => ({ date: '2026-12-01', got: 1, total: 2 })),
    days: Array.from({ length: 9000 }, (_, i) => KT.addDays('2000-01-01', i)) };
  const r = KT.importState(JSON.stringify(many), kit);
  assert.equal(r.state.mocks.length, 500); assert.ok(r.state.days.length <= 3700);
});

test('study timer: 25 minutes logged to the topic and the day, early stop logs whole minutes, streak counts', () => {
  const s = S(); const start = new Date(2026, 11, 3, 9, 0).getTime();
  s.timer = { start, topic: 't2' };
  assert.equal(KT.timerLeft(s, start + 60000), 24 * 60000);
  assert.equal(KT.timerLeft(s, start + 40 * 60000), 0);
  assert.equal(KT.stopTimer(s, start + 40 * 60000), 25);            // left running past the end: still 25, never 40
  assert.deepEqual([s.tm.t2, s.mins['2026-12-03'], s.timer], [25, 25, null]);
  assert.equal(KT.streak(s.days, '2026-12-03').count, 1);
  s.timer = { start, topic: 't2' };
  assert.equal(KT.stopTimer(s, start + 7.9 * 60000), 7);
  assert.equal(s.tm.t2, 32);
  s.timer = { start, topic: '' };
  assert.equal(KT.stopTimer(s, start + 30000), 0);                  // under a minute: nothing logged
  assert.equal(KT.stopTimer(s, start), 0);                          // no timer running
  assert.equal(KT.logMinutes(s, 't2', '2026-12-03', 99999), 1440);
  assert.equal(s.mins['2026-12-03'], 1440);                         // a day never holds more than 24 hours
});

test('backup import keeps timer minutes and drops junk ones', () => {
  const raw = { v: 2, exam: 'demo-exam', tm: { t1: 30, t2: -5, t3: 1.5, nope: 10, __proto__x: 1 }, mins: { '2026-12-01': 50, '2026-13-01': 5, '2026-12-02': 5000 },
    timer: { start: 1764729600000, topic: 'nope' } };
  const r = KT.importState(JSON.stringify(raw), kit);
  assert.deepEqual(r.state.tm, { t1: 30 }); assert.deepEqual(r.state.mins, { '2026-12-01': 50 }); assert.equal(r.state.timer, null);
  const ok = KT.importState(JSON.stringify({ v: 2, exam: 'demo-exam', timer: { start: 1764729600000, topic: 't1' } }), kit);
  assert.deepEqual(ok.state.timer, { start: 1764729600000, topic: 't1' });
});

test('today shows at most 5 revisions; the rest wait for tomorrow, oldest first', () => {
  const s = S();
  for (let i = 0; i < 8; i++) KT.learn(s, 't' + i, KT.addDays('2026-11-20', i));
  const t = KT.today(kit, s, '2026-12-01');
  const rev = t.tasks.filter(x => x.kind === 'revise');
  assert.equal(rev.length, 5); assert.equal(t.later, 3); assert.equal(rev[0].topic.id, 't0');
  rev.forEach(x => KT.revise(kit, s, x.topic.id, '2026-12-01'));
  const t2 = KT.today(kit, s, '2026-12-01');
  assert.equal(t2.tasks.filter(x => x.kind === 'revise' && !x.done).length, 0);   // done for today, no endless list
  assert.equal(KT.today(kit, s, '2026-12-02').tasks.filter(x => x.kind === 'revise' && !x.done).length, 3);
});

// ---------------------------------------------------------------- A368 follow-up (audit 4 Dec 2026)
const big = (n = 90) => ({ ...kit, dates: [], topics: Array.from({ length: n }, (_, i) => ({ id: 'b' + i, n: i + 1, sub: i % 2, en: 'B ' + i })) });

test('my exam date: own date drives the countdown, past or junk dates fall back to the official one', () => {
  assert.deepEqual(KT.countdown(kit, '2026-12-01', '2026-12-31'), { date: '2026-12-31', days: 30, finalStretch: true, own: true, win: false });
  assert.equal(KT.countdown(kit, '2026-12-01', '2026-11-30').date, '2027-02-06');       // past own date: official again
  assert.equal(KT.countdown(kit, '2026-12-01', '<script>').own, false);
  assert.equal(KT.countdown({ ...kit, dates: [] }, '2026-12-01', ''), null);           // no official date, none typed
  assert.equal(KT.countdown({ ...kit, dates: [] }, '2026-12-01', '2027-03-01').days, 90);
  const win = { ...kit, dates: [{ exam: true, date: '2027-02-06', end: '2027-02-21', event: 'Exam day' }] };
  assert.equal(KT.countdown(win, '2027-02-10').days, 11);                               // inside an exam window: counts to its last day
  assert.equal(KT.countdown(win, '2027-02-22'), null);
});

test('my exam date: input check rejects past, impossible, far-off and hostile values', () => {
  assert.equal(KT.checkTarget('', '2026-12-04'), '');
  assert.equal(KT.checkTarget('2026-12-04', '2026-12-04'), '2026-12-04');
  assert.equal(KT.checkTarget('2027-02-06', '2026-12-04'), '2027-02-06');
  for (const v of ['2026-12-03', '2026-02-30', '2035-01-01', '06/02/2027', '<img onerror=x>', 42, {}, '2027-02-06T00:00'])
    assert.equal(KT.checkTarget(v, '2026-12-04'), null, String(v));
});

test('pace: 0, 1 and 90 days left; exam day gives nothing new', () => {
  const k = big(90), s = KT.fresh(k, '2026-12-04');
  s.target = '2026-12-04'; assert.equal(KT.perDay(k, s, '2026-12-04'), 0);             // exam today
  assert.equal(KT.today(k, s, '2026-12-04').tasks.filter(x => x.kind === 'learn').length, 0);
  s.target = '2026-12-05'; assert.equal(KT.perDay(k, s, '2026-12-04'), 10);            // 1 day, 90 left: capped at 10
  s.target = KT.addDays('2026-12-04', 90); assert.equal(KT.perDay(k, s, '2026-12-04'), 2);   // 90 left / 76 days = 2 (load normal)
  s.target = '2026-11-01'; assert.equal(KT.perDay(k, s, '2026-12-04'), 2);             // past date: back to the load, no date
});

test('pace: daily load light / normal / intense, and the deadline wins over a light load', () => {
  const k = big(90), s = KT.fresh(k, '2026-12-04');
  assert.deepEqual(['light', 'normal', 'intense'].map(l => KT.loadBase(k, l)), [1, 2, 4]);
  s.load = 'light'; assert.equal(KT.perDay(k, s, '2026-12-04'), 1);
  s.load = 'intense'; assert.equal(KT.perDay(k, s, '2026-12-04'), 4);
  s.load = 'light'; s.target = KT.addDays('2026-12-04', 44); assert.equal(KT.perDay(k, s, '2026-12-04'), 3);   // 90 / 30 days
  s.load = 'junk'; s.target = ''; assert.equal(KT.perDay(k, s, '2026-12-04'), 2);
});

test('start where you are: fresh vs partly done; done topics are revised, not new, and the streak stays 0', () => {
  const k = big(90), day = '2026-12-04';
  const fresh = KT.fresh(k, day), part = KT.fresh(k, day);
  fresh.target = part.target = KT.addDays(day, 44);                                      // 30 study days
  assert.equal(KT.startWhere(k, part, k.topics.slice(0, 60).map(t => t.id).concat(['nope', '__proto__', 7, null]), day), 60);
  assert.equal(KT.perDay(k, fresh, day), 3);                                             // 90 left / 30
  assert.equal(KT.perDay(k, part, day), 2);                                              // 30 left / 30 = 1, load normal 2
  assert.equal(KT.today(k, part, day).tasks[0].topic.id, 'b60');                         // first new topic is the first not done
  assert.deepEqual(part.days, []); assert.equal(KT.streak(part.days, day).count, 0);
  const p = KT.subjects(k, part); assert.equal(p[0].done + p[1].done, 60);
  assert.equal(KT.revisionsDue(k, part, KT.addDays(day, 3)).length, 60);                  // they come back as revisions
  assert.equal(KT.today(k, part, KT.addDays(day, 3)).tasks.filter(x => x.kind === 'revise').length, 12);   // 2 new a day makes 8 revisions a day; up to 12 are shown
  assert.equal(KT.startWhere(k, part, 'b1', day), 0); assert.equal(KT.startWhere(k, part, null, day), 0);
});

test('progress: learning counts as started, revised and confident as done', () => {
  const s = S(); KT.learn(s, 't0', '2026-12-01'); KT.setStatus(s, 't1', 2, '2026-12-01'); KT.setStatus(s, 't2', 3, '2026-12-01');
  const p = KT.subjects(kit, s)[0];
  assert.equal(p.started, 3); assert.equal(p.done, 2); assert.equal(p.pct, 50); assert.equal(p.pctDone, 33);
});

test('backup keeps exam date, load and reminder time; drops junk ones', () => {
  const s = S(); s.target = '2027-01-10'; s.load = 'intense'; s.remind = '06:30';
  const r = KT.importState(KT.exportState(s), kit).state;
  assert.deepEqual([r.target, r.load, r.remind], ['2027-01-10', 'intense', '06:30']);
  const j = KT.importState(JSON.stringify({ v: 2, exam: 'demo-exam', target: '2027-13-01', load: 'turbo', remind: '25:99<script>' }), kit).state;
  assert.deepEqual([j.target, j.load, j.remind], ['', 'normal', '07:00']);
});

test('reminder .ics: valid calendar with a daily alarm until the exam, the exam day, CRLF and folded lines', () => {
  const s = S(); s.target = '2027-01-10';
  const r = KT.reminderIcs(kit, s, { time: '06:45', today: '2026-12-04', now: Date.UTC(2026, 11, 4, 3, 0, 0),
    title: 'Study: ' + 'తెలుగు పరీక్ష, part; 1\\2 '.repeat(6), body: 'Open the app\nand tick', examTitle: 'Exam day' });
  assert.equal(r.ok, true);
  const txt = r.text;
  assert.ok(txt.startsWith('BEGIN:VCALENDAR\r\nVERSION:2.0\r\n') && txt.endsWith('END:VCALENDAR\r\n'));
  assert.ok(!/[^\r]\n/.test(txt), 'every line ends in CRLF');
  for (const line of txt.split('\r\n')) assert.ok(Buffer.byteLength(line, 'utf8') <= 75, line);
  const un = txt.replace(/\r\n /g, '');                                                   // unfold
  assert.match(un, /DTSTART:20261204T064500\r\n/);
  assert.match(un, /RRULE:FREQ=DAILY;UNTIL=20270110T235959\r\n/);
  assert.match(un, /BEGIN:VALARM\r\nACTION:DISPLAY\r\nTRIGGER:PT0M/);
  assert.match(un, /DTSTART;VALUE=DATE:20270110\r\nDTEND;VALUE=DATE:20270111/);
  assert.match(un, /DTSTAMP:20261204T030000Z/);
  assert.match(un, /SUMMARY:Study: తెలుగు పరీక్ష\\, part\\; 1\\\\2/);                       // , ; \ escaped
  assert.match(un, /DESCRIPTION:Open the app\\nand tick/);
  assert.equal((un.match(/BEGIN:VEVENT/g) || []).length, 2);
  assert.equal((un.match(/BEGIN:VALARM/g) || []).length, (un.match(/END:VALARM/g) || []).length);
});

test('reminder .ics: no exam date gives one open-ended daily event; bad time is refused', () => {
  const k = { ...kit, dates: [] }, s = KT.fresh(k, '2026-12-04');
  const r = KT.reminderIcs(k, s, { time: '21:00', today: '2026-12-04', title: 'Study', body: '', examTitle: 'Exam' });
  assert.match(r.text, /RRULE:FREQ=DAILY\r\n/); assert.equal((r.text.match(/BEGIN:VEVENT/g) || []).length, 1);
  for (const time of ['24:00', '7:00', '07:60', '', '07:00\r\nBEGIN:VEVENT', null])
    assert.equal(KT.reminderIcs(k, s, { time, today: '2026-12-04', title: 'x', body: '', examTitle: 'x' }).ok, false, String(time));
  assert.equal(KT.reminderIcs(k, s, { time: '07:00', today: 'today', title: 'x' }).ok, false);
  assert.equal(KT.reminderIcs(k, s, null).ok, false);
});

// ---------- kit v3: mistake notebook (retry after 1, 3, 7 days) and mock target ----------
test('mistakes: a new mistake is due tomorrow; three right answers in a row master it', () => {
  const s = S();
  const c = KT.checkMistake({ q: '  Year of the   Mulki agitation? ', a: '1952', tid: 't1' }, kit);
  assert.equal(c.ok, true); assert.equal(c.mistake.q, 'Year of the Mulki agitation?');
  KT.addMistake(s, c.mistake, '2026-12-01');
  assert.equal(KT.mistakesDue(s, '2026-12-01').length, 0);
  assert.equal(KT.mistakesDue(s, '2026-12-02').length, 1);
  const id = s.mistakes[0].id;
  KT.retryMistake(s, id, true, '2026-12-02'); assert.equal(s.mistakes[0].due, '2026-12-05');   // +3
  KT.retryMistake(s, id, true, '2026-12-05'); assert.equal(s.mistakes[0].due, '2026-12-12');   // +7
  KT.retryMistake(s, id, true, '2026-12-12'); assert.equal(s.mistakes[0].due, ''); assert.equal(s.mistakes[0].step, 3);
  assert.equal(KT.mistakesDue(s, '2027-01-01').length, 0);
  assert.deepEqual(KT.mistakeCount(s), { open: 0, mastered: 1 });
});

test('mistakes: a wrong retry starts again tomorrow; late retries stay due', () => {
  const s = S(); KT.addMistake(s, KT.checkMistake({ q: 'Q', a: 'A', tid: '' }, kit).mistake, '2026-12-01');
  const id = s.mistakes[0].id;
  KT.retryMistake(s, id, true, '2026-12-02');
  assert.equal(KT.mistakesDue(s, '2026-12-20').length, 1);                       // late is still due
  KT.retryMistake(s, id, false, '2026-12-20');
  assert.equal(s.mistakes[0].step, 0); assert.equal(s.mistakes[0].due, '2026-12-21');
  assert.ok(s.days.includes('2026-12-20'));                                       // a retry is study: it counts for the streak
});

test('mistakes: empty, too long and unknown-topic input is refused or cleaned', () => {
  assert.equal(KT.checkMistake({ q: '   ', a: 'x', tid: '' }, kit).errors.q, 'err_need');
  assert.equal(KT.checkMistake({ q: 'x', a: '', tid: '' }, kit).errors.a, 'err_need');
  const long = KT.checkMistake({ q: 'క'.repeat(900), a: '<img onerror=1>', tid: 'nope' }, kit).mistake;
  assert.equal(long.q.length, 300); assert.equal(long.tid, ''); assert.equal(long.a, '<img onerror=1>');   // kept as text; the app prints text only
});

test('backup: mistakes survive export/import; hostile ones are dropped', () => {
  const s = S(); KT.addMistake(s, KT.checkMistake({ q: 'Q1', a: 'A1', tid: 't2' }, kit).mistake, '2026-12-01');
  const raw = JSON.parse(KT.exportState(s));
  raw.mistakes.push({ id: '../x', q: 5, a: [], step: 99, due: 'tomorrow' }, null, { id: 'ok1', q: 'Q2', a: 'A2', tid: 'zzz', step: 2, due: '2026-12-09', d: '2026-12-01' });
  const r = KT.importState(JSON.stringify(raw), kit);
  assert.equal(r.ok, true); assert.equal(r.state.mistakes.length, 2);
  assert.equal(r.state.mistakes[1].tid, ''); assert.equal(r.state.mistakes[1].step, 2);
  const many = JSON.parse(KT.exportState(s)); many.mistakes = Array.from({ length: 5000 }, (_, i) => ({ id: 'a' + i, q: 'q', a: 'a', tid: '', step: 0, due: '2026-12-02', d: '2026-12-01' }));
  assert.equal(KT.importState(JSON.stringify(many), kit).state.mistakes.length, KT.MAX_MISTAKES);
});

test('mistakes: the reason is kept when valid, dropped when not, and the most common one shows after 3', () => {
  const s = S(), add = (c) => KT.addMistake(s, KT.checkMistake({ q: 'Q', a: 'A', tid: '', c }, kit).mistake, '2026-12-01');
  add('2'); add(2); assert.equal(KT.mistakeCauses(s).top, 0);                    // 2 tagged: too few to call a pattern
  add(9); add('<script>'); add(undefined);
  assert.deepEqual(s.mistakes.map((m) => m.c), [2, 2, 0, 0, 0]);
  add(4); const r = KT.mistakeCauses(s); assert.equal(r.top, 2); assert.equal(r.tagged, 3); assert.equal(r.n[2], 2);
  const raw = JSON.parse(KT.exportState(s)); raw.mistakes[0].c = 'x'; raw.mistakes[5].c = 4;
  const back = KT.importState(JSON.stringify(raw), kit).state.mistakes;
  assert.equal(back[0].c, 0); assert.equal(back[1].c, 2); assert.equal(back[5].c, 4);
});

test('mocks: paper is kept when valid; weakest paper needs scores in 2+ papers', () => {
  const k2 = Object.assign({}, kit, { papers: [{ en: 'Paper I' }, { en: 'Paper II' }], target: 63 });
  const m = (p, got) => KT.checkMock({ date: '2026-12-01', name: '', got, total: 150, tried: null, right: null, paper: p }, '2026-12-01', k2).mock;
  assert.equal(m('1', 90).p, 1); assert.equal(m('9', 90).p, -1); assert.equal(m('', 90).p, -1);
  assert.equal(KT.weakestPaper(k2, [m('0', 120)]), null);
  const w = KT.weakestPaper(k2, [m('0', 120), m('1', 75), m('1', 81), m('', 30)]);
  assert.equal(w.p, 1); assert.equal(w.avg, 52);
  const old = JSON.parse(KT.exportState(Object.assign(S(), { mocks: [m('1', 90)] })));
  assert.equal(KT.importState(JSON.stringify(old), k2).state.mocks[0].p, 1);
});

// ---------- plan v2: a plan that fits the exam date and gives a topic more than one day when there is time ----------
test('plan: no date keeps the load pace and gives a finish date for the first round', () => {
  const k = big(90), s = KT.fresh(k, '2026-12-04'), p = KT.plan(k, s, '2026-12-04');
  assert.deepEqual([p.left, p.perDay, p.depth, p.tight, p.unfit, p.days], [90, 2, 1, false, 0, null]);
  assert.equal(p.finish, KT.addDays('2026-12-04', 44));                 // 90 topics, 2 a day: day 45
  s.load = 'intense'; assert.equal(KT.plan(k, s, '2026-12-04').finish, KT.addDays('2026-12-04', 22));
});

test('plan: time to spare gives each topic several days (never more than 5), still inside the days left', () => {
  const k = big(10), s = KT.fresh(k, '2026-12-04');
  s.target = KT.addDays('2026-12-04', 44);                               // 30 study days, 2 sittings a day, 10 topics: 6 each, capped at 5
  let p = KT.plan(k, s, '2026-12-04');
  assert.deepEqual([p.perDay, p.depth, p.tight, p.unfit], [2, 5, false, 0]);
  assert.equal(p.finish, KT.addDays('2026-12-04', 24));                 // 50 sittings, 2 a day
  s.target = KT.addDays('2026-12-04', 14 + 15); p = KT.plan(k, s, '2026-12-04');   // 15 study days: 30 sittings / 10 topics = 3 days each
  assert.equal(p.depth, 3); assert.ok(p.finish <= KT.addDays('2026-12-04', 14));
  s.load = 'light'; assert.equal(KT.plan(k, s, '2026-12-04').depth, 1);  // 15 sittings for 10 topics: one day each
});

test('plan: too little time raises the pace, and says how many topics cannot fit even at 10 a day', () => {
  const k = big(90), s = KT.fresh(k, '2026-12-04');
  s.target = KT.addDays('2026-12-04', 44); let p = KT.plan(k, s, '2026-12-04');    // 90 topics / 30 days = 3 a day, load says 2
  assert.deepEqual([p.perDay, p.depth, p.tight, p.unfit], [3, 1, true, 0]);
  s.target = KT.addDays('2026-12-04', 14 + 5); p = KT.plan(k, s, '2026-12-04');    // 19 days: 10 study days, 9 a day
  assert.deepEqual([p.perDay, p.tight, p.unfit, p.finish], [9, true, 0, KT.addDays('2026-12-04', 9)]);
  s.target = KT.addDays('2026-12-04', 15); p = KT.plan(k, s, '2026-12-04');        // day 15 is not a one-day cram: 8 study days
  assert.deepEqual([KT.plan(big(11), s, '2026-12-04').perDay, p.perDay], [2, 10]);
  s.target = KT.addDays('2026-12-04', 3); p = KT.plan(k, s, '2026-12-04');         // 3 days to the exam: 30 fit, 60 cannot
  assert.deepEqual([p.perDay, p.tight, p.unfit, p.finish], [10, true, 60, '']);       // no finish date is promised
  s.target = '2026-12-04'; p = KT.plan(k, s, '2026-12-04');                          // exam day: nothing new, no finish date
  assert.deepEqual([p.perDay, p.finish], [0, '']);
});

test('study: a topic with 3 days is ticked on 3 days, then counts as studied and revisions start', () => {
  const k = big(10), s = KT.fresh(k, '2026-12-04'), d0 = '2026-12-04';
  s.target = KT.addDays(d0, 29);                                          // depth 3
  let t = KT.today(k, s, d0);
  assert.deepEqual(t.tasks.map(x => [x.topic.id, x.kind, x.done, x.sit, x.of]), [['b0', 'learn', false, 1, 3], ['b1', 'learn', false, 1, 3]]);
  KT.study(k, s, 'b0', d0);
  assert.deepEqual(s.topics.b0, { s: 1, d: '', r: 0, rd: '', k: 1, q: 3, kd: d0 });
  t = KT.today(k, s, d0);                                                 // done for today, not replaced by a new topic
  assert.deepEqual(t.tasks.map(x => [x.topic.id, x.done, x.sit, x.of]), [['b0', true, 1, 3], ['b1', false, 1, 3]]);
  assert.deepEqual(s.days, [d0]);
  const d1 = KT.addDays(d0, 1); t = KT.today(k, s, d1);                   // next day: day 2 of 3 comes first, plus one more topic
  assert.deepEqual(t.tasks.map(x => [x.topic.id, x.done, x.sit, x.of]), [['b0', false, 2, 3], ['b1', false, 1, 2]]);   // one sitting was skipped yesterday: topics not yet started now get 2 days
  assert.equal(KT.revisionsDue(k, s, KT.addDays(d0, 9)).length, 0);       // no revision while the topic is still open
  KT.study(k, s, 'b0', d1); KT.study(k, s, 'b0', KT.addDays(d0, 2));
  assert.deepEqual(s.topics.b0, { s: 1, d: KT.addDays(d0, 2), r: 0, rd: '', k: 3, q: 3 });
  assert.deepEqual(KT.revisionsDue(k, s, KT.addDays(d0, 3)).map(x => x.topic.id), ['b0']);
  assert.equal(KT.subjects(k, s)[0].started, 1);
});

test('study: a skipped week keeps the open topic; a date moved close closes it at the next sitting', () => {
  const k = big(10), s = KT.fresh(k, '2026-12-04'), d0 = '2026-12-04';
  s.target = KT.addDays(d0, 29); KT.study(k, s, 'b0', d0);               // started with 3 days
  const late = KT.addDays(d0, 8); let t = KT.today(k, s, late);          // a week away: the open topic is still there, day 2 of 3
  assert.deepEqual([t.tasks[0].topic.id, t.tasks[0].sit, t.tasks[0].of, t.tasks[0].done], ['b0', 2, 3, false]);
  s.target = KT.addDays(d0, 6);                                           // date moved close: 3 study days for 9 new topics + the open one
  const p = KT.plan(k, s, d0);
  assert.deepEqual([p.left, p.depth, p.perDay, p.tight], [10, 1, 4, true]);   // no time for extra days: the open topic needs 1 more sitting
  t = KT.today(k, s, KT.addDays(d0, 1));
  assert.deepEqual([t.tasks[0].topic.id, t.tasks[0].sit, t.tasks[0].of], ['b0', 2, 2]);
  s.target = ''; assert.equal(KT.today(k, s, late).tasks[0].of, 3);       // date removed: the open topic keeps its 3 days
  s.target = KT.addDays(d0, 6); KT.study(k, s, 'b0', KT.addDays(d0, 1));
  assert.equal(s.topics.b0.d, KT.addDays(d0, 1));                         // closed by that sitting, revisions start
  KT.study(k, s, 'b1', d0); s.target = KT.addDays(d0, 29); KT.study(k, s, 'b2', d0);
  KT.learn(s, 'b2', late);                                                // "finished early" button
  assert.deepEqual(s.topics.b2, { s: 1, d: late, r: 0, rd: '' });
  assert.equal(KT.today(k, s, late).finished, false);
});

test('study: undo takes back exactly one day, on a middle day and on the last day', () => {
  const k = big(10), s = KT.fresh(k, '2026-12-04'), d0 = '2026-12-04', d1 = '2026-12-05';
  s.target = KT.addDays(d0, 24);                                          // depth 2
  KT.study(k, s, 'b0', d0); KT.undo(s, 'b0', 'learn', d0);
  assert.equal(s.topics.b0, undefined);                                   // first day undone: back to not started
  KT.study(k, s, 'b0', d0); KT.study(k, s, 'b0', d1);
  assert.equal(s.topics.b0.d, d1);
  KT.undo(s, 'b0', 'learn', d1);                                          // last day undone: open again at day 1 of 2
  assert.deepEqual(s.topics.b0, { s: 1, d: '', r: 0, rd: '', k: 1, q: 2, kd: '' });
  assert.deepEqual(KT.today(k, s, d1).tasks[0].sit, 2);
  KT.undo(s, 'b0', 'learn', d1);                                          // nothing done today any more: undo changes nothing
  assert.equal(s.topics.b0.k, 1);
});

test('today: finished only when no topic is new or still open', () => {
  const k = big(2), s = KT.fresh(k, '2026-12-04'), d0 = '2026-12-04';
  s.target = KT.addDays(d0, 24); KT.study(k, s, 'b0', d0); KT.study(k, s, 'b1', d0);
  assert.equal(KT.today(k, s, d0).finished, false);                       // both open at day 1 of 5
  assert.equal(KT.today(k, s, d0).left, 0);
  assert.equal(KT.plan(k, s, d0).left, 2);
});

test('backup: open topics survive export and import; hostile values for the new fields are dropped', () => {
  const k = big(10), s = KT.fresh(k, '2026-12-04'); s.welcomed = true;
  s.target = KT.addDays('2026-12-04', 29); KT.study(k, s, 'b0', '2026-12-04');
  const back = KT.importState(KT.exportState(s), k);
  assert.deepEqual(back.state.topics.b0, s.topics.b0);
  const bad = JSON.parse(KT.exportState(s));
  bad.topics.b0 = { s: 1, d: '', r: 0, rd: '', k: 1e9, q: '<img src=x onerror=1>', kd: 'tomorrow', evil: { a: 1 } };
  bad.topics.b1 = { s: 1, d: '', r: 0, rd: '', k: 7, q: 3, kd: '2026-12-04' };       // more days done than planned
  bad.topics.b2 = { s: 1, d: '2026-12-04', r: 0, rd: '', k: -1, q: 99, kd: '2026-13-40' };
  const r = KT.importState(JSON.stringify(bad), k);
  assert.deepEqual(r.state.topics.b0, { s: 1, d: '', r: 0, rd: '' });
  assert.deepEqual(r.state.topics.b1, { s: 1, d: '', r: 0, rd: '' });
  assert.deepEqual(r.state.topics.b2, { s: 1, d: '2026-12-04', r: 0, rd: '' });
  assert.doesNotThrow(() => KT.today(k, r.state, '2026-12-05'));
});

test('revisions: a student who does every task never falls behind at light, normal or intense load', () => {
  for (const load of ['light', 'normal', 'intense']) {
    const k = big(106), s = KT.fresh(k, '2026-12-01'); s.load = load;
    let waiting = 0, late = 0;
    for (let i = 0; i < 150; i++) {
      const d = KT.addDays('2026-12-01', i), t = KT.today(k, s, d);
      waiting = Math.max(waiting, t.later);
      t.tasks.forEach(x => { late = Math.max(late, x.late || 0); if (x.kind === 'learn') KT.study(k, s, x.topic.id, d); else KT.revise(k, s, x.topic.id, d); });
    }
    assert.deepEqual([load, waiting, late], [load, 0, 0]);
    assert.equal(k.topics.filter(x => KT.topicState(s, x.id).s === 3).length, 106);      // every topic revised 4 times
  }
  const k = big(400), s = KT.fresh(k, '2026-12-01'); s.target = KT.addDays('2026-12-01', 54);   // 10 a day: 40 revisions a day cannot be shown
  const p = KT.plan(k, s, '2026-12-01');
  assert.deepEqual([p.perDay, p.revs, p.revLate, KT.revCap(k, p)], [10, 40, true, 20]);
  assert.deepEqual([KT.plan(big(90), KT.fresh(big(90), '2026-12-01'), '2026-12-01').revs, KT.revCap(big(90), KT.plan(big(90), KT.fresh(big(90), '2026-12-01'), '2026-12-01'))], [8, 12]);
});

test('my papers: an unticked paper leaves the plan, today and progress; nothing is deleted; junk is refused', () => {
  const k = { ...big(12), papers: [{ en: 'Common' }, { en: 'Maths' }, { en: 'Biology' }],
    subjects: [{ en: 'GK', p: 0 }, { en: 'Maths content', p: 1 }, { en: 'Bio content', p: 2 }] };
  k.topics = k.topics.map((t, i) => ({ ...t, sub: i % 3 }));
  const s = KT.fresh(k, '2026-12-04');
  assert.deepEqual(s.skip, []); assert.equal(KT.scope(k, s.skip), k);                       // nothing unticked: the kit itself
  KT.learn(s, 'b2', '2026-12-04');                                                           // a Biology topic studied before unticking
  s.skip = KT.checkSkip([2], k); assert.deepEqual(s.skip, [2]);
  const mine = KT.scope(k, s.skip);
  assert.deepEqual(mine.topics.map(t => t.id), ['b0', 'b1', 'b3', 'b4', 'b6', 'b7', 'b9', 'b10']);
  assert.equal(k.topics.length, 12); assert.equal(KT.plan(mine, s, '2026-12-04').left, 8);
  assert.equal(KT.revisionsDue(mine, s, '2026-12-05').length, 0);                            // its revisions stop coming
  assert.equal(s.topics.b2.d, '2026-12-04');                                                 // but the record stays
  assert.equal(KT.revisionsDue(KT.scope(k, []), s, '2026-12-05').length, 1);                 // tick the paper again: it is back
  assert.deepEqual(KT.subjects(mine, s).map(x => x.total), [4, 4, 0]);
  for (const bad of [[0, 1, 2], [7], [-1], ['1'], [1.5], 'x', null, { 0: 1 }, [2, 2, 2]])
    assert.deepEqual(KT.checkSkip(bad, k), Array.isArray(bad) && bad[0] === 2 ? [2] : [], JSON.stringify(bad));   // never every paper, never unknown ones
  assert.deepEqual(KT.checkSkip([1], big(5)), []);                                           // a kit without papers has nothing to untick
  assert.deepEqual(KT.scope(k, [], KT.checkSkip([1], k, true)).topics.map(t => t.id), ['b0', 'b2', 'b3', 'b5', 'b6', 'b8', 'b9', 'b11']);   // one section left out
  assert.deepEqual(KT.scope(k, [2], [1]).topics.length, 4); assert.equal(KT.scope(k, [1, 2], [0]), k);   // a choice that leaves nothing is ignored
  assert.deepEqual(KT.checkSkip([0, 1, 2], k, true), []); assert.deepEqual(KT.checkSkip([5, 'x'], k, true), []);
  s.skipSub = [1];
  const exp = JSON.parse(KT.exportState(s)); assert.deepEqual(exp.skip, [2]);
  assert.deepEqual(KT.importState(JSON.stringify(exp), k).state.skip, [2]);
  assert.deepEqual(KT.importState(JSON.stringify(exp), k).state.skipSub, [1]);
  exp.skip = [0, 1, 2, '<script>']; exp.skipSub = { evil: 1 }; assert.deepEqual(KT.importState(JSON.stringify(exp), k).state.skip, []);
  assert.deepEqual(KT.importState(JSON.stringify(exp), k).state.skipSub, []);
});

test('day roles: every day with a topic has a job, in the same order, for 1 to 5 days and for junk', () => {
  assert.deepEqual(KT.dayRoles(1), ['one']);
  assert.deepEqual(KT.dayRoles(2), ['try', 'solve']);
  assert.deepEqual(KT.dayRoles(3), ['try', 'aloud', 'solve']);
  assert.deepEqual(KT.dayRoles(4), ['try', 'aloud', 'solve', 'fix']);
  assert.deepEqual(KT.dayRoles(5), ['try', 'aloud', 'solve', 'fix', 'timed']);
  for (const bad of [0, -3, 99, 2.5, '3', null, undefined, {}]) assert.equal(KT.dayRoles(bad).length, bad === 99 ? 5 : 1, String(bad));
});

test('plan: extra days per topic never push the first round into the last 14 days', () => {
  for (const [n, days, load] of [[120, 100, 'normal'], [593, 400, 'normal'], [60, 200, 'light'], [106, 300, 'intense']]) {
    const k = big(n), s = KT.fresh(k, '2026-12-05'); s.load = load; s.target = KT.addDays('2026-12-05', days);
    let first = 0;
    for (let i = 0; i < days && !first; i++) {
      const d = KT.addDays('2026-12-05', i);
      KT.today(k, s, d).tasks.forEach(x => { if (x.kind === 'learn') KT.study(k, s, x.topic.id, d); else KT.revise(k, s, x.topic.id, d); });
      if (KT.plan(k, s, d).left === 0) first = i + 1;
    }
    assert.ok(first > 0 && first <= days - 14, `${n} topics, ${days} days, ${load}: first round ended on day ${first}`);
  }
});

test('a chaotic year: skipped days, undo, changed dates, loads, papers and backups never break the plan', () => {
  const k = { ...big(90), papers: [{ en: 'P1' }, { en: 'P2' }, { en: 'P3' }], subjects: [{ en: 'A', p: 0 }, { en: 'B', p: 1 }, { en: 'C', p: 2 }] };
  k.topics = k.topics.map((t, i) => ({ ...t, sub: i % 3 }));
  for (let seed = 1; seed <= 6; seed++) {
    let x = seed * 7919; const r = () => (x = (x * 1664525 + 1013904223) % 4294967296) / 4294967296;
    let s = KT.fresh(k, '2026-12-05'); s.welcomed = true;
    for (let i = 0; i < 200; i++) {
      const d = KT.addDays('2026-12-05', i), mine = KT.scope(k, s.skip, s.skipSub), t = KT.today(mine, s, d), p = KT.plan(mine, s, d);
      const ids = t.tasks.map(q => q.topic.id);
      assert.equal(new Set(ids).size, ids.length, `seed ${seed} day ${i}: a topic appears twice`);
      assert.ok(t.later >= 0 && p.left >= 0 && p.unfit >= 0 && p.depth >= 1 && p.depth <= 5 && p.perDay >= 0 && p.perDay <= 10, `seed ${seed} day ${i}: ${JSON.stringify(p)}`);
      assert.ok(!p.finish || p.finish >= d); assert.ok(t.tasks.every(q => q.kind !== 'learn' || q.done || (q.sit >= 1 && q.sit <= q.of)));
      for (const q of t.tasks) {
        if (q.done || r() < 0.3) continue;
        if (q.kind === 'learn') KT.study(mine, s, q.topic.id, d); else KT.revise(k, s, q.topic.id, d);
        if (r() < 0.1) KT.undo(s, q.topic.id, q.kind, d);
      }
      if (r() < 0.06) s.load = ['light', 'normal', 'intense'][Math.floor(r() * 3)];
      if (r() < 0.05) s.target = r() < 0.3 ? '' : KT.addDays(d, Math.floor(r() * 120));
      if (r() < 0.04) s.skip = KT.checkSkip([Math.floor(r() * 3)], k);
      if (r() < 0.03) KT.setStatus(s, k.topics[Math.floor(r() * 90)].id, Math.floor(r() * 4), d);
      if (r() < 0.05) { const back = KT.importState(KT.exportState(s), k); assert.ok(back.state, 'backup loads'); s = back.state; }
    }
  }
});

// ---------- live updates: new official dates reach a student who already has the app ----------
test('live: a good update is accepted; anything odd from the network is refused whole', () => {
  const good = { v: 1, id: 'demo-exam', rev: 'abc123def0', trev: '0123456789', checked: '2026-12-06',
    dates: [{ date: '2027-03-14', event: 'Exam day', event_te: 'పరీక్ష రోజు', source: 'https://tgpsc.gov.in/n', exam: true, end: '2027-03-15' }] };
  const ok = KT.checkLive(good, kit);
  assert.deepEqual(ok, { rev: 'abc123def0', trev: '0123456789', checked: '2026-12-06', dates: [{ date: '2027-03-14', event: 'Exam day', event_te: 'పరీక్ష రోజు', source: 'https://tgpsc.gov.in/n', exam: true, end: '2027-03-15' }] });
  const bad = [null, 'x', [], { ...good, v: 2 }, { ...good, id: 'other' }, { ...good, rev: '<script>' }, { ...good, checked: 'today' }, { ...good, dates: 'none' },
    { ...good, dates: Array(60).fill(good.dates[0]) }, { ...good, dates: [{ ...good.dates[0], source: 'javascript:alert(1)' }] }, { ...good, dates: [{ ...good.dates[0], source: 'http://tgpsc.gov.in' }] },
    { ...good, dates: [{ ...good.dates[0], date: '2027-13-40' }] }, { ...good, dates: [{ ...good.dates[0], event: 'x'.repeat(400) }] }, { ...good, dates: [{ ...good.dates[0], exam: 'yes' }] },
    { ...good, dates: [{ ...good.dates[0], end: '2027-03-01' }] }, { ...good, dates: [{ ...good.dates[0], event: { toString() { return 'x'; } } }] }];
  bad.forEach((b, i) => assert.equal(KT.checkLive(b, kit), null, 'bad case ' + i));
  const extra = KT.checkLive({ ...good, evil: '<img>', dates: [{ ...good.dates[0], onclick: 'x' }] }, kit);     // unknown keys are dropped, not kept
  assert.deepEqual(Object.keys(extra).sort(), ['checked', 'dates', 'rev', 'trev']); assert.equal(extra.dates[0].onclick, undefined);
});

test('live: what is new for the student, and nothing when the app is already up to date', () => {
  const k = { ...kit, rev: 'aaaaaaaaaa', trev: 'bbbbbbbbbb' };
  const same = { rev: 'aaaaaaaaaa', trev: 'bbbbbbbbbb', checked: '2026-12-06', dates: k.dates };
  assert.equal(KT.liveNews(k, same), null);
  const added = { rev: 'cccccccccc', trev: 'bbbbbbbbbb', checked: '2026-12-06', dates: k.dates.concat([{ date: '2027-01-05', event: 'Admit card', source: 'https://x.gov.in/a', exam: false }]) };
  assert.deepEqual(KT.liveNews(k, added), { rev: 'cccccccccc', added: [{ date: '2027-01-05', event: 'Admit card', source: 'https://x.gov.in/a', exam: false }], gone: 0, build: false });
  const moved = { rev: 'dddddddddd', trev: 'eeeeeeeeee', checked: '2026-12-06', dates: [{ date: '2027-03-01', event: 'Exam day', source: 'https://x.gov.in/a', exam: true }] };
  const n = KT.liveNews(k, moved);
  assert.deepEqual([n.added.length, n.gone, n.build], [1, k.dates.length, true]);     // old rows gone, a new one, and the syllabus list changed too
});

test('a line broken into sub-topics keeps saved work: the old record moves to every sub-topic', () => {
  const kit = { id: 'x', topics: [{ id: 'tn1', sub: 0 }, { id: 'tn2', sub: 0 }, { id: 'tk', sub: 0 }], subjects: [{ en: 'S' }], plan: { revision: [] }, dates: [], papers: [], moved: { told: ['tn1', 'tn2'] } };
  const saved = { v: 2, exam: 'x', start: '2026-12-01', topics: { told: { s: 2, d: '2026-12-02', r: 1, rd: '2026-12-03' }, tk: { s: 1, d: '', r: 0, rd: '' } } };
  const r = KT.importState(JSON.stringify(saved), kit);
  assert.ok(r.ok);
  assert.deepStrictEqual(r.state.topics.tn1, saved.topics.told); assert.deepStrictEqual(r.state.topics.tn2, saved.topics.told);
  assert.strictEqual(r.state.topics.told, undefined); assert.deepStrictEqual(r.state.topics.tk, saved.topics.tk);
  const own = { v: 2, exam: 'x', start: '2026-12-01', topics: { told: { s: 2, d: '2026-12-02', r: 0, rd: '' }, tn1: { s: 1, d: '', r: 0, rd: '' } } };
  const r2 = KT.importState(JSON.stringify(own), kit);   // a sub-topic with its own record keeps it
  assert.strictEqual(r2.state.topics.tn1.s, 1); assert.strictEqual(r2.state.topics.tn2.s, 2);
  const bad = Object.assign({}, kit, { moved: { told: 'tn1' } });   // a broken map is ignored, never a crash
  assert.ok(KT.importState(JSON.stringify(saved), bad).ok);
});

test('practice paper: a good paper is kept, any bad part refuses the whole file, scoring has no minus marks', () => {
  const paper = require('../../exam-kits/mocks/tgpsc-group-4-paper2-1.json');
  const kit4 = { id: 'tgpsc-group-4' };
  const p = KT.checkPaper(paper, kit4);
  assert.ok(p); assert.strictEqual(p.questions.length, 150); assert.strictEqual(p.minutes, 150);
  assert.strictEqual(KT.checkPaper(paper, { id: 'ssc-cgl' }), null);                       // another exam's paper
  const bad = (f) => { const x = JSON.parse(JSON.stringify(paper)); f(x); return KT.checkPaper(x, kit4); };
  assert.strictEqual(bad((x) => { x.questions[7].a = 4; }), null);
  assert.strictEqual(bad((x) => { x.questions[7].o.pop(); }), null);
  assert.strictEqual(bad((x) => { x.questions[7].p = 99; }), null);
  assert.strictEqual(bad((x) => { x.questions[7].q = '<img src=x onerror=alert(1)>'; }), null);  // must be {en, te}
  assert.strictEqual(bad((x) => { x.minutes = 'all'; }), null);
  assert.strictEqual(bad((x) => { x.id = '../../x'; }), null);
  assert.strictEqual(KT.checkPaper(null, kit4), null); assert.strictEqual(KT.checkPaper([], kit4), null);
  const ans = {}; p.questions.forEach((q, i) => { if (i < 60) ans[i] = q.a; else if (i < 100) ans[i] = (q.a + 1) % 4; });
  ans[149] = 7;                                                                               // a broken saved answer counts as blank
  const sc = KT.scoreTest(p, ans);
  assert.deepStrictEqual([sc.right, sc.wrong, sc.left, sc.n], [60, 40, 50, 150]);
  assert.strictEqual(sc.bySec.reduce((a, b) => a + b.n, 0), 150);
});


// ---------- review 11 Dec 2026: a quick double tap counts once; an exam window that has started is not "exam day" ----------
test('double tap: revising twice on one day counts one revision', () => {
  const s = S(); KT.learn(s, 't0', '2026-12-01');
  KT.revise(kit, s, 't0', '2026-12-02'); KT.revise(kit, s, 't0', '2026-12-02');
  assert.equal(s.topics.t0.r, 1);
  KT.undo(s, 't0', 'revise', '2026-12-02');
  assert.equal(s.topics.t0.r, 0);
});

test('double tap: studying twice on one day counts one day, also on the closing day', () => {
  const k = big(10), s = KT.fresh(k, '2026-12-04'), d0 = '2026-12-04', d1 = '2026-12-05';
  s.target = KT.addDays(d0, 24);                                          // depth 2
  KT.study(k, s, 'b0', d0); KT.study(k, s, 'b0', d0);
  assert.equal(s.topics.b0.k, 1);                                         // a middle day counted once
  KT.study(k, s, 'b0', d1); KT.study(k, s, 'b0', d1);                     // the closing day, tapped twice
  assert.equal(s.topics.b0.k, s.topics.b0.q); assert.equal(s.topics.b0.q, 2);
  KT.undo(s, 'b0', 'learn', d1);                                          // one undo takes back one day, the topic stays
  assert.deepEqual(s.topics.b0, { s: 1, d: '', r: 0, rd: '', k: 1, q: 2, kd: '' });
});

test('exam window: once it has started, count to its last day and say so; a window row that only ends is not an exam day', () => {
  const gateKit = { ...kit, dates: [{ exam: true, date: '2027-02-06', end: '2027-02-21', event: 'Exam day' }] };
  assert.ok(KT.countdown(gateKit, '2027-02-10', '').days > 0);
  assert.deepEqual(KT.countdown(gateKit, '2027-02-10', ''), { date: '2027-02-21', days: 11, finalStretch: true, own: false, win: true });
  assert.equal(KT.countdown(gateKit, '2027-02-01', '').win, false);                       // before the window: its first day
  assert.equal(KT.countdown(gateKit, '2027-02-10', '2027-02-13').win, false);             // the student's own day wins
  assert.ok(KT.plan(gateKit, KT.fresh(gateKit, '2027-02-10'), '2027-02-10').perDay > 0);   // still a plan, not "exam today"
});

test('fresh start: next Monday and the 1st of next month, with the real dates (Monday -> a week later, December -> January)', () => {
  assert.equal(KT.nextMonday('2026-12-22'), '2026-12-28');               // Tuesday
  assert.equal(KT.nextMonday('2026-12-27'), '2026-12-28');               // Sunday: tomorrow
  assert.equal(KT.nextMonday('2026-12-28'), '2027-01-04');               // Monday: the following Monday
  assert.equal(KT.nextMonday('2026-12-31'), '2027-01-04');               // across the year
  assert.equal(KT.nextMonday('2028-02-26'), '2028-02-28');               // Saturday, leap year
  assert.equal(KT.firstOfNextMonth('2026-12-22'), '2027-01-01');
  assert.equal(KT.firstOfNextMonth('2026-12-01'), '2027-01-01');
  assert.equal(KT.firstOfNextMonth('2027-01-31'), '2027-02-01');         // no 31 Feb overflow
  assert.equal(KT.firstOfNextMonth('2028-02-29'), '2028-03-01');
  assert.deepEqual(KT.startChoices('2026-12-22'), [['today', '2026-12-22'], ['monday', '2026-12-28'], ['month', '2027-01-01']]);
  assert.equal(KT.checkBegin('', '2026-12-22'), '');
  assert.equal(KT.checkBegin('2026-12-22', '2026-12-22'), '');            // today is the default, stored as ''
  assert.equal(KT.checkBegin('2027-01-01', '2026-12-22'), '2027-01-01');
  for (const bad of ['2026-12-21', '2027-12-01', '2026-02-30', 'monday', 20261228, {}]) assert.equal(KT.checkBegin(bad, '2026-12-22'), null);
});

test('fresh start: nothing new before the start day, the pace counts from it, and the calendar starts on it', () => {
  const s = S('2026-12-22'); s.begin = '2026-12-28';
  const before = KT.today(kit, s, '2026-12-22');
  assert.equal(before.waiting, '2026-12-28'); assert.equal(before.left, 0); assert.equal(before.finished, false);
  const p = KT.plan(kit, s, '2026-12-22');
  assert.equal(p.start, '2026-12-28'); assert.equal(p.days, KT.daysBetween('2026-12-28', '2027-02-06'));
  assert.equal(p.finish, KT.addDays('2026-12-28', Math.ceil(p.sittings / p.perDay) - 1));
  const on = KT.today(kit, s, '2026-12-28');                               // the day comes: the plan starts, nothing to change
  assert.equal(on.waiting, ''); assert.deepEqual(on.tasks.map(x => x.topic.id), ['t0', 't1']);
  const ics = KT.reminderIcs(kit, s, { time: '07:00', today: '2026-12-22', now: 0, title: 'Study', body: 'b', examTitle: 'Exam' });
  assert.match(ics.text, /DTSTART:20261228T070000/);
  const s0 = S('2026-12-22');                                                // default stays today, exactly as before
  assert.equal(KT.today(kit, s0, '2026-12-22').waiting, '');
  assert.match(KT.reminderIcs(kit, s0, { time: '07:00', today: '2026-12-22', now: 0, title: 'S', body: 'b', examTitle: 'E' }).text, /DTSTART:20261222T070000/);
  assert.equal(KT.plan(kit, s0, '2026-12-22').days, KT.countdown(kit, '2026-12-22', '').days);
  const late = S('2027-02-01'); late.begin = '2027-02-06';                   // a start on the exam day (the exam moved): ignored, the plan runs from today
  assert.equal(KT.startDay(kit, late, '2027-02-01'), '2027-02-01'); assert.equal(KT.today(kit, late, '2027-02-01').waiting, '');
  assert.ok(KT.plan(kit, late, '2027-02-01').perDay > 0);
  assert.equal(KT.startDay(kit, { ...late, begin: '2027-02-03' }, '2027-02-01'), '2027-02-03');
});

test('fresh start: a backup keeps a coming start day; a past, far or junk one becomes today', () => {
  const s = S(KT.iso(new Date())), soon = KT.addDays(s.start, 3);
  s.begin = soon; s.cal = true; s.gsOff = true;
  const r = KT.importState(KT.exportState(s), kit);
  assert.equal(r.state.begin, soon); assert.equal(r.state.cal, true); assert.equal(r.state.gsOff, true);
  for (const bad of [KT.addDays(s.start, -1), KT.addDays(s.start, 400), '<img>', 7]) {
    assert.equal(KT.importState(JSON.stringify({ ...s, begin: bad, cal: 'yes', gsOff: 1 }), kit).state.begin, '');
  }
  assert.equal(KT.importState(JSON.stringify({ ...s, cal: 'yes' }), kit).state.cal, false);
});

test('getting started: only true steps are ticked, each the moment it happens', () => {
  const s = S('2026-12-22');
  let g = KT.setupSteps(kit, s);
  assert.deepEqual(g.steps.map(x => [x.k, x.done]), [['unlock', true], ['syllabus', true], ['cal', false], ['first', false]]);
  assert.equal(g.steps[1].n, 10); assert.equal(g.done, 2); assert.equal(g.all, false);
  KT.startWhere(kit, s, ['t0'], '2026-12-22');                               // telling the welcome what you already know is not a tick
  KT.logMinutes(s, '', '2026-12-22', 20);                                    // nor is the study timer
  assert.equal(KT.setupSteps(kit, s).steps[3].done, false);
  s.cal = true; KT.study(kit, s, 't1', '2026-12-22');
  g = KT.setupSteps(kit, s); assert.equal(g.done, 4); assert.equal(g.all, true);
  const p = S('2026-12-22'); KT.setStatus(p, 't3', 2, '2026-12-22'); assert.equal(KT.setupSteps(kit, p).steps[3].done, true);   // a tick on Progress counts
  assert.equal(KT.setupSteps({ ...kit, topics: [] }, S()).steps[1].done, false); assert.equal(KT.setupSteps({ ...kit, topics: [{ id: 'a1', part: [1, 2] }, { id: 'a2', part: [2, 2] }, { id: 'b' }] }, S()).steps[1].n, 2);   // a split line counts once
  const old = { ...S('2026-12-01'), topics: { t0: { s: 2, d: '2026-12-01', r: 1, rd: '' } }, days: ['2026-12-01'] }; delete old.ticked;
  assert.equal(KT.importState(JSON.stringify(old), kit).state.ticked, true);   // a save from before 22 Dec 2026 that has ticks
  assert.equal(KT.importState(JSON.stringify({ ...old, days: [] }), kit).state.ticked, false);
});

test('subject badge: earned when every topic of a subject is done, gone when one is unticked', () => {
  const s = S('2026-12-01'), maths = () => KT.subjects(kit, s)[0];
  assert.equal(maths().complete, false);
  for (let i = 0; i < 5; i++) KT.setStatus(s, 't' + i, 2, '2026-12-01');
  assert.equal(maths().complete, false);                                     // 5 of 6
  KT.setStatus(s, 't5', 3, '2026-12-01');
  assert.equal(maths().complete, true); assert.equal(maths().pctDone, 100);
  assert.equal(KT.subjects(kit, s)[1].complete, false);
  KT.setStatus(s, 't2', 1, '2026-12-01');                                    // back to "learning": the badge goes
  assert.equal(maths().complete, false);
  assert.equal(KT.subjects({ ...kit, subjects: ['Maths', 'x', 'Empty'] }, s)[2].complete, false);   // a subject with no topics earns nothing
});
