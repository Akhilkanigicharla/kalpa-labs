// A81 live figure: drives the static SVG from BookingModel (no network, no storage). Concatenated into app.js.
(function () {
  "use strict";
  var M = window.BookingModel, fig = document.getElementById("how-booking");
  if (!M || !fig) return;
  var TRAVEL = "__TRAVEL__", s = M.start(), timer = 0, idle = 0;
  var $ = function (q) { return fig.querySelectorAll(q); };
  var still = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function set(el, attr, on) { if (on) el.setAttribute(attr, ""); else el.removeAttribute(attr); }
  function paint(shake) {
    var id = M.STEPS[s.step].id, r = M.readout(s);
    $("[data-move]").forEach(function (g) { var i = +g.getAttribute("data-move"); g.style.transform = s.booked[i] ? TRAVEL : ""; set(g, "data-shut", s.booked[i]); });
    $("[data-slot]").forEach(function (g) { var i = +g.getAttribute("data-slot"); set(g, "data-booked", s.booked[i]); set(g, "data-shake", i === shake); });
    $("[data-bubble]").forEach(function (g) { var b = +g.getAttribute("data-bubble"); set(g, "data-on", s.step >= b && s.step <= 4); });
    $("[data-owner]").forEach(function (g) { set(g, "data-on", id === "owner"); });
    $("[data-bell]").forEach(function (g) { set(g, "data-on", id === "remind"); });
    $(".bk-steps li").forEach(function (li, i) { if (i === s.step) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current"); });
    document.getElementById("bk-en").textContent = r.en;
    document.getElementById("bk-te").textContent = r.te;
  }
  function tick() { if (Date.now() < idle) return; s = M.next(s); paint(-1); }
  function pause() { idle = Date.now() + 6000; }
  document.getElementById("bk-book").addEventListener("click", function () {
    var free = s.booked.indexOf(false); s = M.ask(s, free < 0 ? 0 : free); pause(); paint(-1);
  });
  document.getElementById("bk-again").addEventListener("click", function () {
    var i = s.picked >= 0 ? s.picked : 0; if (!s.booked[i]) s = M.ask(s, i);
    s = M.ask(s, i); pause(); paint(i);
  });
  paint(-1);
  if (still || !("IntersectionObserver" in window)) return;
  new IntersectionObserver(function (e) {
    if (e[0].isIntersecting && !timer) timer = setInterval(tick, 1800);
    if (!e[0].isIntersecting && timer) { clearInterval(timer); timer = 0; }
  }).observe(fig);
})();
