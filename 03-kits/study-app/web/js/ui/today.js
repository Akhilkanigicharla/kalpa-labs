// Today: weekly goal, reviews due, today's new topics (frozen for the day once shown), the week ahead.
// Copy is calm on purpose (aspirant survey: ~37-39% depression/anxiety): no red streak loss, no "you failed", no rank.
import { h, btn, link, bar } from './dom.js';
import { both, fmtDate } from '../i18n.js';
import { dayPlan, forecast, missedDays, BLOCK_MIN, REVIEW_MIN } from '../planner.js';
import { weekly } from '../streak.js';
import { dueToday } from '../store.js';
import { addDays } from '../dates.js';

export function settingsOf(app) {
  const p = app.plan(), s = app.st.settings;
  return { examDate: p.examDate, start: p.start, hours: s.hours, goal: s.goal, levels: p.levels, picked: p.picked, started: Object.keys(p.started) };
}

export function lastActive(st, today) {
  return Object.keys(st.days).filter((d) => d < today).sort().pop() || '';
}

export function topicLine(app, t) {
  const sub = app.exam.subjects[t.sub];
  return [h('span', { class: 'sub' }, both(sub, app.lang)),
    h('span', { class: 'topic' }, app.lang === 'te' && t.te ? t.te : t.en),
    t.part ? h('small', { class: 'muted' }, app.t('part_of', { a: t.part[0], b: t.part[1] })) : null];
}

export async function todayView(app) {
  const t = app.t, today = app.today(), exam = app.exam, p = app.plan(), st = app.st;
  const due = dueToday(st, exam, today);
  const plan = dayPlan(exam, settingsOf(app), today, due.length);
  // Freeze today's list the first time it is shown, so finishing a topic never pulls a surprise extra one in.
  if (!p.today || p.today.day !== today) { p.today = { day: today, ids: plan.newIds }; await app.save(); }
  const by = new Map(exam.topics.map((x) => [x.id, x]));
  const ids = p.today.ids.filter((i) => by.has(i));
  const left = ids.filter((i) => !p.started[i]);
  const w = weekly(Object.keys(st.days), st.settings.goal, st.repairs, today);
  const missed = missedDays(lastActive(st, today), today);
  const out = [];

  out.push(h('section', { class: 'hero card', 'aria-labelledby': 'heroTitle' },
    h('h2', { id: 'heroTitle' }, plan.phase === 'after' ? t('after_title') : plan.daysLeft === null ? t('nodate_title') : t('days_left', { n: plan.daysLeft })),
    h('p', { class: 'muted' }, plan.daysLeft ? t('exam_on', { date: fmtDate(p.examDate, app.lang) }) : ''),
    h('div', { class: 'goal' }, h('b', { id: 'weekGoal' }, t('week_goal', { a: w.done, b: w.goal })), bar((w.done / w.goal) * 100, t('week_goal_label')),
      h('small', { class: 'muted' }, w.met ? t('week_met') : w.canStill ? t('week_can', { n: w.goal - w.done }) : t('week_rest')),
      w.streak ? h('small', { class: 'muted' }, t('weeks_row', { n: w.streak })) : null)));

  if (w.repair) out.push(h('section', { class: 'card soft', id: 'repair' }, h('p', null, t('repair_body')),
    btn(t('repair_use'), async () => { st.repairs.push(w.repair + '@' + today); await app.save(); app.toast(t('repair_done')); app.render(); }, 'btn')));
  if (missed > 0 && plan.phase === 'learn') out.push(h('p', { class: 'note', role: 'status', id: 'replan' }, t('replanned', { n: missed })));
  if (plan.status === 'tight') out.push(h('section', { class: 'card soft' }, h('h3', null, t('tight_title')), h('p', null, t('tight_body', { n: plan.short })),
    link(t('tight_action'), '#/settings', 'btn ghost')));
  if (plan.phase === 'revise') out.push(h('p', { class: 'note' }, t('revise_phase')));
  if (plan.phase === 'after') out.push(h('section', { class: 'card' }, h('p', null, t('after_body')), link(t('after_action'), '#/settings', 'btn primary')));

  out.push(h('section', { class: 'card', 'aria-labelledby': 'revTitle' },
    h('h3', { id: 'revTitle' }, t('reviews_title')),
    plan.reviews ? h('p', null, t('reviews_due', { n: plan.reviews, m: plan.reviews * REVIEW_MIN })) : h('p', { class: 'muted' }, t('reviews_none')),
    plan.reviewsLater ? h('p', { class: 'muted small' }, t('reviews_later', { n: plan.reviewsLater })) : null,
    plan.reviews ? link(t('reviews_start'), '#/review', 'btn primary', { id: 'startReviews' }) : null));

  const list = h('ol', { class: 'tasks' }, ids.map((i) => {
    const x = by.get(i), done = !!p.started[i];
    return h('li', { class: 'task' + (done ? ' done' : '') }, h('div', { class: 'txt' }, topicLine(app, x)),
      done ? h('span', { class: 'tick', 'aria-label': t('done') }, '✓') : link(t('study'), '#/study/' + i, 'btn', { 'data-topic': i }));
  }));
  out.push(h('section', { class: 'card', 'aria-labelledby': 'newTitle' }, h('h3', { id: 'newTitle' }, t('new_title')),
    ids.length ? list : h('p', { class: 'muted' }, plan.status === 'done' ? t('all_started') : t('new_none')),
    ids.length && !left.length ? h('p', { class: 'ok', role: 'status' }, t('today_done')) : null,
    left.length ? h('p', { class: 'muted small' }, t('about_min', { m: left.length * BLOCK_MIN })) : null,
    !left.length && plan.status !== 'done' && plan.phase !== 'after' ? btn(t('one_more'), async () => {
      const extra = dayPlan(app.exam, { ...settingsOf(app), hours: 10 }, today, 0).newIds.find((i) => !p.today.ids.includes(i));
      if (extra) { p.today.ids.push(extra); await app.save(); app.render(); }
    }, 'btn ghost', { id: 'oneMore' }) : null));

  if (plan.phase === 'learn' && plan.daysLeft) {
    const f = forecast(exam, { ...settingsOf(app), started: [...Object.keys(p.started), ...ids] }, addDays(today, 1), 7);
    out.push(h('section', { class: 'card', 'aria-labelledby': 'weekTitle' }, h('h3', { id: 'weekTitle' }, t('week_ahead')),
      h('ul', { class: 'week' }, f.map((d) => h('li', null, h('small', null, fmtDate(d.day, app.lang).split(' ').slice(0, 2).join(' ')), h('b', null, String(d.count))))),
      h('p', { class: 'muted small' }, t('week_ahead_note'))));
  }
  return out;
}
