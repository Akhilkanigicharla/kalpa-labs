/* grove-demo.html only (internal) */
(function () {
  'use strict';
  var pick = document.querySelector('.pick'), list = document.getElementById('steps'), n = 2;
  pick.addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) return;
    Array.prototype.forEach.call(pick.querySelectorAll('button'), function (x) { x.setAttribute('aria-pressed', String(x === b)); });
  }, { passive: true });
  document.getElementById('go').addEventListener('click', function () { n = n > 3 ? 1 : n + 1; window.KlGrove.step(list, n); }, { passive: true });
})();
