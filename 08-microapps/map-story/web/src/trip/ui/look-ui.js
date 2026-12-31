// Look and Words & sound tabs: simple choices that map one to one onto the trip.
import { LOOKS } from "../looks.js";
import { TRACKS } from "../sound.js";
import { $, clear, on } from "../../ui/dom.js";
import { edit, trip } from "./ctx.js";
import { fillSound } from "./sound-ui.js";

// The route line's own colours, drawn from the same list the film uses.
function swatch(colors) {
  const c = document.createElement("canvas"),
    g = c.getContext && c.getContext("2d");
  c.className = "sw";
  c.width = 72;
  c.height = 16;
  c.setAttribute("aria-hidden", "true");
  if (g) {
    const f = g.createLinearGradient(0, 0, 72, 0);
    colors.forEach((x, i) => f.addColorStop(i / (colors.length - 1), x));
    g.fillStyle = f;
    g.fillRect(0, 0, 72, 16);
  }
  return c;
}

const GROUPS = {
  aspect: [
    ["9:16", "Reels, Shorts"],
    ["4:5", "Feed"],
    ["1:1", "Square"],
    ["16:9", "YouTube"],
  ],
  look: Object.entries(LOOKS.looks).map(([k, v]) => [k, v.label]),
  line: Object.entries(LOOKS.lines).map(([k, v]) => [k, v.label, v.colors]),
  pace: [
    ["calm", "Calm"],
    ["normal", "Normal"],
    ["quick", "Quick"],
  ],
  unit: [
    ["km", "Kilometres"],
    ["mi", "Miles"],
  ],
  counter: [
    ["total", "Running total"],
    ["leg", "Each leg"],
  ],
  track: Object.entries(TRACKS).map(([k, v]) => [k, v.label]),
};
export function buildLook() {
  for (const [name, list] of Object.entries(GROUPS)) {
    const box = clear($(`g-${name}`));
    for (const [v, label, colors] of list) {
      const l = document.createElement("label"),
        r = document.createElement("input"),
        s = document.createElement("span");
      r.type = "radio";
      r.name = `g-${name}`;
      r.value = v;
      if (colors) s.appendChild(swatch(colors));
      s.append(name === "aspect" ? `${v} ${label}` : label);
      l.append(r, s);
      on(r, "change", () => edit((t) => ({ ...t, [name]: v })));
      box.appendChild(l);
    }
  }
  for (const k of ["title", "subtitle", "endTitle"])
    on($(`w-${k}`), "input", (e) => edit((t) => ({ ...t, [k]: e.target.value }), `w-${k}`));
  for (const k of ["flags", "intro", "recap", "guess", "chimes"])
    on($(`c-${k}`), "change", (e) => edit((t) => ({ ...t, [k]: e.target.checked })));
}
export function fillLook() {
  const t = trip();
  for (const name of Object.keys(GROUPS))
    for (const r of document.getElementsByName(`g-${name}`)) r.checked = r.value === t[name];
  for (const k of ["title", "subtitle", "endTitle"]) {
    const e = $(`w-${k}`);
    if (document.activeElement !== e) e.value = t[k];
  }
  for (const k of ["flags", "intro", "recap", "guess", "chimes"]) $(`c-${k}`).checked = t[k];
  fillSound();
}
