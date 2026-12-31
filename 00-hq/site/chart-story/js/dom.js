// Small DOM helpers. Text always goes in with textContent (never innerHTML), so names from a file or a live source can't
// become markup (engineering rows: XSS sinks).
export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

// h('button', { class: 'btn', onclick: fn, 'aria-label': 'Undo' }, 'Undo')
export function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else if (k === 'text') el.textContent = String(v);
    else if (k === 'value') el.value = v;
    else if (k === 'checked' || k === 'disabled' || k === 'hidden' || k === 'selected') el[k] = !!v;
    else if (k === 'dataset') Object.assign(el.dataset, v);
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const kid of kids.flat()) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

export function clear(el) { while (el.firstChild) el.firstChild.remove(); return el; }

// Toasts in one polite live region. An action button (Undo) is optional; toasts leave after 6 s or on Close.
let toastBox = null;
export function toast(text, { action, onAction, kind = 'info', ms = 6000 } = {}) {
  toastBox ||= document.getElementById('toasts');
  if (!toastBox) return;
  const t = h('div', { class: `toast ${kind}`, role: kind === 'error' ? 'alert' : 'status' }, h('span', { text }));
  const close = () => { t.classList.add('out'); setTimeout(() => t.remove(), 220); };
  if (action) t.append(h('button', { type: 'button', class: 'btn sm', onclick: () => { close(); onAction && onAction(); } }, action));
  t.append(h('button', { type: 'button', class: 'x', 'aria-label': 'Close message', onclick: close }, '×'));
  toastBox.append(t);
  while (toastBox.children.length > 3) toastBox.firstChild.remove();
  setTimeout(close, ms);
}

export const reduced = () => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

// Ask before something that can't be undone with one tap. Uses <dialog> where it exists.
export function confirmBox(title, body, yes = 'Yes', no = 'Cancel') {
  return new Promise((resolve) => {
    const dlg = document.getElementById('confirm');
    if (!dlg || typeof dlg.showModal !== 'function') { resolve(window.confirm(`${title}\n\n${body}`)); return; }
    $('#confirm-title', dlg).textContent = title;
    $('#confirm-body', dlg).textContent = body;
    const y = $('#confirm-yes', dlg), n = $('#confirm-no', dlg);
    y.textContent = yes; n.textContent = no;
    const done = (v) => { dlg.close(); y.onclick = n.onclick = null; resolve(v); };
    y.onclick = () => done(true); n.onclick = () => done(false);
    dlg.addEventListener('cancel', () => done(false), { once: true });
    dlg.showModal();
    n.focus();
  });
}

// Save a Blob as a file (download attribute; works without leaving the page).
export function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = h('a', { href: url, download: name, hidden: true });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}

export function bytes(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(0)} KB`;
  return `${(n / 1024 / 1024).toFixed(1)} MB`;
}

export function clock(s) {
  const t = Math.max(0, Math.round(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`;
}
