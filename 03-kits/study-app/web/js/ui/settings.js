// Settings: language, exam date, hours, weekly goal, target retention, backup, sync (off), Pro (off), change exam, reset.
// Every change saves at once; the plan re-plans from it on the Today screen.
import { h, btn, choice, confirmTyped } from './dom.js';
import { fmtDate } from '../i18n.js';
import { addDays, isIso } from '../dates.js';
import { setRetention, backupText, restore, wipe } from '../store.js';
import { clampHours, clampGoal } from '../planner.js';
import { SYNC, ready } from '../sync.js';
import { PRO_FEATURES } from '../pro.js';
import { MAX_BYTES } from '../backup.js';
import { resetOnboarding } from './onboard.js';

let dateErr = '';

export async function settingsView(app) {
  const t = app.t, st = app.st, p = app.plan(), today = app.today();
  const saved = async (msg) => { await app.save(); app.toast(msg || t('saved')); app.render(); };
  const min = addDays(today, 1), max = addDays(today, 3 * 366);
  const date = h('input', { type: 'date', id: 'setDate', min, max, value: p.examDate, 'aria-invalid': dateErr ? 'true' : false, 'aria-describedby': 'setDateErr',
    onchange: async (e) => {
      const v = e.target.value;
      if (!isIso(v) || v < min || v > max) { dateErr = t('ob_date_bad'); return app.render(); }
      dateErr = ''; p.examDate = v; p.start = today; await saved();
    } });
  const file = h('input', { type: 'file', id: 'importFile', accept: 'application/json,.json', hidden: true, onchange: (e) => importFile(app, e.target) });
  const sync = ready(SYNC);

  return [h('h2', null, t('nav_settings')),
    h('section', { class: 'card', 'aria-labelledby': 'planT' }, h('h3', { id: 'planT' }, t('set_plan')),
      h('label', { for: 'setDate' }, t('exam_date')), date,
      dateErr ? h('p', { id: 'setDateErr', class: 'err', role: 'alert' }, dateErr) : h('p', { id: 'setDateErr', class: 'muted small' }, p.examDate ? fmtDate(p.examDate, app.lang) : ''),
      h('p', { class: 'label' }, t('hours_day')),
      choice('hours', [1, 2, 3, 4, 6, 8, 10].map((x) => [x, t('hours_n', { n: x })]), st.settings.hours, async (v) => { st.settings.hours = clampHours(v); await saved(); }),
      h('p', { class: 'label' }, t('goal_week')),
      choice('goal', [3, 4, 5, 6, 7].map((x) => [x, t('days_n', { n: x })]), st.settings.goal, async (v) => { st.settings.goal = clampGoal(v); await saved(); }),
      h('p', { class: 'label' }, t('retention')),
      choice('ret', [0.8, 0.85, 0.9, 0.95].map((x) => [x, Math.round(x * 100) + '%']), st.settings.retention, async (v) => { setRetention(st, v); await saved(); }),
      h('p', { class: 'muted small' }, t('retention_note'))),
    h('section', { class: 'card', 'aria-labelledby': 'langT' }, h('h3', { id: 'langT' }, t('language')),
      choice('lang', [['en', 'English'], ['te', 'తెలుగు']], app.lang, async (v) => { st.settings.lang = v; app.setLang(v); await saved(t('saved')); })),
    h('section', { class: 'card', 'aria-labelledby': 'dataT' }, h('h3', { id: 'dataT' }, t('your_data')),
      h('p', { class: 'muted' }, t('data_local')),
      h('div', { class: 'row' }, btn(t('export'), () => exportFile(app), 'btn', { id: 'exportBtn' }),
        h('label', { for: 'importFile', class: 'btn', role: 'button', tabindex: '0', onkeydown: (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); file.click(); } } }, t('import'))), file,
      h('p', { class: 'muted small' }, t('import_note'))),
    h('section', { class: 'card', 'aria-labelledby': 'syncT' }, h('h3', { id: 'syncT' }, t('sync_title')),
      h('p', { class: 'muted', id: 'syncState' }, sync.ok ? t('sync_on') : t('sync_off'))),
    h('section', { class: 'card', 'aria-labelledby': 'proT' }, h('h3', { id: 'proT' }, t('pro_title')),
      h('p', { class: 'muted' }, t('pro_off')), h('ul', { class: 'facts' }, PRO_FEATURES.map((f) => h('li', null, t(f))))),
    h('section', { class: 'card', 'aria-labelledby': 'examT' }, h('h3', { id: 'examT' }, t('change_exam')),
      h('p', { class: 'muted' }, t('change_exam_note')),
      btn(t('change_exam'), async () => { st.settings.onboarded = false; resetOnboarding(); await app.save(); app.go('#/'); }, 'btn ghost', { id: 'changeExam' })),
    h('section', { class: 'card danger-zone', 'aria-labelledby': 'resetT' }, h('h3', { id: 'resetT' }, t('reset_title')),
      h('p', { class: 'muted' }, t('reset_note')),
      btn(t('reset_btn'), () => confirmTyped({ t, title: t('reset_title'), body: t('reset_confirm'), word: t('reset_word'), yes: t('reset_btn'), no: t('cancel'),
        onYes: async () => { app.st = await wipe(app.db, Date.now()); resetOnboarding(); app.toast(t('reset_done')); app.go('#/'); } }), 'btn danger', { id: 'resetBtn' })),
    h('section', { class: 'card', 'aria-labelledby': 'aboutT' }, h('h3', { id: 'aboutT' }, t('about_title')), h('p', { class: 'muted small' }, t('about_body')))];
}

async function exportFile(app) {
  const text = await backupText(app.db, app.st, Date.now());
  const url = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  const a = h('a', { href: url, download: `kalpa-study-${app.exam.id}-${app.today()}.json` });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
  app.toast(app.t('exported'));
}

async function importFile(app, input) {
  const f = input.files && input.files[0];
  input.value = '';
  if (!f) return;
  if (f.size > MAX_BYTES) return app.toast(app.t('imp_too_big'));
  const before = await backupText(app.db, app.st, Date.now());   // one-step undo (graceful error recovery)
  const r = await restore(app.db, await f.text(), app.index.map((x) => x.id), Date.now());
  if (!r.ok) return app.toast(app.t('imp_' + r.error));
  app.st = r.state;
  if (!app.st.settings.lang) app.st.settings.lang = app.lang;
  if (app.st.settings.exam) await app.setExam(app.st.settings.exam);
  app.toast(app.t(r.from === 'tracker' ? 'imp_tracker' : 'imp_ok', { n: r.reviews }), { label: app.t('undo'), run: async () => {
    const back = await restore(app.db, before, app.index.map((x) => x.id), Date.now());
    if (back.ok) { app.st = back.state; if (app.st.settings.exam) await app.setExam(app.st.settings.exam); app.render(); }
  } });
  app.go(app.st.settings.onboarded ? '#/today' : '#/');
}

