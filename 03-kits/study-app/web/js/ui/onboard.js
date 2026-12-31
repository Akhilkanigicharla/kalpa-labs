// First open: language, exam, papers (when the exam has alternatives), exam date, hours a day, placement, ready.
// No account and no sign-up: everything stays on the phone. Each step can go back; nothing is saved until "Start".
import { h, btn, choice } from './dom.js';
import { both, fmtDate } from '../i18n.js';
import { addDays, isIso } from '../dates.js';
import { steps as placeSteps, levelFromQuiz, LEVELS } from '../placement.js';
import { dayPlan, HOURS, GOAL } from '../planner.js';
import { questionsByTopic } from '../recall.js';

let ob = null;
const EXAM_DAY = /exam|cbt|prelim|paper|test|tier|mains/i;

function officialDate(kit, today) {
  const examDay = (d) => (typeof d.exam === 'boolean' ? d.exam : EXAM_DAY.test(d.event || ''));   // the build marks exam days
  return (kit.dates || []).filter((d) => isIso(d.date) && d.date > today && examDay(d)).sort((a, b) => (a.date < b.date ? -1 : 1))[0] || null;
}

export async function onboarding(app) {
  const t = app.t, today = app.today();
  if (!ob) ob = { step: 0, lang: app.st.settings.lang || app.lang, exam: '', kit: null, picked: [], date: '', hours: app.st.settings.hours || HOURS.def,
    goal: app.st.settings.goal || GOAL.def, levels: {}, quiz: {}, err: '' };
  const kitSteps = () => ['lang', 'exam', ...(ob.kit && ob.kit.pick && ob.kit.papers.length > 1 ? ['papers'] : []), 'date', 'hours', 'place', 'ready'];
  const names = kitSteps();
  const step = names[Math.min(ob.step, names.length - 1)];
  const rerender = () => app.render();
  const next = () => { ob.err = ''; ob.step++; rerender(); };
  const back = ob.step > 0 ? btn(t('back'), () => { ob.err = ''; ob.step--; rerender(); }, 'btn ghost') : null;
  const head = (title, body) => [h('p', { class: 'step' }, t('step_of', { a: ob.step + 1, b: names.length })), h('h2', { id: 'obTitle', tabindex: '-1' }, title), body ? h('p', { class: 'muted' }, body) : null];
  const wrap = (...kids) => h('section', { class: 'card onboard', 'aria-labelledby': 'obTitle' }, ...kids);
  const nextBtn = (ok = true, label = t('next')) => btn(label, ok ? next : () => { ob.err = t('ob_pick_first'); rerender(); }, 'btn primary');
  const err = ob.err ? h('p', { class: 'err', role: 'alert' }, ob.err) : null;

  if (step === 'lang') {
    return wrap(head(t('ob_lang_title'), t('ob_lang_body')),
      choice('lang', [['en', 'English'], ['te', 'తెలుగు']], ob.lang, (v) => { ob.lang = v; app.setLang(v); rerender(); }),
      h('p', { class: 'muted small' }, t('ob_private')), h('div', { class: 'row' }, nextBtn()));
  }
  if (step === 'exam') {
    const list = h('div', { class: 'list', role: 'radiogroup', 'aria-labelledby': 'obTitle' }, app.index.map((x) =>
      h('button', { type: 'button', class: 'pick' + (x.id === ob.exam ? ' on' : ''), role: 'radio', 'aria-checked': String(x.id === ob.exam), 'data-exam': x.id,
        onclick: async () => { ob.exam = x.id; ob.kit = await app.loadExam(x.id); ob.picked = []; ob.levels = {}; ob.quiz = {}; ob.date = ''; ob.err = ''; rerender(); } },
      h('b', null, (app.lang === 'te' && x.name_te) || x.short), h('small', null, x.body + ' · ' + t('topics_n', { n: x.topics })))));
    return wrap(head(t('ob_exam_title'), t('ob_exam_body')), err, list, h('div', { class: 'row' }, back, nextBtn(!!ob.kit)));
  }
  if (step === 'papers') {
    const box = ob.kit.papers.map((p, i) => h('label', { class: 'check' },
      h('input', { type: 'checkbox', checked: ob.picked.includes(i), onchange: (e) => { ob.picked = e.target.checked ? [...new Set([...ob.picked, i])] : ob.picked.filter((x) => x !== i); } }),
      h('span', null, both(p, app.lang))));
    return wrap(head(t('ob_papers_title'), t('ob_papers_body')), err, ...box,
      h('div', { class: 'row' }, back, btn(t('next'), () => { if (!ob.picked.length) { ob.err = t('ob_papers_none'); return rerender(); } next(); }, 'btn primary')));
  }
  if (step === 'date') {
    const off = officialDate(ob.kit, today);
    if (!ob.date && off) ob.date = off.date;
    const min = addDays(today, 1), max = addDays(today, 3 * 366);
    const input = h('input', { type: 'date', id: 'examDate', min, max, value: ob.date, required: true, 'aria-invalid': ob.err ? 'true' : false, 'aria-describedby': 'dateHelp',
      onchange: (e) => { ob.date = e.target.value; } });
    return wrap(head(t('ob_date_title'), t('ob_date_body')),
      h('label', { for: 'examDate' }, t('exam_date')), input,
      h('p', { id: 'dateHelp', class: 'muted small' }, off ? t('ob_date_official', { date: fmtDate(off.date, app.lang), body: ob.kit.body }) : t('ob_date_none')),
      off ? h('a', { href: off.source, class: 'src', target: '_blank', rel: 'noopener noreferrer' }, t('official_source')) : null, err,
      h('div', { class: 'row' }, back, btn(t('next'), () => {
        ob.date = input.value;
        if (!isIso(ob.date) || ob.date < min || ob.date > max) { ob.err = t('ob_date_bad'); return rerender(); }
        next();
      }, 'btn primary')));
  }
  if (step === 'hours') {
    return wrap(head(t('ob_hours_title'), t('ob_hours_body')),
      h('p', { class: 'label' }, t('hours_day')), choice('hours', [1, 2, 3, 4, 6, 8, 10].map((x) => [x, t('hours_n', { n: x })]), ob.hours, (v) => { ob.hours = +v; rerender(); }),
      h('p', { class: 'label' }, t('goal_week')), choice('goal', [3, 4, 5, 6, 7].map((x) => [x, t('days_n', { n: x })]), ob.goal, (v) => { ob.goal = +v; rerender(); }),
      h('p', { class: 'muted small' }, t('ob_hours_note')), h('div', { class: 'row' }, back, nextBtn()));
  }
  if (step === 'place') return wrap(head(t('ob_place_title'), t('ob_place_body')), ...placement(app), h('div', { class: 'row' }, back, nextBtn()));
  // ready
  const p = dayPlan(ob.kit, { examDate: ob.date, start: today, hours: ob.hours, goal: ob.goal, levels: ob.levels, picked: ob.picked, started: [] }, today, 0);
  return wrap(head(t('ob_ready_title'), t('ob_ready_body')),
    h('ul', { class: 'facts' },
      h('li', null, t('ready_topics', { n: p.total })),
      h('li', null, t('ready_days', { n: p.daysLeft, date: fmtDate(ob.date, app.lang) })),
      h('li', null, t('ready_per_day', { n: p.newIds.length, h: ob.hours })),
      h('li', null, t('ready_revision', { n: p.buffer }))),
    p.status === 'tight' ? h('p', { class: 'note' }, t('tight_body', { n: p.short })) : null,
    h('div', { class: 'row' }, back, btn(t('start'), () => finish(app), 'btn primary', { id: 'startPlan' })));
}

function placement(app) {
  const t = app.t;
  const plan = placeSteps(ob.kit, ob.picked, questionsByTopic(ob.kit, ob.kit.qpapers || []));
  const rateNames = LEVELS.map((l) => [l, t('level_' + l)]);
  return plan.map((s) => {
    const name = both(ob.kit.subjects[s.sub], app.lang);
    if (s.mode === 'rate') {
      return h('div', { class: 'subj' }, h('p', { class: 'label' }, name),
        choice('lvl' + s.sub, rateNames, ob.levels[s.sub] ?? '', (v) => { ob.levels[s.sub] = +v; app.render(); }));
    }
    const q = ob.quiz[s.sub] || (ob.quiz[s.sub] = { i: 0, right: 0, last: null });
    if (q.i >= s.qs.length) {
      ob.levels[s.sub] = levelFromQuiz(q.right, s.qs.length);
      return h('div', { class: 'subj' }, h('p', { class: 'label' }, name), h('p', { role: 'status' }, t('quiz_done', { r: q.right, n: s.qs.length, level: t('level_' + ob.levels[s.sub]) })));
    }
    const cur = s.qs[q.i];
    return h('div', { class: 'subj quiz' }, h('p', { class: 'label' }, name + ' · ' + t('q_of', { a: q.i + 1, b: s.qs.length })),
      cur.passage ? h('p', { class: 'passage' }, both(cur.passage, app.lang)) : null,
      h('p', { class: 'q' }, both(cur.q, app.lang)),
      h('div', { class: 'opts' }, cur.o.map((o, k) => btn(both(o, app.lang), () => { if (k === cur.a) q.right++; q.i++; app.render(); }, 'btn opt'))),
      h('p', { class: 'muted small' }, t('q_source', { title: both(cur.src.title, app.lang), n: cur.src.n })));
  });
}

async function finish(app) {
  const st = app.st;
  Object.assign(st.settings, { lang: app.lang, exam: ob.exam, hours: ob.hours, goal: ob.goal, onboarded: true });
  const p = app.plan();
  Object.assign(p, { examDate: ob.date, start: app.today(), picked: ob.picked, levels: { ...p.levels, ...ob.levels } });
  ob = null;
  await app.save();
  await app.setExam(st.settings.exam);
  app.go('#/today');
}

export const resetOnboarding = () => { ob = null; };
