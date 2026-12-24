// Progress: syllabus covered (plain and by official marks), memory strength from FSRS, reviews in the last 7 days,
// and the topics most likely to be forgotten, with a button to review them. All numbers come from this phone's own log.
import { h, link, bar } from './dom.js';
import { both } from '../i18n.js';
import { weights, subjectsIn } from '../planner.js';
import { recallChance } from '../scheduler.js';
import { addDays, todayOf } from '../dates.js';
import { revisionCounts } from './syllabus.js';

export async function progressView(app) {
  const t = app.t, exam = app.exam, p = app.plan(), now = app.now(), today = app.today();
  const subs = new Set(subjectsIn(exam, p.picked));
  const topics = exam.topics.filter((x) => subs.has(x.sub));
  const w = weights(exam, p.picked);
  const started = topics.filter((x) => p.started[x.id]);
  const wAll = topics.reduce((a, x) => a + w[x.id], 0) || 1;
  const wDone = started.reduce((a, x) => a + w[x.id], 0);
  const chances = started.map((x) => [x, recallChance(p.cards[x.id], now, app.st.settings.retention)]).filter(([, c]) => c !== null);
  const avg = chances.length ? chances.reduce((a, [, c]) => a + c, 0) / chances.length : null;
  const revs = revisionCounts(p);
  const totalRevs = Object.values(revs).reduce((a, b) => a + b, 0);
  const log = await app.db.reviews();
  const mine = log.filter((r) => !r.exam || r.exam === exam.id);
  const days = Array.from({ length: 7 }, (_, i) => addDays(today, i - 6));
  const perDay = days.map((d) => mine.filter((r) => todayOf(new Date(r.t)) === d).length);
  const peak = Math.max(1, ...perDay);
  const weak = chances.sort((a, b) => a[1] - b[1]).slice(0, 5);

  return [h('h2', null, t('nav_progress')),
    h('section', { class: 'card stats' },
      h('div', { class: 'stat' }, h('b', { id: 'covered' }, Math.round((started.length / (topics.length || 1)) * 100) + '%'), h('small', null, t('covered', { a: started.length, b: topics.length }))),
      h('div', { class: 'stat' }, h('b', null, Math.round((wDone / wAll) * 100) + '%'), h('small', null, t('covered_marks'))),
      h('div', { class: 'stat' }, h('b', null, avg === null ? '–' : Math.round(avg * 100) + '%'), h('small', null, t('memory_now'))),
      h('div', { class: 'stat' }, h('b', { id: 'revTotal' }, String(totalRevs)), h('small', null, t('revisions_total')))),
    h('section', { class: 'card', 'aria-labelledby': 'd7' }, h('h3', { id: 'd7' }, t('last_7')),
      h('ul', { class: 'chart', role: 'img', 'aria-label': t('last_7') + ': ' + perDay.join(', ') }, days.map((d, i) => {
        const col = h('i'); col.style.height = Math.round((perDay[i] / peak) * 100) + '%';
        return h('li', null, h('span', { class: 'col' }, col), h('small', null, String(perDay[i])));
      })),
      h('p', { class: 'muted small' }, t('reviews_logged', { n: mine.length }))),
    h('section', { class: 'card', 'aria-labelledby': 'bySub' }, h('h3', { id: 'bySub' }, t('by_subject')),
      [...subs].map((s) => {
        const all = topics.filter((x) => x.sub === s), done = all.filter((x) => p.started[x.id]).length;
        return h('div', { class: 'subrow' }, h('span', null, both(exam.subjects[s], app.lang)), h('small', { class: 'muted' }, `${done}/${all.length}`), bar((done / (all.length || 1)) * 100, both(exam.subjects[s], app.lang)));
      })),
    h('section', { class: 'card', 'aria-labelledby': 'weakT' }, h('h3', { id: 'weakT' }, t('weak_title')),
      weak.length ? h('ul', { class: 'srows' }, weak.map(([x, c]) => h('li', { class: 'srow' }, h('div', { class: 'txt' }, h('span', { class: 'topic' }, app.lang === 'te' && x.te ? x.te : x.en),
        h('small', { class: 'muted' }, t('chance', { n: Math.round(c * 100) }))), link(t('review'), '#/review/' + x.id, 'btn small'))))
        : h('p', { class: 'muted' }, t('weak_none'))),
    h('p', { class: 'muted small' }, t('memory_note', { r: Math.round(app.st.settings.retention * 100) }))];
}
