// Kalpa Thali: Settings (price and trial, language, theme, food filters, backup, restore, delete all).
import { localDate } from '../src/log.js';
import { priceTable, formatMoney, startTrial, PRO_FEATURES } from '../src/pricing.js';
import { exportJson, importJson, emptyState } from '../src/storage.js';
import { LANGS } from '../src/i18n.js';
import { store, state, replaceState, ui, t, REG, h, save, say, toast, go, render, status } from './core.js';
import { targetCard } from './setup.js';

export function viewSettings() {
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
    try { const next = importJson(await f.text()); next.plan = state.plan; replaceState(next); save(); say(t('restored')); render(); } catch { toast(t('restore_bad')); }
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
        store.clear(); replaceState(emptyState()); ui.view = 'setup'; say(t('deleted')); render();
      }, text: t('delete_all') }),
      h('p', { class: 'muted small', text: t('privacy') }), h('p', { class: 'fine', text: t('disclaimer') }))];
}
function backup() {
  const blob = new Blob([exportJson(state)], { type: 'application/json' });
  const a = h('a', { href: URL.createObjectURL(blob), download: `thali-backup-${localDate()}.json` });
  document.body.append(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}
