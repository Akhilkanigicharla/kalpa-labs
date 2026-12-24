// Kalpa Thali: the Progress screen (7-day chart, weight log, GLP-1 diary).
import { series, streak, localDate } from '../src/log.js';
import { state, t, h, svg, save, say, toast, go, render, pro, tgt, field } from './core.js';

export function viewProgress() {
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
