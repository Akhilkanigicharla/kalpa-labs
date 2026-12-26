// Kalpa Thali: ways in besides search: the AI helper, a meal photo, the phone mic and a custom food.
import { parseMeal } from '../src/parse.js';
import { SPEECH_LANG } from '../src/i18n.js';
import { askAi } from '../src/ai.js';
import { state, ui, t, h, say, toast, go, render, pro, field, addEntries } from './core.js';

export async function aiFill(p) {
  if (!pro()) { go('settings'); toast(t('pro_only')); return; }
  ui.busy = true; say(t('ai_busy')); render();
  const r = await askAi({ text: p.unknown.join(', '), lang: state.prefs.lang });
  ui.busy = false;
  if (!r.ok) { toast(t('ai_failed')); render(); return; }
  p.items.push(...r.items); p.unknown = []; render();
}
export async function photo(file) {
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
export function listen(ta) {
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
export function customForm() {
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
