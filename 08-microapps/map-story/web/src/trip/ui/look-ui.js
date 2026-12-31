// Look and Words & sound tabs: simple choices that map one to one onto the trip.
import { LOOKS } from "../looks.js";
import { TRACKS, score } from "../sound.js";
import { $, clear, on, text, toast } from "../../ui/dom.js";
import { app, edit, trip } from "./ctx.js";

const GROUPS = {
  aspect: [["9:16", "Reels, Shorts"], ["4:5", "Feed"], ["1:1", "Square"], ["16:9", "YouTube"]],
  look: Object.entries(LOOKS.looks).map(([k, v]) => [k, v.label]), line: Object.entries(LOOKS.lines).map(([k, v]) => [k, v.label, v.colors]),
  pace: [["calm", "Calm"], ["normal", "Normal"], ["quick", "Quick"]], unit: [["km", "Kilometres"], ["mi", "Miles"]], counter: [["total", "Running total"], ["leg", "Each leg"]], track: Object.entries(TRACKS).map(([k, v]) => [k, v.label]),
};
export function buildLook() {
  for (const [name, list] of Object.entries(GROUPS)) {
    const box = clear($(`g-${name}`));
    for (const [v, label, colors] of list) {
      const l = document.createElement("label"), r = document.createElement("input"), s = document.createElement("span"); r.type = "radio"; r.name = `g-${name}`; r.value = v;
      if (colors) { const c = document.createElement("i"); c.className = "sw"; c.dataset.sw = v; c.setAttribute("aria-hidden", "true"); s.appendChild(c); }
      s.append(name === "aspect" ? `${v} ${label}` : label); l.append(r, s); on(r, "change", () => edit((t) => ({ ...t, [name]: v }))); box.appendChild(l);
    }
  }
  for (const k of ["title", "subtitle", "endTitle"]) on($(`w-${k}`), "input", (e) => edit((t) => ({ ...t, [k]: e.target.value }), `w-${k}`));
  for (const k of ["flags", "intro", "recap", "chimes"]) on($(`c-${k}`), "change", (e) => edit((t) => ({ ...t, [k]: e.target.checked })));
  on($("s-play"), "click", listen);
}
export function fillLook() {
  const t = trip(); for (const name of Object.keys(GROUPS)) for (const r of document.getElementsByName(`g-${name}`)) r.checked = r.value === t[name];
  for (const k of ["title", "subtitle", "endTitle"]) { const e = $(`w-${k}`); if (document.activeElement !== e) e.value = t[k]; } for (const k of ["flags", "intro", "recap", "chimes"]) $(`c-${k}`).checked = t[k];
  stopSound();
}
let ac = null;
export function stopSound() { if (ac) { ac.close().catch(() => {}); ac = null; } text($("s-play"), "Hear it"); }
function listen() {
  if (ac) { stopSound(); return; } const AC = window.AudioContext || window.webkitAudioContext; if (!AC) { toast("This browser can't play sound here."); return; }
  ac = new AC(); const plan = { total: 14, segs: [{ kind: "move", t0: 1, t1: 6 }, { kind: "stay", t0: 6, t1: 7 }, { kind: "recap", t0: 9, t1: 14 }] }; score(ac, plan, { track: trip().track, chimes: trip().chimes }); text($("s-play"), "Stop"); const me = ac; setTimeout(() => { if (ac === me) stopSound(); }, 14200);
}
export { app };
