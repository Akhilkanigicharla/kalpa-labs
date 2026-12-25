// Small UI helpers for app.js: escaping, icons, the checks list and file saving.
import { summary } from './quality.mjs';

const $ = id => document.getElementById(id);
export const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const range = r => (r ? `${r.min} to ${r.max}` : null);
export const icon = d => `<svg class="i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
export const ICON_OK = icon('<circle cx="12" cy="12" r="8.5"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/>');
export const ICON_WARN = icon('<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5"/><path d="M12 16h.01"/>');
export const ICON_DOWN = icon('<path d="M6 9l6 6 6-6"/>');

export function drawChecks(reasons) {
  const ic = { pass: '✓', warn: '!', fail: '✗', info: 'i' }, word = { pass: 'passed', warn: 'look at', fail: 'fix', info: 'note' };
  $('checks').innerHTML = reasons.map(r =>
    `<li class="${esc(r.level)}"><span class="ic" aria-label="${esc(word[r.level])}">${esc(ic[r.level])}</span><span>${esc(r.msg)}${r.fix ? `<span class="fix">${esc(r.fix)}</span>` : ''}</span></li>`).join('');
  const sum = summary(reasons);
  $('checkSum').textContent = sum.text;
  $('checkSum').className = sum.ok ? 'sum ok' : 'sum';
  const lab = $('savePhoto').querySelector('.kl-m-swap') || $('savePhoto'); lab.textContent = ''; lab.append(Object.assign(document.createElement('span'), { textContent: sum.ok ? 'Save photo (JPG)' : 'Save anyway (JPG)' }));
}
export const toBlob = (c, q) => new Promise(r => c.toBlob(r, 'image/jpeg', q));
export function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}
export const jpg = async (c, q) => { const b = await toBlob(c, q); if (!b) throw new Error('no-jpeg'); return b; };
