// Kalpa study app: boot, data loading and the hash router. Screens live in ui/*.js; logic in the pure modules.
import { open } from './db.js';
import { load, save, plan } from './store.js';
import { makeT } from './i18n.js';
import { todayOf } from './dates.js';
import { questionsByTopic } from './recall.js';
import { h, mount, toast } from './ui/dom.js';
import { onboarding } from './ui/onboard.js';
import { todayView } from './ui/today.js';
import { studyView, reviewView } from './ui/session.js';
import { syllabusView } from './ui/syllabus.js';
import { progressView } from './ui/progress.js';
import { settingsView } from './ui/settings.js';

const $ = (id) => document.getElementById(id);
const ID = /^[a-z0-9][a-z0-9-]{1,40}$/;
const ctx = { dicts: {}, index: [], exam: null, qs: {}, db: null, st: null };

async function getJSON(url) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 15000);   // a stuck network never hangs the app (cache answers offline)
  try {
    const r = await fetch(url, { signal: ctl.signal, credentials: 'same-origin' });
    if (!r.ok) throw new Error(url + ' ' + r.status);
    return await r.json();
  } finally { clearTimeout(timer); }
}

// The exam file is kept in IndexedDB too, so the app opens with no signal even if the browser cleared its cache.
export async function loadExam(id) {
  if (!ID.test(id)) throw new Error('bad exam id');
  let kit = await ctx.db.get('kit:' + id);
  try {
    const fresh = await getJSON(`exams/${id}.json`);
    if (!kit || fresh.rev !== kit.rev) { kit = fresh; await ctx.db.put('kit:' + id, kit); }
  } catch (e) { if (!kit) throw e; }
  return kit;
}

function setLang(lang) {
  ctx.lang = lang === 'te' ? 'te' : 'en';
  ctx.t = makeT(ctx.dicts, ctx.lang);
  document.documentElement.lang = ctx.lang;
  $('appName').textContent = ctx.t('app_name');
  $('skip').textContent = ctx.t('skip');
}

function nav(active) {
  const tabs = [['today', 'nav_today', '◎'], ['syllabus', 'nav_syllabus', '☰'], ['progress', 'nav_progress', '▤'], ['settings', 'nav_settings', '⚙']];
  const el = $('tabs');
  el.hidden = false;
  el.replaceChildren(...tabs.map(([r, k, icon]) => h('a', { href: '#/' + r, class: 'tab' + (r === active ? ' on' : ''), 'aria-current': r === active ? 'page' : false },
    h('span', { class: 'ico', 'aria-hidden': 'true' }, icon), h('span', null, ctx.t(k)))));
}

export async function setExam(id) {
  ctx.exam = await loadExam(id);
  ctx.qs = questionsByTopic(ctx.exam, ctx.exam.qpapers || []);
  $('examName').textContent = (ctx.lang === 'te' && ctx.exam.name_te) || ctx.exam.short;
}

const api = {
  get t() { return ctx.t; }, get lang() { return ctx.lang; }, get exam() { return ctx.exam; }, get qs() { return ctx.qs; },
  get st() { return ctx.st; }, set st(v) { ctx.st = v; }, get db() { return ctx.db; }, get index() { return ctx.index; },
  now: () => new Date(), today: () => todayOf(new Date()),
  plan: () => plan(ctx.st), save: () => save(ctx.db, ctx.st), toast, setLang, setExam, loadExam,
  go: (hash) => { if (location.hash === hash) render(); else location.hash = hash; },
  render: () => render(),
};

async function render() {
  const main = $('app');
  try {
    if (!ctx.st.settings.onboarded || !ctx.exam) { $('tabs').hidden = true; return mount(main, await onboarding(api)); }
    const [route, arg] = location.hash.replace(/^#\/?/, '').split('/');
    const views = { today: todayView, syllabus: syllabusView, progress: progressView, settings: settingsView, study: studyView, review: reviewView };
    const view = views[route] || todayView;
    nav(['study', 'review'].includes(route) ? 'today' : (views[route] ? route : 'today'));
    mount(main, await view(api, decodeURIComponent(arg || '')));
    document.title = ctx.t('title', { exam: ctx.exam.short });
    if (ctx.shown && document.activeElement === document.body) main.focus({ preventScroll: true });   // not on first open: Tab starts at the skip link
    ctx.shown = true;
  } catch (e) {
    console.error(e);
    mount(main, h('section', { class: 'card error', role: 'alert' }, h('h2', null, ctx.t('err_title')), h('p', null, ctx.t('err_body')),
      h('button', { type: 'button', class: 'btn primary', onclick: () => location.reload() }, ctx.t('err_retry'))));
  }
}

async function boot() {
  const main = $('app');
  try {
    const [en, te, index] = await Promise.all([getJSON('i18n/en.json'), getJSON('i18n/te.json'), getJSON('exams/index.json')]);
    ctx.dicts = { en, te };
    ctx.index = index.exams;
    ctx.db = await open();
    ctx.st = await load(ctx.db, ctx.index.map((x) => x.id), Date.now());
    setLang(ctx.st.settings.lang || ((navigator.language || '').startsWith('te') ? 'te' : 'en'));
    if (ctx.db.kind === 'memory') { const w = $('warn'); w.textContent = ctx.t('warn_memory'); w.hidden = false; }
    if (ctx.st.settings.onboarded) await setExam(ctx.st.settings.exam);
  } catch (e) {
    console.error(e);
    ctx.t = ctx.t || makeT({ en: {} }, 'en');
    mount(main, h('section', { class: 'card error', role: 'alert' }, h('h2', null, 'Could not open the app'),
      h('p', null, 'Check your internet once and try again. Your saved progress is safe on this phone.'),
      h('button', { type: 'button', class: 'btn primary', onclick: () => location.reload() }, 'Try again')));
    return;
  }
  addEventListener('hashchange', () => { if (!location.hash || location.hash.startsWith('#/')) render(); });   // '#app' is the skip link
  await render();
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === '127.0.0.1' || location.hostname === 'localhost'))
    navigator.serviceWorker.register('sw.js').catch(() => {});
}

boot();
