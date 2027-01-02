// Small copy of the preview that stays in the corner on a phone while the big one is scrolled away, so a change of look is seen at once.
import { $, on, show } from "../../ui/dom.js";
import { app } from "./ctx.js";

let away = false;
// Not on the Route tab: there it would cover the move and remove buttons of the stops.
const wanted = () => away && !!app.plan && !app.exporting && $("panel-route").hidden;
export function drawMini() {
  const box = $("t-mini"),
    big = $("ms-canvas"),
    c = $("t-mini-c");
  if (!box) return;
  show(box, wanted());
  if (!wanted() || !big.width) return;
  const k = Math.min(1, 240 / Math.min(big.width, big.height)),
    w = Math.round(big.width * k),
    h = Math.round(big.height * k);
  if (c.width !== w || c.height !== h) {
    c.width = w;
    c.height = h;
    box.dataset.aspect = big.width > big.height ? "wide" : big.width === big.height ? "square" : "tall";
  }
  c.getContext("2d").drawImage(big, 0, 0, w, h);
}
export function bindMini() {
  if (typeof IntersectionObserver !== "function") return;
  new IntersectionObserver(
    ([e]) => {
      away = !e.isIntersecting;
      drawMini();
    },
    { rootMargin: "-76px 0px 0px" },
  ).observe($("ms-stage"));
  for (const b of document.querySelectorAll("[role=tab]")) on(b, "click", () => setTimeout(drawMini));
  on($("t-mini"), "click", () => {
    $("ms-stage").scrollIntoView({
      block: "center",
      behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
    });
    $("ms-play").focus({ preventScroll: true });
  });
}
