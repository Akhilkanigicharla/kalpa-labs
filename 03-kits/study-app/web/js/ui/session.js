// Study one topic, then test yourself; or run today's reviews. Every topic ends in a recall test and a grade, and the
// grade goes to FSRS (store.study / store.review), which logs it. Questions appear only where a checked paper has them.
import { h, btn, link } from './dom.js';
import { both } from '../i18n.js';
import { formatFor, pickQuestions, qKey, gradeFromScore } from '../recall.js';
import { preview, GRADES } from '../scheduler.js';
import { study, review, dueToday } from '../store.js';
import { dayPlan } from '../planner.js';
import { topicLine, settingsOf } from './today.js';

let cur = null;   // the open study topic { key, phase, qs, qi, right, picked } or today's review run { key, queue, done, item }

function reset(key) { if (!cur || cur.key !== key) cur = { key, phase: 'learn', qs: null, qi: 0, right: 0, picked: null }; return cur; }

function notFound(app) {
  return h('section', { class: 'card' }, h('h2', null, app.t('topic_missing')), link(app.t('back_today'), '#/today', 'btn primary'));
}

function recall(app, topic, s, onGraded) {
  const t = app.t, p = app.plan(), card = p.cards[topic.id];
  const reps = card ? card.reps : 0;
  const all = app.qs[topic.id] || [];
  const fmt = formatFor(app.exam, topic, reps, all.length > 0);
  const out = [h('h3', { id: 'testTitle', tabindex: '-1' }, t('test_title'))];
  let suggest = null;
  if (fmt === 'mcq') {
    if (!s.qs) s.qs = pickQuestions(all, p.seen, 3);
    const q = s.qs[s.qi];
    if (q) {
      out.push(h('p', { class: 'label' }, t('q_of', { a: s.qi + 1, b: s.qs.length })),
        q.passage ? h('p', { class: 'passage' }, both(q.passage, app.lang)) : null, h('p', { class: 'q' }, both(q.q, app.lang)));
      out.push(h('div', { class: 'opts' }, q.o.map((o, k) => btn(both(o, app.lang), () => {
        if (s.picked !== null) return;
        s.picked = k; if (k === q.a) s.right++;
        if (!p.seen.includes(qKey(q))) p.seen.push(qKey(q));
        app.render();
      }, 'btn opt' + (s.picked === null ? '' : k === q.a ? ' right' : k === s.picked ? ' wrong' : ''), { 'aria-pressed': String(s.picked === k) }))));
      if (s.picked !== null) {
        out.push(h('p', { class: s.picked === q.a ? 'ok' : 'err', role: 'status' }, s.picked === q.a ? t('q_right') : t('q_wrong')),
          q.e ? h('p', { class: 'muted' }, both(q.e, app.lang)) : null,
          btn(t('next'), () => { s.qi++; s.picked = null; app.render(); }, 'btn primary', { id: 'nextQ' }));
      }
      out.push(h('p', { class: 'muted small' }, t('q_source', { title: both(q.src.title, app.lang), n: q.src.n })));
      return out;
    }
    suggest = gradeFromScore(s.right, s.qs.length);
    out.push(h('p', { role: 'status' }, t('quiz_score', { r: s.right, n: s.qs.length })));
  } else {
    out.push(h('p', { class: 'prompt' }, t('fmt_' + fmt)), h('p', { class: 'muted small' }, t('check_notes')));
  }
  const days = preview(card, app.now(), app.st.settings.retention);
  out.push(h('p', { class: 'label' }, t('how_did')),
    h('div', { class: 'grades' }, GRADES.map((g) => btn([h('b', null, t('g_' + g)), h('small', null, t('in_days', { n: days[g] }))],
      async (e) => { e.currentTarget.disabled = true; await onGraded(g, fmt); }, 'btn grade' + (g === suggest ? ' suggest' : ''), { 'data-grade': g }))));
  return out;
}

export async function studyView(app, id) {
  const t = app.t, topic = app.exam.topics.find((x) => x.id === id);
  if (!topic) return notFound(app);
  const s = reset('study:' + id);
  const kids = [h('p', null, link(t('back_today'), '#/today', 'back'))];
  kids.push(h('section', { class: 'card', 'aria-labelledby': 'topicTitle' }, h('h2', { id: 'topicTitle', class: 'sr' }, t('study')),
    h('div', { class: 'txt big' }, topicLine(app, topic)),
    topic.head ? h('p', { class: 'muted small' }, t('from_line', { line: app.lang === 'te' && topic.head_te ? topic.head_te : topic.head })) : null,
    topic.mem ? h('details', { class: 'mem' }, h('summary', null, t('mem_title')), h('p', null, both(topic.mem, app.lang))) : null,
    s.phase === 'learn' ? [h('ol', { class: 'steps' }, h('li', null, t('learn_1')), h('li', null, t('learn_2'))),
      btn(t('test_me'), () => { s.phase = 'test'; app.render(); }, 'btn primary', { id: 'testMe' })] : null));
  if (s.phase === 'test') {
    kids.push(h('section', { class: 'card', 'aria-labelledby': 'testTitle' }, recall(app, topic, s, async (g, fmt) => {
      const r = await study(app.db, app.st, topic.id, g, app.now(), fmt);
      cur = null;
      app.toast(t('saved_next', { n: r.card.scheduled_days }));
      app.go('#/today');
    })));
  }
  return kids;
}

export async function reviewView(app, only) {
  const t = app.t, today = app.today();
  const key = 'review:' + today + ':' + (only || '');
  if (!cur || cur.key !== key) {
    const due = dueToday(app.st, app.exam, today);
    const cap = dayPlan(app.exam, settingsOf(app), today, due.length).reviews;
    cur = { key, queue: only ? [only] : due.slice(0, cap), done: 0 };
  }
  const q = cur;
  const id = q.queue[q.done];
  const back = h('p', null, link(t('back_today'), '#/today', 'back'));
  if (!id) return [back, h('section', { class: 'card', role: 'status' }, h('h2', null, t('reviews_done')), h('p', { class: 'muted' }, t('reviews_done_body')),
    link(t('back_today'), '#/today', 'btn primary', { id: 'doneBack' }))];
  const topic = app.exam.topics.find((x) => x.id === id);
  if (!topic) { q.done++; return reviewView(app, only); }
  if (!q.item || q.item.key !== id) q.item = { key: id, phase: 'test', qs: null, qi: 0, right: 0, picked: null };
  const panel = recall(app, topic, q.item, async (g, fmt) => {
    await review(app.db, app.st, topic.id, g, app.now(), fmt);
    q.done++; q.item = null;
    app.render();
  });
  return [back, h('p', { class: 'label', role: 'status' }, t('review_n', { a: q.done + 1, b: q.queue.length })),
    h('section', { class: 'card', 'aria-labelledby': 'testTitle' }, h('div', { class: 'txt big' }, topicLine(app, topic)), panel)];
}
