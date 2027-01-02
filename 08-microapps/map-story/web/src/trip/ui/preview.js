// The live preview: one canvas, the same scene code as the export, redrawn on every change and while playing.
import { TripScene } from "../scene.js";
import { ASPECTS } from "../model.js";
import { flagNow, country } from "../flags.js";
import { $, clock, on, show, text, toast } from "../../ui/dom.js";
import { app, trip } from "./ctx.js";
import { drawMini } from "./mini.js";
import { fillSound, soundTime, startSound, stopSound } from "./sound-ui.js";

let raf = 0,
  last = 0,
  waiting = 0;
const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

export function frame(aspect, wide) {
  const a = ASPECTS[aspect] || 9 / 16;
  return a >= 1 ? { W: Math.round((wide * a) / 2) * 2, H: wide } : { W: wide, H: Math.round(wide / a / 2) * 2 };
}
export function startScene() {
  const c = $("ms-canvas"),
    { W, H } = frame(trip().aspect, previewWidth());
  c.width = W;
  c.height = H;
  app.scene = new TripScene({
    canvas: c,
    loadTile: app.assets.tile,
    flags: flagNow,
    countries: country,
    photos: (id) => app.photos.get(id) || null,
    maxZoom: app.maxZoom,
    onLoad: () => {
      if (!app.playing) draw();
    },
  });
  $("ms-canvas").addEventListener("webglcontextlost", (e) => e.preventDefault());
}
const previewWidth = () =>
  Math.min(720, Math.max(360, Math.round(($("ms-stage").clientWidth || 360) * Math.min(2, devicePixelRatio || 1))));

// Puts new legs on stage and keeps the play head where it was.
export function stage() {
  const t = trip(),
    ok = t.stops.length > 1 && app.legs.length === t.stops.length - 1 && app.legs.some(Boolean);
  $("ms-stage").dataset.aspect = t.aspect;
  show($("t-empty"), !ok);
  for (const id of ["ms-play", "ms-scrub", "ms-export-open"]) $(id).disabled = !ok;
  if (!ok) {
    app.plan = null;
    drawMini();
    play(false);
    text($("ms-time"), "0:00 / 0:00");
    return;
  }
  const { W, H } = frame(t.aspect, previewWidth());
  app.scene.size(W, H);
  app.scene.set(t, app.legs);
  app.plan = app.scene.plan;
  app.t = Math.min(app.t, app.plan.total);
  $("ms-scrub").max = app.plan.total.toFixed(2);
  draw();
  fillSound();
}
export function draw() {
  if (!app.plan || waiting) return;
  waiting = requestAnimationFrame(() => {
    waiting = 0;
    if (!app.plan) return;
    const st = app.scene.draw(app.t, { mark: app.pro.pro ? "" : "Made with Kalpa Map Story", sharp: 1.6 });
    drawMini();
    $("ms-stage").setAttribute("aria-busy", "false");
    show($("t-loading"), st.missing > 2 && !app.playing);
    const s = $("ms-scrub");
    if (document.activeElement !== s || app.playing) s.value = app.t;
    s.setAttribute("aria-valuetext", clock(app.t));
    text($("ms-time"), `${clock(app.t)} / ${clock(app.plan.total)}`);
    const stops = trip().stops,
      a = stops[st.leg],
      b = stops[st.leg + 1];
    $("ms-canvas").setAttribute(
      "aria-label",
      st.kind === "recap"
        ? "Closing view of the whole trip"
        : a && b
          ? `${a.name} to ${b.name}, ${Math.round(st.km)} kilometres so far`
          : "Opening view",
    );
  });
}
export function seek(t) {
  app.t = Math.max(0, Math.min(app.plan ? app.plan.total : 0, t));
  draw();
}
// quiet: the film that starts by itself when the page opens; browsers only allow sound after a tap.
const sound = (on) => {
  app.quiet = !on;
  const b = $("ms-sound");
  b.setAttribute("aria-pressed", String(on));
  b.setAttribute("aria-label", on ? "Sound on" : "Sound off");
  if (on && app.playing) startSound();
  else stopSound();
};
export function play(yes = !app.playing, { quiet = false } = {}) {
  yes = yes && !!app.plan;
  if (yes === app.playing) return;
  app.playing = yes;
  const b = $("ms-play");
  b.setAttribute("aria-pressed", String(yes));
  b.setAttribute("aria-label", yes ? "Pause" : "Play");
  cancelAnimationFrame(raf);
  if (!yes) {
    stopSound();
    draw();
    return;
  }
  if (app.t >= app.plan.total - 0.05) app.t = 0;
  last = performance.now();
  sound(!quiet && !app.muted);
  const loop = (now) => {
    if (!app.playing || !app.plan) return;
    const s = soundTime();
    app.t = s ?? app.t + Math.min(0.1, (now - last) / 1000);
    last = now;
    if (app.t >= app.plan.total) {
      if ($("ms-loop").getAttribute("aria-pressed") === "true" && !still()) {
        app.t = 0;
        if (!app.quiet) startSound();
      } else {
        app.t = app.plan.total;
        play(false);
        return;
      }
    }
    draw();
    raf = requestAnimationFrame(loop);
  };
  raf = requestAnimationFrame(loop);
}
// Jump to the moment stop i is reached.
export function showStop(i) {
  if (!app.plan) return;
  const s = app.plan.segs.find((q) => q.kind === "stay" && q.leg === i - 1) || app.plan.segs[0];
  play(false);
  seek(s.t0 + 0.3);
}
export function bindPreview() {
  on($("ms-play"), "click", () => play());
  on($("ms-scrub"), "input", (e) => {
    play(false);
    seek(+e.target.value);
  });
  on($("ms-sound"), "click", () => {
    app.muted = !app.quiet;
    sound(!app.muted);
  });
  on($("ms-loop"), "click", (e) => {
    const b = e.currentTarget;
    b.setAttribute("aria-pressed", String(b.getAttribute("aria-pressed") !== "true"));
  });
  on(document, "visibilitychange", () => {
    if (document.hidden) play(false);
  });
  let w = 0;
  if (typeof ResizeObserver === "function")
    new ResizeObserver(() => {
      const n = previewWidth();
      if (Math.abs(n - w) > 40 && !app.exporting) {
        w = n;
        if (app.plan) stage();
      }
    }).observe($("ms-stage"));
  on(window, "offline", () => toast("You're offline. Your trip is still saved here; map pictures load when you're back."));
}
