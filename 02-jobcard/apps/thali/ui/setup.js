// Kalpa Thali: first-run profile form and the daily target card.
import { validateProfile, targets, bmi, bmiBand } from '../src/nutrition.js';
import { state, ui, t, $app, h, save, go, render, field, radioRow } from './core.js';

export function viewSetup() {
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
export function targetCard(profile, withStart) {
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
