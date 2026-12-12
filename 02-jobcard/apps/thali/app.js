// Kalpa Thali: Indian food calorie tracker (offline PWA). All DOM is built with textContent through h(),
// never innerHTML, so food names, AI replies and imported files can't inject markup.
import { FOODS, BY_ID, UNITS } from './src/foods.js';
import { validateProfile, targets, bmi, bmiBand } from './src/nutrition.js';
import { MEALS, OIL, makeEntry, entryNutrients, totals, byMeal, series, streak, mealForHour, localDate, addDays } from './src/log.js';
import { parseMeal } from './src/parse.js';
import { search } from './src/search.js';
import { region, priceTable, formatMoney, planStatus, isPro, startTrial, PRO_FEATURES, FREE_HISTORY_DAYS } from './src/pricing.js';
import { makeStore, browserBackend, exportJson, importJson, emptyState } from './src/storage.js';
import { makeT, foodName, LANGS, SPEECH_LANG } from './src/i18n.js';
import { askAi } from './src/ai.js';

const store = makeStore(browserBackend());
let state = store.load();
let t = makeT(state.prefs.lang);
const ui = { view: state.profile ? 'today' : 'setup', date: localDate(), meal: mealForHour(new Date().getHours()), draft: null, parsed: null, query: '', busy: false, setupPreview: null };
const REG = region({ timeZone: safe(() => Intl.DateTimeFormat().resolvedOptions().timeZone, ''), locale: safe(() => navigator.language, '') });
const $app = document.getElementById('app');
const $live = document.getElementById('live');

// ---------- tiny DOM helpers ----------
function h(tag, attrs = {}, ...kids) {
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
function svg(tag, attrs = {}, ...kids) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  for (const kid of kids.flat(Infinity)) if (kid) el.append(kid);
  return el;
}
function safe(fn, dflt) { try { return fn(); } catch { return dflt; } }
function say(msg) { $live.textContent = ''; requestAnimationFrame(() => { $live.textContent = msg; }); toast(msg); }
let toastTimer;
function toast(msg) {
  let el = document.querySelector('.toast');
  if (!el) { el = h('div', { class: 'toast', role: 'status' }); document.body.append(el); }
  el.textContent = msg; el.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 2200);
}
function save() { if (!store.save(state)) toast(t('storage_off')); }
function go(view) { ui.view = view; ui.draft = null; render(); $app.focus({ preventScroll: true }); window.scrollTo(0, 0); }

// ---------- derived ----------
const status = () => planStatus(state.plan);
const pro = () => isPro(status());
const tgt = () => (state.profile ? targets(state.profile) : null);
const dayEntries = (d) => state.entries.filter((e) => e.date === d);
const earliestAllowed = () => (pro() ? '0000-01-01' : addDays(localDate(), -(FREE_HISTORY_DAYS - 1)));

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

function render() {
  applyTheme(); t = makeT(state.prefs.lang); header();
  const view = { setup: viewSetup, today: viewToday, log: viewLog, progress: viewProgress, settings: viewSettings }[ui.view] || viewToday;
  const notes = [];
  if (!store.persistent) notes.push(h('p', { class: 'note warn', text: t('storage_off') }));
  if (!navigator.onLine) notes.push(h('p', { class: 'note', text: t('offline') }));
  $app.replaceChildren(h('div', { class: 'view' }, notes, view()));
}

// ---------- setup ----------
function field(label, input, err) {
  return h('label', { class: 'field' }, h('span', { text: label }), input, err ? h('small', { class: 'err', text: t(err) }) : null);
}
function radioRow(name, options, value) {
  return h('div', { class: 'seg', role: 'radiogroup' }, options.map(([v, label]) => h('label', { class: 'seg-o' },
    h('input', { type: 'radio', name, value: v, checked: v === value }), h('span', { text: label }))));
}
function viewSetup() {
  const p = ui.setupForm || state.profile || { sex: '', activity: 'light', goal: 'lose' };
  const errs = ui.setupErrors || {};
  const form = h('form', { class: 'card stack', novalidate: true, onsubmit: (ev) => {
    ev.preventDefault();
    const fd = new FormData(form);
    const raw = { age: fd.get('age'), heightCm: fd.get('height'), weightKg: fd.get('weight'), sex: fd.get('sex'), activity: fd.get('activity'),
      goal: fd.get('goal'), glp1: fd.get('glp1') === 'on', pregnant: fd.get('pregnant') === 'on' };
    const r = validateProfile(raw);
    ui.setupForm = raw;
    if (!r.ok) { ui.setupErrors = r.errors; ui.setupPreview = null; render(); const first = $app.querySelector('.err'); first?.scrollIntoView({ block: 'center' }); return; }
    ui.setupErrors = null; ui.setupPreview = r.profile; render();
    $app.querySelector('.target-card')?.scrollIntoView({ block: 'start', behavior: 'smooth' });
  } },
  h('h1', { text: t('setup_title') }), h('p', { class: 'muted', text: t('setup_intro') }),
  h('div', { class: 'grid2' },
    field(t('age'), h('input', { name: 'age', inputmode: 'numeric', autocomplete: 'off', maxlength: 3, value: p.age ?? '', 'aria-invalid': !!errs.age }), errs.age),
    field(t('weight'), h('input', { name: 'weight', inputmode: 'decimal', maxlength: 5, value: p.weightKg ?? '', 'aria-invalid': !!errs.weightKg }), errs.weightKg)),
  field(t('height'), h('input', { name: 'height', inputmode: 'decimal', maxlength: 5, value: p.heightCm ?? '', 'aria-invalid': !!errs.heightCm }), errs.heightCm),
  h('fieldset', {}, h('legend', { text: t('sex') }), radioRow('sex', [['female', t('female')], ['male', t('male')]], p.sex), errs.sex ? h('small', { class: 'err', text: t(errs.sex) }) : null),
  h('fieldset', {}, h('legend', { text: t('activity') }), radioRow('activity', ['sedentary', 'light', 'moderate', 'active'].map((k) => [k, t(k)]), p.activity)),
  h('fieldset', {}, h('legend', { text: t('goal') }), radioRow('goal', ['lose', 'maintain', 'gain'].map((k) => [k, t(k)]), p.goal)),
  h('label', { class: 'check' }, h('input', { type: 'checkbox', name: 'glp1', checked: !!p.glp1 }), h('span', { text: t('glp1_q') })),
  h('label', { class: 'check' }, h('input', { type: 'checkbox', name: 'pregnant', checked: !!p.pregnant }), h('span', { text: t('pregnant_q') })),
  h('button', { class: 'btn primary', type: 'submit', text: t('see_target') }));
  const out = [form];
  if (ui.setupPreview) out.push(targetCard(ui.setupPreview, true));
  out.push(h('p', { class: 'fine', text: t('disclaimer') }));
  return out;
}
function targetCard(profile, withStart) {
  const tg = targets(profile);
  const b = bmi(profile);
  return h('section', { class: 'card target-card stack', 'aria-live': 'polite' },
    h('p', { class: 'big' }, h('b', { text: tg.kcal.toLocaleString() }), ' kcal'),
    h('ul', { class: 'facts' },
      h('li', {}, t('protein'), h('b', { text: `${tg.protein} g` })), h('li', {}, t('carbs'), h('b', { text: `${tg.carbs} g` })),
      h('li', {}, t('fat'), h('b', { text: `${tg.fat} g` })), h('li', {}, t('fibre'), h('b', { text: `${tg.fibre} g` })),
      h('li', {}, t('bmi'), h('b', { text: `${b} · ${t('bmi_' + bmiBand(b))}` })), h('li', {}, t('maintain_kcal'), h('b', { text: `${tg.maintain} kcal` }))),
    tg.notes.map((n) => h('p', { class: 'note', text: t(n) })),
    withStart ? h('button', { class: 'btn primary', onclick: () => { state.profile = profile; ui.setupPreview = null; ui.setupForm = null; save(); go('today'); }, text: t('start') }) : null);
}

// ---------- today ----------
function ring(eaten, goal) {
  const r = 52, c = 2 * Math.PI * r, frac = Math.min(1, goal ? eaten / goal : 0);
  const over = eaten > goal;
  return svg('svg', { viewBox: '0 0 120 120', class: 'ring' + (over ? ' over' : ''), 'aria-hidden': 'true' },
    svg('circle', { cx: 60, cy: 60, r, class: 'ring-bg' }),
    svg('circle', { cx: 60, cy: 60, r, class: 'ring-fg', 'stroke-dasharray': `${(frac * c).toFixed(1)} ${c.toFixed(1)}`, transform: 'rotate(-90 60 60)' }));
}
function bar(label, val, goal, unit = 'g') {
  const pct = Math.min(100, goal ? Math.round((val / goal) * 100) : 0);
  const fill = h('span', { class: 'bar-fill' }); fill.style.width = `${pct}%`;
  return h('div', { class: 'bar' }, h('div', { class: 'bar-top' }, h('span', { text: label }), h('b', { text: `${val} / ${goal} ${unit}` })),
    h('div', { class: 'bar-track', role: 'progressbar', 'aria-valuemin': 0, 'aria-valuemax': goal, 'aria-valuenow': val, 'aria-label': label }, fill));
}
function viewToday() {
  const tg = tgt();
  const list = dayEntries(ui.date);
  const tot = totals(list);
  const left = tg.kcal - tot.kcal;
  const isToday = ui.date === localDate();
  const canBack = addDays(ui.date, -1) >= earliestAllowed();
  const dateLabel = isToday ? t('today') : new Date(`${ui.date}T12:00:00`).toLocaleDateString(state.prefs.lang === 'en' ? 'en-IN' : `${state.prefs.lang}-IN`, { weekday: 'short', day: 'numeric', month: 'short' });
  const nav = h('div', { class: 'daynav' },
    h('button', { class: 'icon', 'aria-label': t('prev_day'), disabled: !canBack, onclick: () => { ui.date = addDays(ui.date, -1); render(); } }, '‹'),
    h('h1', { text: dateLabel }),
    h('button', { class: 'icon', 'aria-label': t('next_day'), disabled: isToday, onclick: () => { ui.date = addDays(ui.date, 1); render(); } }, '›'));
  const summary = h('section', { class: 'card summary' },
    h('div', { class: 'ring-wrap' }, ring(tot.kcal, tg.kcal),
      h('div', { class: 'ring-txt' }, h('b', { text: Math.abs(left).toLocaleString() }), h('small', { text: left >= 0 ? t('kcal_left') : t('kcal_over') }))),
    h('div', { class: 'bars' }, bar(t('protein'), tot.p, tg.protein), bar(t('carbs'), tot.c, tg.carbs), bar(t('fat'), tot.f, tg.fat), bar(t('fibre'), tot.fib, tg.fibre)),
    h('p', { class: 'muted small' }, `${t('eaten')} ${tot.kcal} · ${t('target')} ${tg.kcal} kcal`));
  const meals = byMeal(list);
  const mealCards = MEALS.map((m) => {
    const mt = totals(meals[m]);
    return h('section', { class: 'card meal' },
      h('div', { class: 'meal-h' }, h('h2', { text: t(m) }), h('span', { class: 'muted', text: mt.kcal ? `${mt.kcal} kcal` : '' }),
        h('button', { class: 'btn small', 'aria-label': `${t('add')} · ${t(m)}`, onclick: () => { ui.meal = m; go('log'); } }, '+ ', t('add'))),
      meals[m].length ? h('ul', { class: 'entries' }, meals[m].map(entryRow)) : h('p', { class: 'muted small', text: t('empty_meal') }));
  });
  const out = [nav, summary];
  if (!list.length && isToday) out.push(h('p', { class: 'note', text: t('empty_day') }));
  if (state.profile.glp1) out.push(h('p', { class: 'note', text: t('glp1_tip') }));
  out.push(...mealCards, h('p', { class: 'fine', text: t('approx') }));
  return out;
}
function entryLabel(e) {
  const food = e.foodId ? BY_ID.get(e.foodId) : null;
  const name = food ? foodName(food, state.prefs.lang) : e.name;
  const amount = e.unit === 'g' ? `${e.foodId ? e.qty : e.grams} g` : `${e.qty} ${t('unit_' + e.unit)}`;
  return { name, amount };
}
function entryRow(e) {
  const n = entryNutrients(e) || { kcal: 0, p: 0 };
  const { name, amount } = entryLabel(e);
  return h('li', {},
    h('div', { class: 'e-main' }, h('b', { text: name }), h('small', { class: 'muted', text: `${amount}${e.oil !== 'home' && e.foodId && BY_ID.get(e.foodId).tags.includes('oil') ? ' · ' + t('oil_' + e.oil) : ''}${e.source === 'ai' || e.source === 'photo' ? ' · AI' : ''}` })),
    h('span', { class: 'e-kcal', text: `${n.kcal}` }),
    h('button', { class: 'icon del', 'aria-label': `${t('remove')} ${name}`, onclick: () => removeEntry(e.id) }, '×'));
}
function removeEntry(id) {
  const i = state.entries.findIndex((e) => e.id === id);
  if (i < 0) return;
  const [gone] = state.entries.splice(i, 1);
  save(); render();
  // Undo instead of a confirm dialog: deleting one line is cheap to reverse.
  const el = document.querySelector('.toast') || h('div', { class: 'toast', role: 'status' });
  if (!el.isConnected) document.body.append(el);
  el.replaceChildren(document.createTextNode(`${t('remove')}: ${entryLabel(gone).name} `), h('button', { class: 'link', onclick: () => { state.entries.push(gone); save(); render(); el.classList.remove('show'); } }, 'Undo'));
  el.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 5000);
}

// ---------- log ----------
function addEntries(items, source) {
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
function viewLog() {
  const mealSel = h('div', { class: 'seg', role: 'radiogroup', 'aria-label': t('meal') }, MEALS.map((m) => h('label', { class: 'seg-o' },
    h('input', { type: 'radio', name: 'meal', value: m, checked: ui.meal === m, onchange: () => { ui.meal = m; } }), h('span', { text: t(m) }))));
  if (ui.draft) return [mealSel, portionPicker(ui.draft)];
  const ta = h('textarea', { id: 'say', rows: 2, maxlength: 300, placeholder: t('say_hint'), 'aria-label': t('say_or_type') });
  ta.value = ui.sayText || '';
  ta.addEventListener('input', () => { ui.sayText = ta.value; });
  const read = () => { ui.sayText = ta.value; ui.parsed = parseMeal(ta.value); ui.parsedSource = ui.parsedSource || 'voice'; render(); };
  const sayCard = h('section', { class: 'card stack' }, h('h2', { text: t('say_or_type') }), ta,
    h('div', { class: 'row' },
      h('button', { class: 'btn', type: 'button', onclick: () => listen(ta) }, '🎙 ', t('speak')),
      h('button', { class: 'btn primary', type: 'button', onclick: read, text: t('read_meal') }),
      h('label', { class: 'btn file' }, '📷 ', t('photo'), h('input', { type: 'file', accept: 'image/*', capture: 'environment', class: 'sr', onchange: (ev) => photo(ev.target.files?.[0]) }))),
    ui.parsed ? parsedPreview(ui.parsed) : null);
  const q = h('input', { type: 'search', placeholder: t('search_food'), 'aria-label': t('search_food'), value: ui.query, autocomplete: 'off', maxlength: 60 });
  const results = h('ul', { class: 'results', 'aria-live': 'polite' });
  const fill = () => {
    const found = ui.query ? search(ui.query, { veg: state.prefs.veg, vrat: state.prefs.vrat })
      : state.recent.map((id) => BY_ID.get(id)).filter(Boolean);
    results.replaceChildren(...(found.length ? found.map(resultRow) : ui.query ? [h('li', { class: 'muted', text: t('no_results') })] : []));
  };
  let deb;
  q.addEventListener('input', () => { clearTimeout(deb); deb = setTimeout(() => { ui.query = q.value; fill(); }, 120); });
  fill();
  const searchCard = h('section', { class: 'card stack' }, h('h2', { text: ui.query ? t('add_food') : t('recent') }), q, results,
    h('details', {}, h('summary', { text: t('custom_food') }), customForm()));
  return [mealSel, sayCard, searchCard];
}
function resultRow(f) {
  const kcal = Math.round((f.per100.kcal * (f.units[f.unit] || UNITS[f.unit])) / 100);
  return h('li', {}, h('button', { class: 'result', onclick: () => { ui.draft = { foodId: f.id, qty: 1, unit: f.unit, oil: 'home' }; render(); } },
    h('span', {}, h('b', { text: foodName(f, state.prefs.lang) }), state.prefs.lang !== 'en' ? h('small', { class: 'muted', text: ` ${f.names.en}` }) : null),
    h('small', { class: 'muted', text: `${kcal} kcal / 1 ${t('unit_' + f.unit)}` })));
}
function stepper(value, onChange, label) {
  const steps = [0.25, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
  const out = h('output', { text: String(value), 'aria-live': 'polite' });
  const set = (v) => { onChange(v); out.textContent = String(v); };
  return h('div', { class: 'stepper', role: 'group', 'aria-label': label },
    h('button', { type: 'button', class: 'icon', 'aria-label': '−', onclick: () => { const i = steps.findIndex((s) => s >= value); value = steps[Math.max(0, (i < 0 ? steps.length : i) - 1)]; set(value); } }, '−'),
    out,
    h('button', { type: 'button', class: 'icon', 'aria-label': '+', onclick: () => { value = steps.find((s) => s > value) ?? Math.min(50, value + 1); set(value); } }, '+'));
}
function portionPicker(d) {
  const f = BY_ID.get(d.foodId);
  const units = Object.keys(f.units);
  const live = h('p', { class: 'big' });
  const upd = () => { const n = entryNutrients({ foodId: f.id, qty: d.qty, unit: d.unit, oil: d.oil }); live.textContent = `${n.kcal} kcal · ${t('protein')} ${n.p} g · ${n.grams} g`; };
  const isG = () => d.unit === 'g';
  const gramsInput = h('input', { inputmode: 'numeric', maxlength: 4, value: isG() ? d.qty : '', 'aria-label': t('unit_g') });
  gramsInput.addEventListener('input', () => { const v = Number(gramsInput.value); if (Number.isFinite(v) && v > 0 && v <= 3000) { d.qty = v; upd(); } });
  upd();
  return h('section', { class: 'card stack' },
    h('h2', { text: foodName(f, state.prefs.lang) }),
    h('p', { class: 'muted small', text: `${f.per100.kcal} kcal / 100 g` }),
    h('div', { class: 'seg', role: 'radiogroup', 'aria-label': t('qty') }, units.map((u) => h('label', { class: 'seg-o' },
      h('input', { type: 'radio', name: 'unit', value: u, checked: d.unit === u, onchange: () => { d.unit = u; d.qty = u === 'g' ? (f.units[f.unit] || 100) : 1; render(); } }),
      h('span', { text: u === 'g' ? t('unit_g') : `${t('unit_' + u)} (${f.units[u]} g)` })))),
    isG() ? field(t('unit_g'), gramsInput) : stepper(d.qty, (v) => { d.qty = v; upd(); }, t('qty')),
    f.tags.includes('oil') ? h('div', { class: 'seg', role: 'radiogroup', 'aria-label': t('oil') }, Object.keys(OIL).map((o) => h('label', { class: 'seg-o' },
      h('input', { type: 'radio', name: 'oil', value: o, checked: d.oil === o, onchange: () => { d.oil = o; upd(); } }), h('span', { text: t('oil_' + o) })))) : null,
    live,
    h('div', { class: 'row' }, h('button', { class: 'btn', onclick: () => { ui.draft = null; render(); }, text: t('back') }),
      h('button', { class: 'btn primary', onclick: () => { if (addEntries([d], 'manual')) { say(`${t('added')}: ${foodName(f, state.prefs.lang)}`); ui.draft = null; ui.date = ui.date || localDate(); go('today'); } }, text: t('add') })));
}
function parsedPreview(p) {
  const items = p.items.map((it) => ({ ...it, oil: it.oil || p.oil }));
  const lis = items.map((it, i) => {
    const n = it.foodId ? entryNutrients({ foodId: it.foodId, qty: it.qty, unit: it.unit, oil: it.oil }) : entryNutrients({ per100: it.per100, grams: it.grams });
    const name = it.foodId ? foodName(BY_ID.get(it.foodId), state.prefs.lang) : it.name;
    const amount = it.foodId ? (it.unit === 'g' ? `${it.qty} g` : `${it.qty} ${t('unit_' + it.unit)}`) : `${it.grams} g`;
    return h('li', {}, h('div', { class: 'e-main' }, h('b', { text: name }), h('small', { class: 'muted', text: `${amount}${it.ai ? ' · ' + t('ai_note') : ''}` })),
      h('span', { class: 'e-kcal', text: String(n?.kcal ?? '?') }),
      it.foodId ? h('button', { class: 'icon', 'aria-label': `${t('change')} ${name}`, onclick: () => { ui.draft = { foodId: it.foodId, qty: it.qty, unit: it.unit, oil: it.oil }; p.items.splice(i, 1); render(); } }, '✎') : null,
      h('button', { class: 'icon del', 'aria-label': `${t('remove')} ${name}`, onclick: () => { p.items.splice(i, 1); render(); } }, '×'));
  });
  const box = h('div', { class: 'stack' });
  if (items.length) box.append(h('h3', { text: t('found') }), h('ul', { class: 'entries' }, lis));
  if (p.unknown.length) {
    box.append(h('p', { class: 'note' }, `${t('not_found')} ${p.unknown.join(', ')}`),
      h('button', { class: 'btn', disabled: ui.busy, onclick: () => aiFill(p), text: pro() ? t('ask_ai') : `${t('ask_ai')} · ${t('pro_only')}` }));
  }
  if (items.length) box.append(h('button', { class: 'btn primary', onclick: () => {
    const n = addEntries(items, ui.parsedSource === 'photo' ? 'photo' : items.some((x) => x.ai) ? 'ai' : 'voice');
    ui.parsed = null; ui.sayText = ''; ui.parsedSource = null; say(`${t('added')}: ${n}`); go('today');
  }, text: `${t('add_all')} (${totals(items.map((it) => (it.foodId ? { foodId: it.foodId, qty: it.qty, unit: it.unit, oil: it.oil } : { per100: it.per100, grams: it.grams }))).kcal} kcal)` }));
  return box;
}
async function aiFill(p) {
  if (!pro()) { go('settings'); toast(t('pro_only')); return; }
  ui.busy = true; say(t('ai_busy')); render();
  const r = await askAi({ text: p.unknown.join(', '), lang: state.prefs.lang });
  ui.busy = false;
  if (!r.ok) { toast(t('ai_failed')); render(); return; }
  p.items.push(...r.items); p.unknown = []; render();
}
async function photo(file) {
  if (!file) return;
  if (!pro()) { go('settings'); toast(t('pro_only')); return; }
  ui.busy = true; say(t('ai_busy'));
  const dataUrl = await shrink(file).catch(() => null);
  if (!dataUrl) { ui.busy = false; toast(t('ai_failed')); return; }
  const r = await askAi({ image: dataUrl, lang: state.prefs.lang });
  ui.busy = false;
  if (!r.ok) { toast(t('ai_failed')); return; }
  ui.parsed = { items: r.items, unknown: [], oil: 'home' }; ui.parsedSource = 'photo'; render();
}
/** Resize a photo on the phone to ≤ 768 px JPEG before upload: smaller, faster, and strips EXIF location. */
function shrink(file) {
  return new Promise((resolve, reject) => {
    if (!/^image\//.test(file.type) || file.size > 15e6) return reject(new Error('type'));
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const s = Math.min(1, 768 / Math.max(img.width, img.height));
      const c = document.createElement('canvas'); c.width = Math.round(img.width * s); c.height = Math.round(img.height * s);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); URL.revokeObjectURL(url);
      resolve(c.toDataURL('image/jpeg', 0.75));
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error('img')); };
    img.src = url;
  });
}
function listen(ta) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { toast(t('no_mic')); ta.focus(); return; }
  try {
    const rec = new SR();
    rec.lang = SPEECH_LANG[state.prefs.lang] || 'en-IN'; rec.interimResults = false; rec.maxAlternatives = 1;
    rec.onresult = (ev) => { const said = ev.results[0][0].transcript; ta.value = (ta.value ? ta.value + ', ' : '') + said; ui.sayText = ta.value; ui.parsed = parseMeal(ta.value); ui.parsedSource = 'voice'; render(); };
    rec.onerror = () => toast(t('no_mic'));
    rec.start(); say(t('listening'));
  } catch { toast(t('no_mic')); }
}
function customForm() {
  const name = h('input', { maxlength: 60, autocomplete: 'off' });
  const kcal = h('input', { inputmode: 'decimal', maxlength: 4 });
  const grams = h('input', { inputmode: 'decimal', maxlength: 4, value: '100' });
  const err = h('small', { class: 'err', 'aria-live': 'polite' });
  return h('form', { class: 'stack', novalidate: true, onsubmit: (ev) => {
    ev.preventDefault();
    const n = addEntries([{ name: name.value, per100: { kcal: Number(kcal.value), p: 0, c: 0, f: 0, fib: 0 }, grams: Number(grams.value) }], 'custom');
    if (!n) { err.textContent = `${t('food_name')} · ${t('kcal_per100')} (0–900) · ${t('grams_eaten')} (1–3000)`; return; }
    say(`${t('added')}: ${name.value}`); go('today');
  } }, field(t('food_name'), name), h('div', { class: 'grid2' }, field(t('kcal_per100'), kcal), field(t('grams_eaten'), grams)), err,
  h('button', { class: 'btn', type: 'submit', text: t('add') }));
}

// ---------- progress ----------
function viewProgress() {
  const tg = tgt();
  const today = localDate();
  const days = series(state.entries, today, 7);
  const max = Math.max(tg.kcal * 1.3, ...days.map((d) => d.kcal), 1);
  const W = 320, H = 150, bw = 30, gap = (W - 7 * bw) / 8;
  const goalY = H - 20 - ((tg.kcal / max) * (H - 30));
  const chart = svg('svg', { viewBox: `0 0 ${W} ${H}`, class: 'chart', role: 'img', 'aria-label': `${t('week')}: ${days.map((d) => d.kcal).join(', ')} kcal` },
    days.map((d, i) => {
      const bh = (d.kcal / max) * (H - 30);
      const x = gap + i * (bw + gap);
      const label = svg('text', { x: x + bw / 2, y: H - 4, 'text-anchor': 'middle', class: 'ax' }); label.textContent = new Date(`${d.date}T12:00:00`).toLocaleDateString('en-IN', { weekday: 'narrow' });
      return [svg('rect', { x, y: H - 20 - bh, width: bw, height: Math.max(0, bh), rx: 5, class: d.kcal > tg.kcal ? 'b over' : 'b' }), label];
    }),
    svg('line', { x1: 0, x2: W, y1: goalY, y2: goalY, class: 'goal' }));
  const logged = days.filter((d) => d.logged);
  const avg = logged.length ? Math.round(logged.reduce((s, d) => s + d.kcal, 0) / logged.length) : 0;
  const pdays = days.filter((d) => d.logged && d.p >= tg.protein).length;
  const out = [h('h1', { text: t('progress') }),
    h('section', { class: 'card stack' }, h('h2', { text: t('week') }), chart,
      h('ul', { class: 'facts' }, h('li', {}, t('avg'), h('b', { text: `${avg} kcal` })), h('li', {}, t('protein_days'), h('b', { text: `${pdays} / 7` })),
        h('li', {}, t('streak'), h('b', { text: String(streak(state.entries, today)) })))),
    weightCard()];
  out.push(state.profile.glp1 ? (pro() ? glp1Card() : lockedCard('pro_glp1')) : null);
  return out;
}
function weightCard() {
  const inp = h('input', { inputmode: 'decimal', maxlength: 5, 'aria-label': t('weight') });
  const last = state.weights.slice(-6).reverse();
  return h('section', { class: 'card stack' }, h('h2', { text: t('weight_log') }),
    h('form', { class: 'row', novalidate: true, onsubmit: (ev) => {
      ev.preventDefault();
      const kg = Number(String(inp.value).replace(',', '.'));
      if (!(kg >= 30 && kg <= 250)) { toast(t('err_weight')); return; }
      const d = localDate();
      state.weights = state.weights.filter((w) => w.date !== d).concat({ date: d, kg: Math.round(kg * 10) / 10 });
      state.profile.weightKg = Math.round(kg * 10) / 10; save(); say(`${t('weight')}: ${kg} kg`); render();
    } }, inp, h('button', { class: 'btn primary', type: 'submit', text: t('add_weight') })),
    last.length ? h('ul', { class: 'facts' }, last.map((w) => h('li', {}, w.date, h('b', { text: `${w.kg} kg` })))) : null);
}
function glp1Card() {
  const med = h('input', { maxlength: 40, 'aria-label': t('med'), value: state.glp1.at(-1)?.med || '' });
  const dose = h('input', { maxlength: 30, 'aria-label': t('dose'), value: state.glp1.at(-1)?.dose || '' });
  const effects = ['fine', 'nausea', 'low_appetite', 'constipation', 'tired'];
  const chosen = new Set();
  return h('section', { class: 'card stack' }, h('h2', { text: t('glp1_diary') }), h('p', { class: 'muted small', text: t('glp1_tip') }),
    h('div', { class: 'grid2' }, field(t('med'), med), field(t('dose'), dose)),
    h('fieldset', {}, h('legend', { text: t('effects') }), h('div', { class: 'seg' }, effects.map((e) => h('label', { class: 'seg-o' },
      h('input', { type: 'checkbox', onchange: (ev) => (ev.target.checked ? chosen.add(e) : chosen.delete(e)) }), h('span', { text: t(e) }))))),
    h('button', { class: 'btn primary', onclick: () => { state.glp1.push({ date: localDate(), med: med.value.slice(0, 40), dose: dose.value.slice(0, 30), effects: [...chosen], note: '' }); save(); say(t('added')); render(); }, text: t('save') }),
    h('ul', { class: 'facts' }, state.glp1.slice(-5).reverse().map((g) => h('li', {}, `${g.date} · ${g.med} ${g.dose}`, h('b', { text: g.effects.map(t).join(', ') })))));
}
function lockedCard(key) {
  return h('section', { class: 'card stack locked' }, h('h2', { text: t(key) }), h('p', { class: 'muted', text: t('pro_only') }),
    h('button', { class: 'btn', onclick: () => go('settings'), text: t('plan') }));
}

// ---------- settings ----------
function viewSettings() {
  const st = status();
  const pt = priceTable(REG);
  const planLine = st.tier === 'free' ? t('free') : `${t(st.tier)} · ${st.daysLeft} ${t('days_left')}`;
  const priceCard = h('section', { class: 'card stack price' },
    h('h2', { text: t('price_title') }),
    h('div', { class: 'prices' },
      h('div', { class: 'p-box' }, h('b', { text: formatMoney(pt.monthly, REG) }), h('small', { text: t('per_month') })),
      h('div', { class: 'p-box best' }, h('b', { text: formatMoney(pt.yearly, REG) }), h('small', { text: `${t('per_year')} · ${t('save_pct')} ${pt.save}%` }))),
    h('ul', { class: 'ticks' }, PRO_FEATURES.map((k) => h('li', { text: t(k) }))),
    h('p', { class: 'muted small', text: t('free_has') }),
    h('p', {}, h('b', { text: `${t('plan')}: ${planLine}` })),
    st.tier === 'free' && !st.trialUsed ? h('button', { class: 'btn primary', onclick: () => { state.plan = startTrial(state.plan); save(); say(t('trial')); render(); }, text: t('start_trial') }) : null,
    st.trialUsed ? h('p', { class: 'note', text: t('trial_used') }) : null,
    h('p', { class: 'muted small', text: t('pay_soon') }));
  const langSel = h('div', { class: 'seg', role: 'radiogroup', 'aria-label': t('language') }, LANGS.map(([k, label]) => h('label', { class: 'seg-o' },
    h('input', { type: 'radio', name: 'lang', value: k, checked: state.prefs.lang === k, onchange: () => { state.prefs.lang = k; save(); render(); } }), h('span', { text: label }))));
  const themeSel = h('div', { class: 'seg', role: 'radiogroup', 'aria-label': t('theme') }, [['auto', t('auto')], ['light', t('light_t')], ['dark', t('dark_t')]].map(([k, label]) => h('label', { class: 'seg-o' },
    h('input', { type: 'radio', name: 'theme', value: k, checked: state.prefs.theme === k, onchange: () => { state.prefs.theme = k; save(); render(); } }), h('span', { text: label }))));
  const toggle = (key, label) => h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: !!state.prefs[key], onchange: (ev) => { state.prefs[key] = ev.target.checked; save(); } }), h('span', { text: label }));
  const fileIn = h('input', { type: 'file', accept: 'application/json,.json', class: 'sr', onchange: async (ev) => {
    const f = ev.target.files?.[0]; if (!f) return;
    try { const next = importJson(await f.text()); next.plan = state.plan; state = next; save(); say(t('restored')); render(); } catch { toast(t('restore_bad')); }
  } });
  return [h('h1', { text: t('settings') }), priceCard,
    h('section', { class: 'card stack' }, h('h2', { text: t('language') }), langSel, h('h2', { text: t('theme') }), themeSel,
      toggle('veg', t('veg_only')), toggle('vrat', t('vrat_mode')),
      h('button', { class: 'btn', onclick: () => { ui.setupForm = null; ui.setupPreview = null; go('setup'); }, text: t('setup_title') })),
    state.profile ? targetCard(state.profile, false) : null,
    h('section', { class: 'card stack' },
      h('button', { class: 'btn', onclick: backup, text: t('backup') }),
      h('label', { class: 'btn' }, t('restore'), fileIn),
      h('button', { class: 'btn danger', onclick: () => {
        if (!window.confirm(t('delete_confirm'))) return;
        store.clear(); state = emptyState(); ui.view = 'setup'; say(t('deleted')); render();
      }, text: t('delete_all') }),
      h('p', { class: 'muted small', text: t('privacy') }), h('p', { class: 'fine', text: t('disclaimer') }))];
}
function backup() {
  const blob = new Blob([exportJson(state)], { type: 'application/json' });
  const a = h('a', { href: URL.createObjectURL(blob), download: `thali-backup-${localDate()}.json` });
  document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}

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
