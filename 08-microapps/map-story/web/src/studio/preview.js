// Preview and timeline: canvas size, drawing, playback, scene list with reorder, issues list, tabs, undo and redo.

import { insertScene, moveScene } from "../state/history.js";
import { newId, warnings } from "../story/schema.js";
import { $, clear, clock, clone, on, show, text, toast } from "../ui/dom.js";
import { sceneLabel, splitView } from "../ui/view-spec.js";
import { app, canvas, edit, scene, story } from "./ctx.js";
import { fillEditor } from "./editor.js";

export function sizeCanvas() {
  const r = canvas.getBoundingClientRect();
  if (!r.width) return;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  let W = Math.round(r.width * dpr), H = Math.round(r.height * dpr);
  const short = Math.min(W, H);
  if (short > 720) { const k = 720 / short; W = Math.round(W * k); H = Math.round(H * k); }
  if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
}
export let lastLabel = -1;
export function draw() {
  if (!app.compiled || !app.render) return;
  const info = app.render(canvas.getContext("2d"), app.compiled, app.t, { W: canvas.width, H: canvas.height, watermark: !app.pro.pro });
  $("ms-scrub").value = String(app.t);
  text($("ms-time"), `${clock(app.t)} / ${clock(app.compiled.total)}`);
  if (info.scene !== lastLabel) {
    lastLabel = info.scene;
    const s = story().scenes[info.scene];
    canvas.setAttribute("aria-label", `Video preview, scene ${info.scene + 1} of ${story().scenes.length}${s && s.subtitle ? ": " + s.subtitle : ""}`);
  }
}
export function play(onOff) {
  app.playing = onOff;
  $("ms-play").setAttribute("aria-pressed", String(onOff));
  $("ms-play").setAttribute("aria-label", onOff ? "Pause" : "Play");
  cancelAnimationFrame(app.raf);
  if (!onOff) return;
  if (app.t >= app.compiled.total - 0.05) app.t = 0;
  let last = performance.now();
  const step = (now) => {
    if (!app.playing) return;
    app.t += Math.min(0.1, (now - last) / 1000);
    last = now;
    if (app.t >= app.compiled.total) {
      if (app.loop) app.t = 0;
      else { app.t = app.compiled.total; draw(); play(false); return; }
    }
    draw();
    app.raf = requestAnimationFrame(step);
  };
  app.raf = requestAnimationFrame(step);
}
export function seekScene(i) {
  const s = app.compiled.scenes[i];
  if (s) app.t = s.start + Math.max(0, Math.min(s.duration * 0.85, s.duration - 0.05));
}
export function select(i, { seek = true, focus = false } = {}) {
  app.sel = Math.max(0, Math.min(i, story().scenes.length - 1));
  if (seek) seekScene(app.sel);
  renderTimeline();
  revealScene();
  fillEditor();
  draw();
  if (focus) { const b = $("ms-timeline").children[app.sel]; if (b) b.querySelector(".tl-pick").focus(); }
}

// ---------- timeline ----------
export let dragFrom = -1;
export function renderTimeline() {
  const ol = $("ms-timeline"), had = ol.contains(document.activeElement) ? document.activeElement.className : "";
  const bad = new Set(app.compiled.issues.map((x) => x.scene));
  clear(ol);
  story().scenes.forEach((s, i) => {
    const li = clone("t-scene"), pick = li.querySelector(".tl-pick");
    text(li.querySelector(".tl-n"), i + 1);
    text(li.querySelector(".tl-text"), sceneLabel(s, i));
    text(li.querySelector(".tl-dur"), `${s.duration.toFixed(1)} s`);
    pick.setAttribute("aria-label", `Scene ${i + 1}: ${sceneLabel(s, i)}, ${s.duration.toFixed(1)} seconds${bad.has(i) ? ", needs a fix" : ""}`);
    if (i === app.sel) { li.setAttribute("aria-current", "true"); pick.setAttribute("aria-current", "true"); }
    if (bad.has(i)) li.classList.add("bad");
    on(pick, "click", () => select(i));
    on(pick, "keydown", (e) => {
      if (e.altKey && (e.key === "ArrowUp" || e.key === "ArrowDown")) { e.preventDefault(); move(i, e.key === "ArrowUp" ? -1 : 1, true); }
    });
    const up = li.querySelector(".tl-up"), down = li.querySelector(".tl-down");
    up.disabled = i === 0; down.disabled = i === story().scenes.length - 1;
    up.setAttribute("aria-label", `Move scene ${i + 1} up`); down.setAttribute("aria-label", `Move scene ${i + 1} down`);
    on(up, "click", () => move(i, -1)); on(down, "click", () => move(i, 1));
    // Mouse drag to reorder (touch uses the arrows: HTML drag and drop does not work with fingers)
    li.draggable = true;
    on(li, "dragstart", (e) => { dragFrom = i; li.classList.add("drag"); e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", String(i)); });
    on(li, "dragend", () => { li.classList.remove("drag"); dragFrom = -1; });
    on(li, "dragover", (e) => { if (dragFrom >= 0) { e.preventDefault(); li.classList.add("over"); } });
    on(li, "dragleave", () => li.classList.remove("over"));
    on(li, "drop", (e) => { e.preventDefault(); li.classList.remove("over"); if (dragFrom >= 0 && dragFrom !== i) move(dragFrom, i - dragFrom); });
    ol.appendChild(li);
  });
  if (had) {
    const cur = ol.children[app.sel], want = cur && cur.querySelector("." + had.split(" ").pop());
    if (cur) (want && !want.disabled ? want : cur.querySelector(".tl-pick")).focus({ preventScroll: true });
  }
}
// Keeps the chosen scene visible inside the list only (never scrolls the page while someone types below it).
export function revealScene() {
  const ol = $("ms-timeline"), cur = ol.children[app.sel];
  if (!cur) return;
  const top = cur.offsetTop - ol.offsetTop, bottom = top + cur.offsetHeight;
  if (top < ol.scrollTop) ol.scrollTop = top;
  else if (bottom > ol.scrollTop + ol.clientHeight) ol.scrollTop = bottom - ol.clientHeight;
}
export function move(i, by, keepFocus = false) {
  const to = Math.max(0, Math.min(story().scenes.length - 1, i + by));
  if (to === i) return;
  app.sel = to;
  edit((st) => moveScene(st, i, to));
  seekScene(to); draw();
  if (keepFocus) select(to, { seek: false, focus: true });
  toast(`Moved scene ${i + 1} to place ${to + 1}.`, { action: "Undo", onAction: undo });
}
export function addScene() {
  const prev = scene(), v = splitView(prev.view);
  const s = { id: newId(), duration: 4, view: { from: v.to == null ? "world" : v.to, to: v.to == null ? "world" : v.to }, subtitle: "" };
  app.sel = app.sel + 1;
  edit((st) => insertScene(st, app.sel, s));
  select(app.sel);
  $("f-view").focus();
  $("f-view").select();
}

export function renderIssues() {
  const ul = clear($("ms-issues"));
  const all = [...app.compiled.issues.map((x) => ({ ...x, bad: true })), ...warnings(story())];
  for (const it of all.slice(0, 8)) {
    const li = document.createElement("li");
    if (it.bad) li.className = "bad";
    const span = document.createElement("span");
    span.textContent = (it.scene >= 0 ? `Scene ${it.scene + 1}: ` : "") + it.msg;
    li.appendChild(span);
    if (it.scene >= 0) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "btn"; b.textContent = "Fix";
      b.setAttribute("aria-label", `Go to scene ${it.scene + 1}`);
      on(b, "click", () => { tab("scenes"); select(it.scene); const f = { view: "f-view", highlight: "f-hl-new", pins: "s-pins", routes: "s-routes", subtitle: "f-sub", duration: "f-dur" }[it.field]; const el = f && $(f); if (el) { if (el.tagName === "DETAILS") { el.open = true; el.querySelector("input,button").focus(); } else el.focus(); } });
      li.appendChild(b);
    }
    ul.appendChild(li);
  }
}


// ---------- tabs, undo ----------
export function tab(which) {
  for (const t of ["scenes", "story"]) {
    const b = $("tab-" + t), sel = t === which;
    b.setAttribute("aria-selected", String(sel)); b.tabIndex = sel ? 0 : -1;
    show($("panel-" + t), sel);
  }
}
export const undo = () => { const i = app.sel; app.hist.undo(); select(Math.min(i, story().scenes.length - 1), { seek: false }); };
export const redo = () => { const i = app.sel; app.hist.redo(); select(Math.min(i, story().scenes.length - 1), { seek: false }); };
