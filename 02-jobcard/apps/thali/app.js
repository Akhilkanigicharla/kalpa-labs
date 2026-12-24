// Kalpa Thali: Indian food calorie tracker (offline PWA). All DOM is built with textContent through h(),
// never innerHTML, so food names, AI replies and imported files can't inject markup.
// Screens live in ui/ (one job per file); this file draws the header and routes between them.
import { FOODS } from './src/foods.js';
import { streak, localDate } from './src/log.js';
import { parseMeal } from './src/parse.js';
import { store, state, ui, t, setLang, $app, h, safe, go, render, onRender } from './ui/core.js';
import { viewSetup } from './ui/setup.js';
import { viewToday } from './ui/today.js';
import { viewLog } from './ui/log.js';
import { viewProgress } from './ui/progress.js';
import { viewSettings } from './ui/settings.js';

// ---------- chrome ----------
function applyTheme() {
  const th = state.prefs.theme;
  if (th === 'auto') document.documentElement.removeAttribute('data-theme'); else document.documentElement.setAttribute('data-theme', th);
  document.documentElement.lang = state.prefs.lang;
}
function header() {
  const s = streak(state.entries, localDate());
  const chip = document.getElementById('streak');
  chip.textContent = s > 1 ? `${s} ${t('streak')}` : '';
  document.getElementById('brand-name').textContent = t('app');
  document.getElementById('brand-sub').textContent = t('tagline');
  const tabs = document.getElementById('tabs');
  tabs.hidden = !state.profile;
  for (const b of tabs.querySelectorAll('button')) {
    const v = b.dataset.view;
    b.querySelector('span').textContent = t(v);
    b.setAttribute('aria-current', ui.view === v ? 'page' : 'false');
  }
}
onRender(() => {
  applyTheme(); setLang(state.prefs.lang); header();
  const view = { setup: viewSetup, today: viewToday, log: viewLog, progress: viewProgress, settings: viewSettings }[ui.view] || viewToday;
  const notes = [];
  if (!store.persistent) notes.push(h('p', { class: 'note warn', text: t('storage_off') }));
  if (!navigator.onLine) notes.push(h('p', { class: 'note', text: t('offline') }));
  $app.replaceChildren(h('div', { class: 'view' }, notes, view()));
});
// ---------- boot ----------
document.getElementById('tabs').addEventListener('click', (ev) => {
  const b = ev.target.closest('button[data-view]');
  if (!b) return;
  if (b.dataset.view === 'today') ui.date = localDate();
  go(b.dataset.view);
});
document.getElementById('brand').addEventListener('click', () => { if (state.profile) { ui.date = localDate(); go('today'); } });
window.addEventListener('online', render);
window.addEventListener('offline', render);
// WhatsApp replies link here as #say=<meal>: open Log with the meal read and ready to add.
function fromHash() {
  const m = location.hash.match(/^#say=(.{1,900})$/);
  if (!m || !state.profile) return;
  const text = safe(() => decodeURIComponent(m[1]), '').replace(/[\u0000-\u001f<>]/g, ' ').slice(0, 300);
  history.replaceState(null, '', location.pathname + location.search);
  if (!text) return;
  ui.view = 'log'; ui.sayText = text; ui.parsed = parseMeal(text); ui.parsedSource = 'chat';
}
fromHash();
window.addEventListener('hashchange', () => { fromHash(); render(); });
render();
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});
export const _debug = { FOODS };
