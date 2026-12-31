// Telugu + English strings live in i18n/en.json and i18n/te.json (same keys; tests/i18n.test.js checks it).
// t('key', {n: 3}) fills {n}. A missing Telugu string falls back to English, so a screen never shows a raw key.
export const LANGS = ['en', 'te'];

export function makeT(dicts, lang) {
  const main = dicts[lang] || dicts.en || {};
  const en = dicts.en || {};
  return (key, vars) => {
    const raw = main[key] ?? en[key] ?? key;
    return vars ? raw.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m)) : raw;
  };
}

// Text from the kit in the chosen language: Telugu where the kit has it, else English.
export const examName = (exam, lang) => (lang === 'te' && exam.name_te) || exam.short || exam.name || '';
export const both = (o, lang) => (o ? (lang === 'te' && o.te ? o.te : o.en || '') : '');

// Numbers and dates as the student reads them (Telugu UI keeps Western digits, as Telugu papers and SSC/TGPSC do).
export function fmtDate(day, lang) {
  const [y, m, d] = day.split('-').map(Number);
  return new Date(y, m - 1, d).toLocaleDateString(lang === 'te' ? 'te-IN' : 'en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
}
