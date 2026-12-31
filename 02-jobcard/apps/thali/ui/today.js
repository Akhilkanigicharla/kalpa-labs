// Kalpa Thali: the Today screen (calorie ring, macro bars, meals) and removing a line with undo.
import { BY_ID } from '../src/foods.js';
import { MEALS, entryNutrients, totals, byMeal, localDate, addDays } from '../src/log.js';
import { foodName } from '../src/i18n.js';
import { state, ui, t, h, svg, save, go, render, flash, tgt, dayEntries, earliestAllowed } from './core.js';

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
export function viewToday() {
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
export function entryLabel(e) {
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
  flash(el, 5000);
}
