// Map Story Studio: the page at /map-story/. Wires the static markup in 00-hq/site/map-story/index.html to the story model,
// the live preview, autosave, the exporter, live data and the Pro check. Everything runs in the buyer's browser; the only
// network calls are our own origin (/map-story/data/*, /map-story/api/data, /apps/api/unlock, /apps/api/restore).
// The parts live in ./studio/ (one job a file): ctx, projects, preview, editor, story-ui, pro, export.

import { INDICATORS } from "./data/live.js";
import { World } from "./geo/world.js";
import { createRenderer } from "./render/frame.js";
import { createAutosave } from "./state/autosave.js";
import { createHistory } from "./state/history.js";
import { openStore, persist } from "./state/idb.js";
import { compile, sceneAt } from "./story/compile.js";
import { fromTemplate } from "./story/templates.js";
import { $, clock, isTyping, on, option, show, text } from "./ui/dom.js";
import { LAST, app, ls, stage } from "./studio/ctx.js";
import { bindScene, fillEditor, recheck, updateSceneMeta } from "./studio/editor.js";
import { bindExport, carryOn } from "./studio/export.js";
import { bindPay, finishPayment } from "./studio/pay.js";
import { addScene, draw, play, redo, renderTimeline, select, sizeCanvas, tab, undo } from "./studio/preview.js";
import { renderIssues } from "./studio/issues.js";
import { findPlaces, offers } from "./studio/places.js";
import { bindPro, openPro, refreshPro } from "./studio/pro.js";
import { newProject, openProject, saveState } from "./studio/projects.js";
import { bindDialogs, bindStory, fillStory, openList } from "./studio/story-ui.js";

// ---------- loading ----------
async function loadWorld() {
  const r = await fetch("/map-story/data/world-v1.json", { signal: AbortSignal.timeout ? AbortSignal.timeout(25000) : undefined });
  if (!r.ok) throw new Error(`map data answered ${r.status}`);
  return new World(await r.json());
}
async function loadFonts() {
  try {
    const serif = new FontFace("MS Serif", "url(/map-story/fonts/NotoSerif-Bold.ttf)", { weight: "700" });
    document.fonts.add(serif);
    await Promise.race([Promise.all([serif.load(), document.fonts.load('600 20px "IBM Plex Sans"'), document.fonts.load('700 20px "IBM Plex Sans"'),
      document.fonts.load('600 20px "Noto Sans Telugu"', "తెలుగు"), document.fonts.load('600 20px "Noto Sans Devanagari"', "हिन्दी")]),
    new Promise((r) => setTimeout(r, 4000))]);
  } catch { /* fallback fonts still draw */ }
}

async function boot() {
  stage.setAttribute("aria-busy", "true");
  show($("ms-error"), false);
  try {
    const [world] = await Promise.all([loadWorld(), loadFonts()]);
    app.world = world;
  } catch (e) {
    console.warn("map-story: the map could not load", e && e.message);
    text($("ms-error-text"), navigator.onLine === false ? "You're offline, so the map can't load. Connect and try again." : "The map could not load. Please try again.");
    show($("ms-error"), true);
    return;
  }
  app.render = createRenderer({ world: app.world, makePath: () => new Path2D(), makeCanvas: (w, h) => Object.assign(document.createElement("canvas"), { width: w, height: h }) });
  fillDatalists();
  bindOffers();
  app.store = await openStore();
  if (app.store.kind === "memory") text($("d-list-where"), "This browser is blocking storage (a private window?), so stories last only until you close the tab. Save a story file to keep it.");
  persist();
  app.autosave = createAutosave(app.store, { onState: saveState });
  app.hist = createHistory(fromTemplate("salt-march"), { onChange });
  const last = ls.get(LAST), list = await app.store.list().catch(() => []);
  const pick = list.find((x) => x.id === last) || list[0];
  if (pick && await openProject(pick.id)) { /* opened */ } else { newProject(fromTemplate("salt-march"), false); show($("ms-first"), true); }
  for (const el of document.querySelectorAll("#ms-scene-fields, #ms-story-fields")) el.disabled = false;
  for (const id of ["ms-play", "ms-scrub", "ms-export-open", "ms-add-scene"]) $(id).disabled = false;
  stage.setAttribute("aria-busy", "false");
  new ResizeObserver(() => { sizeCanvas(); draw(); }).observe(stage);
  refreshPro().then((s) => finishPayment(s, carryOn));
}

function fillDatalists() {
  const w = app.world, add = (id, names) => { const dl = $(id); for (const n of names) dl.appendChild(option(n, "")); };
  add("ms-places", w.names(400));
  add("ms-regions", [...w.countries.map((c) => c.name), ...w.states.map((s) => s.name)].sort());
  add("ms-countries", w.countries.map((c) => c.name).sort());
  for (const sel of [$("f-live-ind"), $("f-ch-ind")]) for (const x of INDICATORS) sel.appendChild(option(x.id, x.label));
}


const showFound = () => { renderIssues(); recheck(); };
// The browser's own list under every place box, with the villages and islands of the big place list added while typing.
function bindOffers() {
  const dl = $("ms-places"), base = [...dl.children];
  let timer = 0, run = 0;
  on(document, "input", (e) => {
    const box = e.target, my = ++run;
    if (!box.getAttribute || box.getAttribute("list") !== "ms-places") return;
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const more = box.value.trim().length > 1 ? await offers(box.value) : [];
      if (my === run) dl.replaceChildren(...more.map((o) => option(o.value, o.label)), ...base);
    }, 160);
  });
}

// ---------- history: every change comes through here ----------
function onChange(st, why) {
  app.compiled = compile(st, app.world);
  app.sel = Math.min(app.sel, st.scenes.length - 1);
  stage.dataset.aspect = st.aspect;
  $("ms-undo").disabled = !app.hist.canUndo();
  $("ms-redo").disabled = !app.hist.canRedo();
  const total = app.compiled.total;
  $("ms-scrub").max = String(Math.max(0.1, total));
  app.t = Math.min(app.t, total);
  text($("ms-total"), `${st.scenes.length} scene${st.scenes.length === 1 ? "" : "s"} · ${clock(total)}`);
  findPlaces(showFound, why === "load" ? 0 : 600);
  renderTimeline();
  showFound();
  if (why === "amend") updateSceneMeta();
  else if (why !== "edit") { fillEditor(); fillStory(); }
  else { updateSceneMeta(); show($("ms-first"), false); }
  if (why !== "load") app.autosave.schedule({ id: app.id, story: st });
  sizeCanvas();
  draw();
}

// ---------- keys, transport ----------
function bindTransport() {
  on($("tab-scenes"), "click", () => tab("scenes"));
  on($("tab-story"), "click", () => tab("story"));
  on(document.querySelector(".tabs"), "keydown", (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    const next = $("tab-scenes").getAttribute("aria-selected") === "true" ? "story" : "scenes";
    tab(next); $("tab-" + next).focus();
  });
  on($("ms-undo"), "click", undo);
  on($("ms-redo"), "click", redo);
  on($("ms-add-scene"), "click", addScene);
  on($("ms-list-open"), "click", () => app.store && openList());
  on($("ms-tier"), "click", openPro);
  for (const id of ["ms-pro-open2", "ms-pro-open3"]) on($(id), "click", openPro);
  on($("ms-retry"), "click", boot);
  on($("ms-play"), "click", () => play(!app.playing));
  on($("ms-loop"), "click", () => { app.loop = !app.loop; $("ms-loop").setAttribute("aria-pressed", String(app.loop)); });
  on($("ms-scrub"), "input", (e) => { play(false); app.t = Number(e.target.value); draw(); });
  on($("ms-scrub"), "change", () => { const { s } = sceneAt(app.compiled, app.t); if (s.index !== app.sel) select(s.index, { seek: false }); });
  on(document, "keydown", (e) => {
    if (!app.hist || document.querySelector("dialog[open]")) return;
    const mod = e.ctrlKey || e.metaKey, typing = isTyping(e.target);
    if (mod && !typing && (e.key === "z" || e.key === "Z")) { e.preventDefault(); (e.shiftKey ? redo : undo)(); }
    else if (mod && !typing && e.key === "y") { e.preventDefault(); redo(); }
    else if (!typing && !mod && e.key === " " && !/^(BUTTON|A|SUMMARY)$/.test(e.target.tagName)) { e.preventDefault(); play(!app.playing); }
    else if (!typing && !mod && (e.key === "[" || e.key === "]")) { e.preventDefault(); select(app.sel + (e.key === "]" ? 1 : -1)); }
  });
  on(document, "visibilitychange", () => { if (document.hidden) { play(false); app.autosave && app.autosave.flush(); } });
  on(window, "pagehide", () => app.autosave && app.autosave.flush());
  for (const d of document.querySelectorAll("dialog.sheet")) on(d, "click", (e) => { if (e.target === d && !app.exporting) d.close(); });
}

bindDialogs();
bindPro();
bindPay(carryOn);
bindExport();
bindTransport();
bindScene();
bindStory();
boot();
