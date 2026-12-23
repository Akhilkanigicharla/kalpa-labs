/* Wiring for the internal motion-demo.html only. Shows how a page calls KlMotion. */
(() => {
  'use strict';
  const M = window.KlMotion, $ = (s) => document.querySelector(s);
  $('#copy').addEventListener('click', () => { M.swap('#copyLabel', 'Copied'); setTimeout(() => M.swap('#copyLabel', 'Copy link'), 1600); }, { passive: true });
  $('#win').addEventListener('click', (e) => { M.confetti(e.currentTarget); M.toast('Quest complete'); }, { passive: true });
  $('#mute').addEventListener('click', (e) => { const b = e.currentTarget; b.setAttribute('aria-pressed', b.getAttribute('aria-pressed') === 'true' ? 'false' : 'true'); }, { passive: true });
  $('#save').addEventListener('click', () => { M.check('#saved', false); requestAnimationFrame(() => M.check('#saved')); }, { passive: true });
  $('#emailForm').addEventListener('submit', (e) => {
    e.preventDefault();
    const f = $('#email'), ok = f.value.trim() !== '' && f.checkValidity();
    if (ok) { f.removeAttribute('aria-invalid'); $('#emailErr').textContent = ''; M.toast('You are on the list'); }
    else { $('#emailErr').textContent = 'Please type an email like name@example.com'; M.shake(f); f.focus(); }
  });
  const fill = () => {
    const box = $('#list');
    box.replaceChildren(); box.setAttribute('aria-busy', 'true');
    for (const c of ['line', 'line short']) { const s = document.createElement('div'); s.className = 'kl-m-skel ' + c; box.append(s); }
    setTimeout(() => {
      const ul = document.createElement('ul');
      for (const t of ['Gold rate: updated', 'Kit: 3 new notes', 'Order: paid']) { const li = document.createElement('li'); li.textContent = t; ul.append(li); }
      box.append(ul); M.reveal(box);
    }, 900);
  };
  $('#load').addEventListener('click', fill, { passive: true });
  fill();
  $('#toast').addEventListener('click', () => M.toast('Saved to your list'), { passive: true });
})();
