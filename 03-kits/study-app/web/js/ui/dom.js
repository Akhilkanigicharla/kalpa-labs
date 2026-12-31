// Tiny DOM helpers. Text always goes in as text (never innerHTML), so kit text or a backup file cannot inject markup.
export function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k === 'text') el.textContent = v;
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const kid of kids.flat(Infinity)) if (kid != null && kid !== false) el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  return el;
}

export const btn = (label, onclick, cls = 'btn', more = {}) => h('button', { type: 'button', class: cls, onclick, ...more }, label);
export const link = (label, href, cls = 'btn', more = {}) => h('a', { href, class: cls, ...more }, label);

export function mount(root, ...kids) {
  root.replaceChildren(...kids.flat(Infinity).filter(Boolean));
  root.removeAttribute('aria-busy');
}

let toastTimer = 0;
export function toast(msg, action) {
  const el = document.getElementById('toast');
  el.replaceChildren(...[h('span', null, msg), action ? btn(action.label, () => { el.hidden = true; action.run(); }, 'btn ghost small') : null].filter(Boolean));
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, action ? 10000 : 4000);
}

// A dialog that needs a typed word before a destructive action (destructive-action protection, UX pattern 19).
export function confirmTyped({ title, body, word, yes, no, onYes, t }) {
  const dlg = document.getElementById('dlg');
  const input = h('input', { type: 'text', id: 'confirmWord', autocomplete: 'off', autocapitalize: 'characters', 'aria-describedby': 'confirmHelp' });
  const go = btn(yes, async () => {
    if (input.value.trim().toUpperCase() !== word) { input.setAttribute('aria-invalid', 'true'); input.focus(); return; }
    dlg.close(); await onYes();
  }, 'btn danger');
  dlg.replaceChildren(h('form', { method: 'dialog', class: 'dlg-in', onsubmit: (e) => e.preventDefault() },
    h('h2', { id: 'dlgTitle' }, title), h('p', null, body),
    h('label', { for: 'confirmWord' }, t('type_word', { word })), input,
    h('p', { id: 'confirmHelp', class: 'muted small' }, t('type_word_help')),
    h('div', { class: 'row' }, btn(no, () => dlg.close(), 'btn ghost'), go)));
  dlg.showModal();
  input.focus();
}

export function choice(name, options, value, onpick) {
  return h('div', { class: 'chips', role: 'radiogroup' }, options.map(([v, label]) =>
    h('button', { type: 'button', class: 'chip' + (String(v) === String(value) ? ' on' : ''), role: 'radio', 'aria-checked': String(String(v) === String(value)),
      'data-name': name, 'data-v': v, onclick: () => onpick(v) }, label)));
}

export function bar(pct, label) {
  const p = Math.max(0, Math.min(100, Math.round(pct)));
  const fill = h('i');
  fill.style.transform = `translateX(${p - 100}%)`;   // CSSOM, not a style attribute: the CSP allows no inline styles
  return h('div', { class: 'bar', role: 'img', 'aria-label': label + ': ' + p + '%' }, fill);
}
