// Turns a clean story into timed, resolved scenes the renderer can draw: camera paths, region objects, pin points, route lines.
// Names that can't be found become issues ({scene, field, msg}) with suggestions, and are left out of the drawing.

import { ASPECTS } from "./schema.js";
import { keyOf, namesIn } from "./names.js";
import { fit, flyPath, easeInOut, clamp01, routeLine } from "../geo/project.js";

const PUSH = 0.06; // a still camera pushes in 6% so the frame never feels frozen (same as the skill)

// One line for each name the map doesn't know, however often the story uses it.
function missing(world) {
  const seen = new Map();
  const add = (scene, field, name) => {
    const k = `${field === "highlight" ? "r" : "p"}:${keyOf(name)}`, had = seen.get(k);
    if (had) { if (!had.scenes.includes(scene)) had.scenes.push(scene); return; }
    const sug = world.suggest(name), region = field === "highlight" && world.place(name);
    const why = region ? `"${name}" can't light up: only countries and Indian states do.` : `We can't find "${name}" on the map.`;
    seen.set(k, { scene, scenes: [scene], field, name, close: sug, msg: why + (sug.length ? ` Did you mean ${sug.join(", ")}?` : region ? "" : " Check the spelling, or add the country after a comma.") });
  };
  return { list: () => [...seen.values()], region: (i, name) => add(i, "highlight", name),
    // A spec that didn't resolve: name every part the map doesn't know.
    spec: (i, field, v) => { for (const n of namesIn(v)) if (!world.knows(n)) add(i, field, n); } };
}

// The part of a camera spec that does resolve, so one unknown stop doesn't send the camera out to the whole world.
const known = (spec, world) => (spec && spec.fit ? { fit: spec.fit.filter((s) => world.view(s)) } : "world");

export function compile(story, world) {
  const aspect = ASPECTS[story.aspect] || 9 / 16;
  world.extra = story.places || {};
  const miss = missing(world);
  const box = (i, field, spec) => { const b = world.view(spec); if (!b) miss.spec(i, field, spec); return b || world.view(known(spec, world)) || world.view("world"); };
  let t0 = 0;
  const scenes = story.scenes.map((s, i) => {
    const v = s.view;
    let cam;
    if (v && typeof v === "object" && !Array.isArray(v) && "to" in v) {
      const a = fit(box(i, "view", v.from), aspect), b = fit(box(i, "view", v.to), aspect);
      const path = flyPath(a, b);
      cam = (local) => path(easeInOut(clamp01(local / (s.duration * 0.9))));
      cam.end = b;
    } else {
      const c = fit(box(i, "view", v), aspect);
      cam = (local) => ({ ...c, w: c.w * (1 - PUSH * easeInOut(clamp01(local / s.duration))) });
      cam.end = { ...c, w: c.w * (1 - PUSH) };
    }
    const highlight = (s.highlight || []).map((h) => {
      const r = world.region(h.region);
      if (!r) miss.region(i, h.region);
      return r ? { ...h, r } : null;
    }).filter(Boolean);
    const pins = (s.pins || []).map((p) => {
      const pt = world.place(p.place);
      if (!pt) miss.spec(i, "pins", p.place);
      const label = p.label != null ? p.label : typeof p.place === "string" ? p.place : "";
      return pt ? { ...p, pt, label } : null;
    }).filter(Boolean);
    const routes = (s.routes || []).map((r) => {
      const stops = [r.from, ...(r.via || []), r.to].map((x) => world.place(x));
      if (stops.some((x) => !x)) { for (const x of [r.from, ...(r.via || []), r.to]) miss.spec(i, "routes", x); return null; }
      return { ...r, line: routeLine(stops) };
    }).filter(Boolean);
    const out = { ...s, index: i, start: t0, cam, highlight, pins, routes };
    t0 += s.duration;
    return out;
  });
  return { story, aspect, scenes, total: t0, issues: miss.list() };
}

// Which scene is showing at time t (seconds from the start), and how far into it.
export function sceneAt(c, t) {
  const tt = Math.max(0, Math.min(t, c.total - 1e-6));
  for (const s of c.scenes) if (tt < s.start + s.duration) return { s, local: tt - s.start };
  const last = c.scenes[c.scenes.length - 1];
  return { s: last, local: last.duration };
}

// Fade-in factor for an element that appears at `at` seconds into its scene.
export const appear = (local, at, len = 0.45) => clamp01((local - at) / len);
