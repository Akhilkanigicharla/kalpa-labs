// Phone Veil match code (SAS) drawn on a canvas, so the 4 digits are never page text; the aria-label spells them for
// screen readers (the shared screen's owner is the one who must compare them).
import { spell } from "./strings.js";

export function drawSas(h, L, host, code) {
  const c = h("canvas", { class: "pv-sas", role: "img", "aria-label": L.sasName(spell(code)), width: "220", height: "64" });
  try {
    const ctx = c.getContext && c.getContext("2d");
    if (ctx) {
      const dpr = (typeof devicePixelRatio === "number" && devicePixelRatio) || 1;
      c.width = 220 * dpr; c.height = 64 * dpr; ctx.scale(dpr, dpr);
      ctx.fillStyle = getComputedStyle(host).color || "#1E2A1F";
      ctx.font = "600 40px ui-monospace, Menlo, monospace";
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(String(code).split("").join(" "), 110, 34);
    }
  } catch (e) { /* no canvas: the aria-label still carries it */ }
  return c;
}
