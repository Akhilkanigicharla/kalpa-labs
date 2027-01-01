// Kalpa Thali shared UI core: state, the tiny DOM helpers and the small widgets every screen uses.
// All DOM is built with textContent through h(), never innerHTML, so food names, AI replies and imported files can't inject markup.
import { targets } from '../src/nutrition.js';
import { makeEntry, mealForHour, localDate, addDays } from '../src/log.js';
import { region, planStatus, isPro, FREE_HISTORY_DAYS } from '../src/pricing.js';
import { makeStore, browserBackend } from '../src/storage.js';
import { makeT } from '../src/i18n.js';

export const store = makeStore(browserBackend());
// state is one object for the app's life; replaceState() swaps its contents (restore, delete all) so every module sees the change.
export const state = store.load();
export function replaceState(next) { for (const k of Object.keys(state)) delete state[k]; Object.assign(state, next); }
let tr = makeT(state.prefs.lang);
export const t = (...a) => tr(...a);
export function setLang(lang) { tr = makeT(lang); }
export const ui = { view: state.profile ? 'today' : 'setup', date: localDate(), meal: mealForHour(new Date().getHours()), draft: null, parsed: null, query: '', busy: false, setupPreview: null };
export const REG = region({ timeZone: safe(() => Intl.DateTimeFormat().resolvedOptions().timeZone, ''), locale: safe(() => navigator.language, '') });
export const $app = document.getElementById('app');
const $live = document.getElementById('live');
let renderView = () => {};
export function onRender(fn) { renderView = fn; }
export function render() { renderView(); }

// ---------- tiny DOM helpers ----------
export function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const kid of kids.flat(Infinity)) if (kid != null && kid !== false) el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  return el;
}
export function svg(tag, attrs = {}, ...kids) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  for (const kid of kids.flat(Infinity)) if (kid) el.append(kid);
  return el;
}
export function safe(fn, dflt) { try { return fn(); } catch { return dflt; } }
export function say(msg) { $live.textContent = ''; requestAnimationFrame(() => { $live.textContent = msg; }); toast(msg); }
let toastTimer;
/** Show the shared toast element for ms milliseconds (one timer, so a new toast replaces the old one). */
export function flash(el, ms) { el.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), ms); }
export function toast(msg) {
  let el = document.querySelector('.toast');
  if (!el) { el = h('div', { class: 'toast', role: 'status' }); document.body.append(el); }
  el.textContent = msg; flash(el, 2200);
}
export function save() { if (!store.save(state)) toast(t('storage_off')); }
export function go(view) { ui.view = view; ui.draft = null; render(); $app.focus({ preventScroll: true }); window.scrollTo(0, 0); }

// ---------- derived ----------
export const status = () => planStatus(state.plan);
export const pro = () => isPro(status());
export const tgt = () => (state.profile ? targets(state.profile) : null);
export const dayEntries = (d) => state.entries.filter((e) => e.date === d);
export const earliestAllowed = () => (pro() ? '0000-01-01' : addDays(localDate(), -(FREE_HISTORY_DAYS - 1)));

// ---------- shared widgets ----------
export function field(label, input, err) {
  return h('label', { class: 'field' }, h('span', { text: label }), input, err ? h('small', { class: 'err', text: t(err) }) : null);
}
export function radioRow(name, options, value) {
  return h('div', { class: 'seg', role: 'radiogroup' }, options.map(([v, label]) => h('label', { class: 'seg-o' },
    h('input', { type: 'radio', name, value: v, checked: v === value }), h('span', { text: label }))));
}
export function stepper(value, onChange, label) {
  const steps = [0.25, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
  const out = h('output', { text: String(value), 'aria-live': 'polite' });
  const set = (v) => { onChange(v); out.textContent = String(v); };
  return h('div', { class: 'stepper', role: 'group', 'aria-label': label },
    h('button', { type: 'button', class: 'icon', 'aria-label': '−', onclick: () => { const i = steps.findIndex((s) => s >= value); value = steps[Math.max(0, (i < 0 ? steps.length : i) - 1)]; set(value); } }, '−'),
    out,
    h('button', { type: 'button', class: 'icon', 'aria-label': '+', onclick: () => { value = steps.find((s) => s > value) ?? Math.min(50, value + 1); set(value); } }, '+'));
}
export function addEntries(items, source) {
  let n = 0;
  for (const it of items) {
    try {
      const e = it.foodId ? makeEntry({ foodId: it.foodId, qty: it.qty, unit: it.unit, meal: ui.meal, oil: it.oil || 'home', date: ui.date, source })
        : makeEntry({ name: it.name, per100: it.per100, grams: it.grams, meal: ui.meal, date: ui.date, source, qty: 1 });
      state.entries.push(e); n++;
      if (it.foodId) state.recent = [it.foodId, ...state.recent.filter((x) => x !== it.foodId)].slice(0, 12);
    } catch { /* bad row: skipped, the user sees it was not added */ }
  }
  save();
  return n;
}
