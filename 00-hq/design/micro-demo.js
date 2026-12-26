/* Wiring for micro-demo.html only (internal page). Shows how a page uses KlMicro; no data leaves the page. */
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  let n = 0;
  $('bell-add')?.addEventListener('click', () => KlMicro.ring($('bell'), ++n), { passive: true });
  $('undo-demo')?.addEventListener('click', () => {
    KlMicro.undo('Note deleted', {
      commit: () => { $('undo-log').textContent = 'The note is gone for good.'; },
      undo: () => { $('undo-log').textContent = 'The note is back.'; },
    });
  }, { passive: true });
  document.addEventListener('kl:confirm', () => { $('slide-log').textContent = 'Confirmed once. Sliding again does nothing.'; });
  let days = 4;
  $('streak-up')?.addEventListener('click', () => {
    KlMicro.streak($('streak'), ++days);
    const next = document.querySelector('.kl-i-days > li:not([data-on])');
    if (next) { next.setAttribute('data-on', ''); next.setAttribute('aria-label', next.getAttribute('aria-label').replace('not yet', 'studied')); }
  }, { passive: true });
  document.addEventListener('kl:delete', (e) => {
    const li = e.target, name = li.querySelector('.kl-i-row')?.textContent || 'Item';
    li.classList.add('is-gone');
    setTimeout(() => { li.hidden = true; }, 240);
    KlMicro.undo(`Deleted "${name}"`, {
      undo: () => { li.hidden = false; li.classList.remove('is-gone', 'is-open'); },
      commit: () => li.remove(),
    });
  });
})();
