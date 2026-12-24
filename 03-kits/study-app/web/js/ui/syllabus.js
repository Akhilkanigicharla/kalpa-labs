// Syllabus tracker: every official topic by subject, with its status, how many times it was revised and when it comes back.
// Filter chips narrow the list (advanced filtering, UX pattern 12). Tap a topic to study it or review it now.
import { h, link, choice, bar } from './dom.js';
import { both, fmtDate } from '../i18n.js';
import { subjectsIn } from '../planner.js';
import { isDue, dueDay } from '../scheduler.js';

let filter = 'all';

export function revisionCounts(plan) {
  const n = {};
  for (const [id, c] of Object.entries(plan.cards)) n[id] = Math.max(0, (c.reps || 0) - 1);   // the first grade is the study itself
  return n;
}

export async function syllabusView(app) {
  const t = app.t, exam = app.exam, p = app.plan(), today = app.today();
  const revs = revisionCounts(p);
  const subs = subjectsIn(exam, p.picked);
  const keep = (x) => filter === 'all' || (filter === 'new' && !p.started[x.id]) || (filter === 'started' && p.started[x.id]) ||
    (filter === 'due' && isDue(p.cards[x.id], today));
  const out = [h('h2', null, t('nav_syllabus')),
    choice('filter', [['all', t('f_all')], ['new', t('f_new')], ['started', t('f_started')], ['due', t('f_due')]], filter, (v) => { filter = v; app.render(); })];
  let shown = 0;
  for (const s of subs) {
    const topics = exam.topics.filter((x) => x.sub === s);
    const started = topics.filter((x) => p.started[x.id]).length;
    const rows = topics.filter(keep).map((x) => {
      const c = p.cards[x.id];
      const state = !p.started[x.id] ? 'new' : isDue(c, today) ? 'due' : 'ok';
      return h('li', { class: 'srow ' + state },
        h('span', { class: 'dot', 'aria-hidden': 'true' }),
        h('div', { class: 'txt' }, h('span', { class: 'topic' }, app.lang === 'te' && x.te ? x.te : x.en),
          h('small', { class: 'muted' }, !p.started[x.id] ? t('st_new') : [t('rev_n', { n: revs[x.id] || 0 }), ' · ',
            state === 'due' ? t('st_due') : t('next_on', { date: fmtDate(dueDay(c), app.lang) })])),
        link(!p.started[x.id] ? t('study') : t('review'), !p.started[x.id] ? '#/study/' + x.id : '#/review/' + x.id, 'btn small', { 'aria-label': (!p.started[x.id] ? t('study') : t('review')) + ': ' + x.en.slice(0, 60) }));
    });
    shown += rows.length;
    if (!rows.length) continue;
    out.push(h('details', { class: 'card subj-block', open: filter !== 'all' || subs.length <= 3 },
      h('summary', null, h('b', null, both(exam.subjects[s], app.lang)), h('small', { class: 'muted' }, t('started_of', { a: started, b: topics.length }) + (exam.subjects[s].m ? ' · ' + t('marks_n', { n: exam.subjects[s].m }) : '')),
        bar((started / topics.length) * 100, both(exam.subjects[s], app.lang))),
      h('ul', { class: 'srows' }, rows)));
  }
  if (!shown) out.push(h('p', { class: 'card muted', role: 'status' }, t('f_empty')));
  out.push(h('p', { class: 'muted small' }, t('syllabus_source', { body: exam.body, date: fmtDate(exam.checked, app.lang) })));
  return out;
}
