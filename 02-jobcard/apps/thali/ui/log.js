// Kalpa Thali: the Log screen (say or type a meal, search, portion picker, parsed-meal preview).
import { BY_ID, UNITS } from '../src/foods.js';
import { MEALS, OIL, entryNutrients, totals, localDate } from '../src/log.js';
import { parseMeal } from '../src/parse.js';
import { search } from '../src/search.js';
import { foodName } from '../src/i18n.js';
import { state, ui, t, h, say, go, render, pro, field, stepper, addEntries } from './core.js';
import { listen, photo, aiFill, customForm } from './capture.js';

export function viewLog() {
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
