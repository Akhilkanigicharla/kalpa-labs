// Map Story Studio: the page at /map-story/. Wires the static markup in 00-hq/site/map-story/index.html to the story model,
// the live preview, autosave, the exporter, live data and the Pro check. Everything runs in the buyer's browser; the only
// network calls are our own origin (/map-story/data/*, /map-story/api/data, /apps/api/unlock, /apps/api/restore).

import { Muxer, ArrayBufferTarget } from "mp4-muxer";
import { World } from "./geo/world.js";
import { clean, LIMITS, newId, totalSeconds, warnings, toSkill, SAFE_CPS } from "./story/schema.js";
import { compile, sceneAt } from "./story/compile.js";
import { TEMPLATES, fromTemplate } from "./story/templates.js";
import { parseText, storyToText } from "./story/parse-text.js";
import { createRenderer } from "./render/frame.js";
import { createHistory, moveScene, removeScene, insertScene } from "./state/history.js";
import { createAutosave } from "./state/autosave.js";
import { openStore, persist } from "./state/idb.js";
import { qualityOptions, pickEncoder, describePlan, fileName, eta } from "./export/plan.js";
import { encodeWebCodecs, encodeRecorder, sizeLabel } from "./export/encode.js";
import { checkPro, describe as tierText, saveUnlock } from "./licence/tier.js";
import { INDICATORS, fetchLive, liveNumber, liveChoropleth } from "./data/live.js";
import { $, on, text, clone, clear, show, option, toast, clock, ago, isTyping } from "./ui/dom.js";
import { splitView, parseSpec, joinView, sceneLabel, specText } from "./ui/view-spec.js";

const LAST = "kalpa-mapstory-last";
const app = { world: null, store: null, hist: null, autosave: null, id: null, sel: 0, t: 0, playing: false, loop: true,
  compiled: null, pro: { pro: false, why: "none" }, render: null, raf: 0, exporting: null, dlUrl: null };
const canvas = $("ms-canvas"), stage = $("ms-stage");
const ls = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* blocked */ } } };
const story = () => app.hist.get();
const scene = () => story().scenes[Math.min(app.sel, story().scenes.length - 1)];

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
  refreshPro();
}

function fillDatalists() {
  const w = app.world, add = (id, names) => { const dl = $(id); for (const n of names) dl.appendChild(option(n, "")); };
  add("ms-places", w.names(400));
  add("ms-regions", [...w.countries.map((c) => c.name), ...w.states.map((s) => s.name)].sort());
  add("ms-countries", w.countries.map((c) => c.name).sort());
  for (const sel of [$("f-live-ind"), $("f-ch-ind")]) for (const x of INDICATORS) sel.appendChild(option(x.id, x.label));
}

// ---------- projects ----------
const pid = () => "p" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
function newProject(st, save = true) {
  if (app.autosave) app.autosave.flush();
  app.id = pid(); app.sel = 0; app.t = 0;
  app.hist.reset(clean(st));
  ls.set(LAST, app.id);
  if (save) app.autosave.schedule({ id: app.id, story: story() });
  else saveState("idle");
}
async function openProject(id) {
  const rec = await app.store.get(id).catch(() => null);
  if (!rec || !rec.story) return false;
  if (app.autosave) await app.autosave.flush();
  app.id = rec.id; app.sel = 0; app.t = 0;
  app.hist.reset(clean(rec.story));
  ls.set(LAST, app.id);
  saveState("saved");
  return true;
}
function saveState(state, msg) {
  const chip = $("ms-save");
  chip.dataset.state = state;
  text(chip, { saving: "Saving…", saved: "Saved on this device", error: "Not saved", idle: "Not saved yet" }[state] || "");
  chip.title = msg || "";
  if (state === "error" && msg && !saveState.warned) { saveState.warned = true; toast(msg, { ms: 9000 }); }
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
  renderTimeline();
  renderIssues();
  if (why !== "edit") { fillEditor(); fillStory(); }
  else { updateSceneMeta(); show($("ms-first"), false); }
  if (why !== "load") app.autosave.schedule({ id: app.id, story: st });
  sizeCanvas();
  draw();
}
const edit = (fn, key = null) => app.hist.apply((st) => { const n = fn(st); return n === st ? st : clean(n); }, key);
const editScene = (fn, key) => edit((st) => {
  const i = Math.min(app.sel, st.scenes.length - 1), cur = st.scenes[i], next = fn({ ...cur });
  return next === cur ? st : { ...st, scenes: st.scenes.map((s, j) => (j === i ? next : s)) };
}, key ? `${key}:${app.sel}` : null);

// ---------- preview ----------
function sizeCanvas() {
  const r = canvas.getBoundingClientRect();
  if (!r.width) return;
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  let W = Math.round(r.width * dpr), H = Math.round(r.height * dpr);
  const short = Math.min(W, H);
  if (short > 720) { const k = 720 / short; W = Math.round(W * k); H = Math.round(H * k); }
  if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
}
let lastLabel = -1;
function draw() {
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
function play(onOff) {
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
function seekScene(i) {
  const s = app.compiled.scenes[i];
  if (s) app.t = s.start + Math.max(0, Math.min(s.duration * 0.85, s.duration - 0.05));
}
function select(i, { seek = true, focus = false } = {}) {
  app.sel = Math.max(0, Math.min(i, story().scenes.length - 1));
  if (seek) seekScene(app.sel);
  renderTimeline();
  revealScene();
  fillEditor();
  draw();
  if (focus) { const b = $("ms-timeline").children[app.sel]; if (b) b.querySelector(".tl-pick").focus(); }
}

// ---------- timeline ----------
let dragFrom = -1;
function renderTimeline() {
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
function revealScene() {
  const ol = $("ms-timeline"), cur = ol.children[app.sel];
  if (!cur) return;
  const top = cur.offsetTop - ol.offsetTop, bottom = top + cur.offsetHeight;
  if (top < ol.scrollTop) ol.scrollTop = top;
  else if (bottom > ol.scrollTop + ol.clientHeight) ol.scrollTop = bottom - ol.clientHeight;
}
function move(i, by, keepFocus = false) {
  const to = Math.max(0, Math.min(story().scenes.length - 1, i + by));
  if (to === i) return;
  app.sel = to;
  edit((st) => moveScene(st, i, to));
  seekScene(to); draw();
  if (keepFocus) select(to, { seek: false, focus: true });
  toast(`Moved scene ${i + 1} to place ${to + 1}.`, { action: "Undo", onAction: undo });
}
function addScene() {
  const prev = scene(), v = splitView(prev.view);
  const s = { id: newId(), duration: 4, view: { from: v.to == null ? "world" : v.to, to: v.to == null ? "world" : v.to }, subtitle: "" };
  app.sel = app.sel + 1;
  edit((st) => insertScene(st, app.sel, s));
  select(app.sel);
  $("f-view").focus();
  $("f-view").select();
}

function renderIssues() {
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

// ---------- scene editor ----------
function fillEditor() {
  const s = scene(), i = app.sel, v = splitView(s.view);
  text($("ms-scene-legend"), `Scene ${i + 1} of ${story().scenes.length}`);
  $("f-view").value = v.toText; $("f-fly").checked = v.fly; show($("f-fly-box"), v.fly); $("f-from").value = v.fromText;
  for (const id of ["f-view", "f-from"]) setErr(id, "");
  $("f-dur").value = s.duration; $("f-dur-r").value = s.duration;
  $("f-sub").value = s.subtitle || "";
  $("f-card").value = (s.card && s.card.text) || ""; $("f-card-pos").value = (s.card && s.card.pos) || "top";
  $("f-num").value = (s.number && s.number.value) || ""; $("f-num-label").value = (s.number && s.number.label) || "";
  if (s.number && s.number.live) { $("f-live-ind").value = s.number.live.ind; const c = app.world.region(s.number.live.iso); $("f-live-iso").value = c ? c.name : s.number.live.iso; liveStatus("f-live-status", "ok", liveCredit(s.number.live.ind, s.number.live.year)); }
  else liveStatus("f-live-status", "", "");
  $("f-stamp").value = (s.stamp && s.stamp.text) || ""; $("f-stamp-small").value = (s.stamp && s.stamp.small) || "";
  const ch = s.choropleth && Object.keys(s.choropleth.values || {}).length ? s.choropleth : null;
  if (ch) { $("f-ch-ind").value = ch.ind; liveStatus("f-ch-status", "ok", liveCredit(ch.ind, ch.year)); } else liveStatus("f-ch-status", "", "");
  show($("f-ch-clear"), !!ch);
  $("f-del").disabled = story().scenes.length <= 1;
  $("f-dup").disabled = story().scenes.length >= LIMITS.scenes;
  $("ms-add-scene").disabled = story().scenes.length >= LIMITS.scenes;
  setErr("f-hl", "");
  renderHighlights(); renderPins(); renderRoutes(); updateSceneMeta();
}
function updateSceneMeta() {
  const s = scene(), n = (s.subtitle || "").length;
  text($("f-sub-count"), `${n} / ${LIMITS.subtitle}`);
  const cps = n / s.duration;
  text($("f-sub-warn"), n && cps > SAFE_CPS ? `Fast to read (${Math.round(cps)} letters a second). Make the scene about ${Math.min(LIMITS.maxDur, Math.ceil((n / SAFE_CPS) * 10) / 10)} s long, or use fewer words.` : "");
  text($("b-hl"), (s.highlight || []).length || ""); text($("b-pins"), (s.pins || []).length || ""); text($("b-routes"), (s.routes || []).length || "");
}
function setErr(id, msg) {
  const el = $(id + "-err"), input = $(id === "f-hl" ? "f-hl-new" : id);
  if (el) text(el, msg);
  if (input) { if (msg) input.setAttribute("aria-invalid", "true"); else input.removeAttribute("aria-invalid"); }
}
function placeMessage(name, kind = "view") {
  const t = String(name || "").trim();
  if (!t) return "";
  const ok = kind === "region" ? app.world.region(t) : kind === "place" ? app.world.place(parseSpec(t)) : app.world.view(parseSpec(t));
  if (ok) return "";
  const sug = app.world.suggest(t.split(" + ")[0]);
  return `We can't find "${t.slice(0, 40)}".` + (sug.length ? ` Did you mean ${sug.join(", ")}?` : " Try a country, an Indian state or a city.");
}

function bindScene() {
  on($("f-view"), "input", (e) => editScene((s) => { const v = splitView(s.view); return { ...s, view: joinView({ ...v, to: parseSpec(e.target.value, v.to) }) }; }, "view"));
  on($("f-from"), "input", (e) => editScene((s) => { const v = splitView(s.view); return { ...s, view: joinView({ ...v, from: parseSpec(e.target.value, v.from) }) }; }, "from"));
  on($("f-view"), "blur", (e) => setErr("f-view", placeMessage(e.target.value)));
  on($("f-from"), "blur", (e) => setErr("f-from", placeMessage(e.target.value)));
  on($("f-fly"), "change", (e) => {
    const fly = e.target.checked;
    show($("f-fly-box"), fly);
    editScene((s) => {
      const v = splitView(s.view);
      const prev = app.sel > 0 ? splitView(story().scenes[app.sel - 1].view).to : "world";
      return { ...s, view: joinView({ fly, to: v.to, from: fly ? prev : null }) };
    });
    $("f-from").value = fly ? specText(splitView(scene().view).from) : "";
  });
  const dur = (v) => editScene((s) => ({ ...s, duration: Math.round(Number(v) * 10) / 10 || s.duration }), "duration");
  on($("f-dur"), "input", (e) => { if (e.target.value !== "") { dur(e.target.value); $("f-dur-r").value = scene().duration; } });
  on($("f-dur"), "change", (e) => { e.target.value = scene().duration; });
  on($("f-dur-r"), "input", (e) => { dur(e.target.value); $("f-dur").value = scene().duration; });
  on($("f-sub"), "input", (e) => editScene((s) => ({ ...s, subtitle: e.target.value }), "subtitle"));
  const card = () => editScene((s) => { const t = $("f-card").value; const o = { ...s }; if (t.trim()) o.card = { ...(s.card || { at: 0.3 }), text: t, pos: $("f-card-pos").value }; else delete o.card; return o; }, "card");
  on($("f-card"), "input", card); on($("f-card-pos"), "change", card);
  const num = () => editScene((s) => { const v = $("f-num").value; const o = { ...s }; if (v.trim()) { o.number = { ...(s.number || { at: 0.4, pos: "center" }), value: v, label: $("f-num-label").value }; delete o.number.live; } else delete o.number; return o; }, "number");
  on($("f-num"), "input", () => { num(); liveStatus("f-live-status", "", ""); });
  on($("f-num-label"), "input", () => editScene((s) => (s.number ? { ...s, number: { ...s.number, label: $("f-num-label").value } } : s), "numlabel"));
  const stamp = () => editScene((s) => { const t = $("f-stamp").value; const o = { ...s }; if (t.trim()) o.stamp = { ...(s.stamp || { at: 0.6, pos: "top-right" }), text: t, small: $("f-stamp-small").value }; else delete o.stamp; return o; }, "stamp");
  on($("f-stamp"), "input", stamp); on($("f-stamp-small"), "input", stamp);

  const addHl = () => {
    const name = $("f-hl-new").value.trim();
    if (!name) return setErr("f-hl", "Type a country or an Indian state.");
    const r = app.world.region(name);
    if (!r) return setErr("f-hl", placeMessage(name, "region"));
    if ((scene().highlight || []).length >= LIMITS.highlights) return setErr("f-hl", `Up to ${LIMITS.highlights} places a scene.`);
    setErr("f-hl", "");
    editScene((s) => ({ ...s, highlight: [...(s.highlight || []), { region: r.name, at: 0.6 + 0.25 * (s.highlight || []).length }] }));
    $("f-hl-new").value = "";
    renderHighlights();
  };
  on($("f-hl-add"), "click", addHl);
  on($("f-hl-new"), "keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); addHl(); } });
  on($("f-pin-add"), "click", () => {
    if ((scene().pins || []).length >= LIMITS.pins) return toast(`Up to ${LIMITS.pins} pins a scene.`);
    const near = splitView(scene().view).toText.split(" + ")[0] || "Delhi";
    editScene((s) => ({ ...s, pins: [...(s.pins || []), { place: app.world.place(near) ? near : "Delhi", at: 0.4 }] }));
    renderPins();
    const rows = $("ms-pins").children; rows[rows.length - 1].querySelector(".p-place").select();
  });
  on($("f-route-add"), "click", () => {
    if ((scene().routes || []).length >= LIMITS.routes) return toast(`Up to ${LIMITS.routes} routes a scene.`);
    editScene((s) => ({ ...s, routes: [...(s.routes || []), { from: "Delhi", to: "Mumbai", at: 0.5, dur: Math.max(1, s.duration - 1.2), mode: "line" }] }));
    renderRoutes();
    const rows = $("ms-routes").children; rows[rows.length - 1].querySelector(".r-from").select();
  });

  on($("f-live-get"), "click", getLiveNumber);
  on($("f-ch-get"), "click", getChoropleth);
  on($("f-ch-clear"), "click", () => { editScene((s) => { const o = { ...s }; delete o.choropleth; return o; }); fillEditor(); toast("Colours removed.", { action: "Undo", onAction: undo }); });
  on($("f-dup"), "click", () => {
    const copy = { ...JSON.parse(JSON.stringify(scene())), id: newId() };
    app.sel += 1;
    edit((st) => insertScene(st, app.sel, copy));
    select(app.sel);
    toast("Scene copied.");
  });
  on($("f-del"), "click", () => {
    const i = app.sel;
    edit((st) => removeScene(st, i));
    select(Math.min(i, story().scenes.length - 1));
    toast(`Scene ${i + 1} deleted.`, { action: "Undo", onAction: undo });
  });
}

function renderHighlights() {
  const ul = clear($("ms-hl"));
  (scene().highlight || []).forEach((h, k) => {
    const li = clone("t-hl"), sel = li.querySelector(".item-color");
    text(li.querySelector(".item-name"), h.region);
    sel.value = typeof h.color === "string" && ["accent", "accent2", "accent3"].includes(h.color) ? h.color : "accent";
    sel.setAttribute("aria-label", `Colour for ${h.region}`);
    on(sel, "change", () => editScene((s) => ({ ...s, highlight: s.highlight.map((x, j) => (j === k ? { ...x, color: sel.value } : x)) })));
    const del = li.querySelector(".item-del");
    del.setAttribute("aria-label", `Stop lighting up ${h.region}`);
    on(del, "click", () => { editScene((s) => ({ ...s, highlight: s.highlight.filter((_, j) => j !== k) })); renderHighlights(); $("f-hl-new").focus(); });
    ul.appendChild(li);
  });
}
function renderPins() {
  const ul = clear($("ms-pins"));
  (scene().pins || []).forEach((p, k) => {
    const li = clone("t-pin"), place = li.querySelector(".p-place"), label = li.querySelector(".p-label"), err = li.querySelector(".p-err");
    place.value = specText(p.place); label.value = p.label || "";
    const upd = (patch, key) => editScene((s) => ({ ...s, pins: s.pins.map((x, j) => (j === k ? { ...x, ...patch } : x)) }), key + k);
    on(place, "input", () => upd({ place: parseSpec(place.value, p.place) }, "pinplace"));
    on(place, "blur", () => { const m = placeMessage(place.value, "place"); text(err, m); m ? place.setAttribute("aria-invalid", "true") : place.removeAttribute("aria-invalid"); });
    on(label, "input", () => upd({ label: label.value || undefined }, "pinlabel"));
    const del = li.querySelector(".item-del");
    on(del, "click", () => { editScene((s) => ({ ...s, pins: s.pins.filter((_, j) => j !== k) })); renderPins(); $("f-pin-add").focus(); });
    ul.appendChild(li);
  });
}
function renderRoutes() {
  const ul = clear($("ms-routes"));
  (scene().routes || []).forEach((r, k) => {
    const li = clone("t-route"), from = li.querySelector(".r-from"), to = li.querySelector(".r-to"), mode = li.querySelector(".r-mode"), label = li.querySelector(".r-label"), km = li.querySelector(".r-km"), err = li.querySelector(".r-err");
    from.value = specText(r.from); to.value = specText(r.to); mode.value = r.mode || "line"; label.value = r.label || ""; km.checked = !!r.distance;
    const upd = (patch, key) => editScene((s) => ({ ...s, routes: s.routes.map((x, j) => (j === k ? { ...x, ...patch } : x)) }), key ? key + k : null);
    on(from, "input", () => upd({ from: parseSpec(from.value, r.from) }, "rfrom"));
    on(to, "input", () => upd({ to: parseSpec(to.value, r.to) }, "rto"));
    const check = () => { const m = placeMessage(from.value, "place") || placeMessage(to.value, "place"); text(err, m); };
    on(from, "blur", check); on(to, "blur", check);
    on(mode, "change", () => upd({ mode: mode.value }));
    on(label, "input", () => upd({ label: label.value || undefined }, "rlabel"));
    on(km, "change", () => upd({ distance: km.checked ? "km" : undefined }));
    on(li.querySelector(".item-del"), "click", () => { editScene((s) => ({ ...s, routes: s.routes.filter((_, j) => j !== k) })); renderRoutes(); $("f-route-add").focus(); });
    ul.appendChild(li);
  });
}

// ---------- live data ----------
const liveCredit = (ind, year) => `${(INDICATORS.find((x) => x.id === ind) || { label: "" }).label}: World Bank${year ? ", " + year : ""}. The source goes into the video's credit line.`;
function liveStatus(id, state, msg) { const el = $(id); el.dataset.state = state; text(el, msg); }
async function getLiveNumber() {
  const name = $("f-live-iso").value.trim(), r = app.world.region(name);
  if (!r || r.kind !== "country") return liveStatus("f-live-status", "error", name ? placeMessage(name, "region") || "Pick a country (not a state or city)." : "Type a country first.");
  const btn = $("f-live-get"), ind = $("f-live-ind").value, at = app.sel;
  btn.disabled = true;
  liveStatus("f-live-status", "busy", "Getting the latest figure…");
  const res = await fetchLive(ind, r.iso);
  btn.disabled = false;
  if (!res.ok) return liveStatus("f-live-status", "error", res.error);
  app.sel = at;
  editScene((s) => ({ ...s, number: liveNumber(s.number, res.data, { numfmt: story().numfmt, lang: story().lang }) }));
  fillEditor();
  liveStatus("f-live-status", "ok", (res.data.stale ? "Showing the last saved figure (the World Bank is not answering). " : "") + liveCredit(ind, res.data.y));
}
async function getChoropleth() {
  const btn = $("f-ch-get"), ind = $("f-ch-ind").value, at = app.sel;
  btn.disabled = true;
  liveStatus("f-ch-status", "busy", "Getting figures for every country…");
  const res = await fetchLive(ind, "ALL");
  btn.disabled = false;
  if (!res.ok) return liveStatus("f-ch-status", "error", res.error);
  const ch = liveChoropleth(res.data);
  if (!Object.keys(ch.values).length) return liveStatus("f-ch-status", "error", "No figures came back for that data set.");
  app.sel = at;
  editScene((s) => ({ ...s, choropleth: ch }));
  fillEditor();
}

// ---------- story settings ----------
function fillStory() {
  const st = story();
  $("g-title").value = st.title;
  for (const r of document.querySelectorAll("input[name=aspect]")) r.checked = r.value === st.aspect;
  for (const r of document.querySelectorAll("input[name=style]")) r.checked = r.value === st.style;
  $("g-lang").value = st.lang; $("g-numfmt").value = st.numfmt; $("g-credit").value = st.credit || "";
}
function bindStory() {
  on($("g-title"), "input", (e) => edit((st) => ({ ...st, title: e.target.value }), "title"));
  on($("g-credit"), "input", (e) => edit((st) => ({ ...st, credit: e.target.value }), "credit"));
  for (const r of document.querySelectorAll("input[name=aspect]")) on(r, "change", () => { edit((st) => ({ ...st, aspect: r.value })); requestAnimationFrame(() => { sizeCanvas(); draw(); }); });
  for (const r of document.querySelectorAll("input[name=style]")) on(r, "change", () => { edit((st) => ({ ...st, style: r.value })); if (r.value === "night" && !app.pro.pro) toast("The night look is part of Pro. Preview it freely; free exports use the old atlas look.", { action: "See Pro", onAction: openPro, ms: 8000 }); });
  on($("g-lang"), "change", (e) => edit((st) => ({ ...st, lang: e.target.value })));
  on($("g-numfmt"), "change", (e) => edit((st) => ({ ...st, numfmt: e.target.value })));
  on($("g-save-file"), "click", () => download(new Blob([JSON.stringify({ kalpa: "map-story", v: 1, story: story() }, null, 2)], { type: "application/json" }), fileName(story().title, { quality: "story", ext: "json" }).replace("-story.json", ".mapstory.json")));
  on($("g-open-file"), "change", openFile);
  on($("g-skill"), "click", async () => {
    const json = JSON.stringify(toSkill(story()), null, 2);
    try { await navigator.clipboard.writeText(json); toast("Copied. Paste it into Claude with the Map Story skill."); }
    catch { download(new Blob([json], { type: "application/json" }), "story-for-claude.json"); toast("Saved as a file you can upload to Claude."); }
  });
  on($("g-text"), "click", () => { $("d-text-box").value = storyToText(story()); text($("d-text-err"), ""); $("d-text").showModal(); });
  on($("d-text-go"), "click", () => {
    const st = parseText($("d-text-box").value, { title: story().title, lang: story().lang, aspect: story().aspect, isRegion: (n) => !!app.world.region(n) });
    if (!$("d-text-box").value.trim()) return text($("d-text-err"), "Type at least one line.");
    edit((cur) => ({ ...cur, scenes: st.scenes }));
    $("d-text").close();
    tab("scenes"); select(0);
    toast(`${st.scenes.length} scenes made.`, { action: "Undo", onAction: undo });
  });
}
async function openFile(e) {
  const f = e.target.files && e.target.files[0];
  e.target.value = "";
  if (!f) return;
  if (f.size > LIMITS.importBytes) return toast("That file is too big for a story (over 256 KB).");
  try {
    const j = JSON.parse(await f.text());
    const st = clean(j && j.story ? j.story : j);
    newProject(st);
    tab("scenes");
    toast(`Opened "${st.title}".`);
  } catch { toast("That file isn't a Map Story file."); }
}
function download(blob, name) {
  const a = document.createElement("a"), url = URL.createObjectURL(blob);
  a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

// ---------- dialogs: start, my stories ----------
function openStart() {
  const box = clear($("d-start-tpl"));
  for (const tp of TEMPLATES) {
    const b = document.createElement("button");
    b.type = "button"; b.setAttribute("role", "listitem");
    const n = document.createElement("b"); n.textContent = tp.name;
    const m = document.createElement("small"); m.textContent = tp.blurb;
    b.append(n, m);
    if (tp.id === "telangana-te") n.lang = "te";
    on(b, "click", () => { newProject(fromTemplate(tp.id)); $("d-start").close(); tab("scenes"); toast(`"${story().title}" is ready to change.`); });
    box.appendChild(b);
  }
  text($("d-type-err"), "");
  if (!$("d-start").open) $("d-start").showModal();
}
on($("d-type-go"), "click", () => {
  const v = $("d-type").value;
  if (!v.trim()) { text($("d-type-err"), "Type at least one line, like: India: In 1930 the British taxed salt."); $("d-type").focus(); return; }
  newProject(parseText(v, { isRegion: (n) => !!app.world.region(n) }));
  $("d-start").close(); $("d-type").value = ""; tab("scenes");
  const bad = app.compiled.issues.length;
  toast(bad ? `${story().scenes.length} scenes made. ${bad} place name${bad === 1 ? "" : "s"} to check.` : `${story().scenes.length} scenes made.`);
});
async function openList() {
  const ul = $("d-list-items");
  ul.setAttribute("aria-busy", "true");
  if (!$("d-list").open) $("d-list").showModal();
  await app.autosave.flush();
  let list = [];
  try { list = await app.store.list(); } catch { list = []; }
  clear(ul);
  ul.setAttribute("aria-busy", "false");
  show($("d-list-empty"), !list.length);
  for (const it of list) {
    const li = clone("t-story");
    text(li.querySelector(".st-title"), it.title);
    text(li.querySelector(".st-meta"), `${it.scenes} scene${it.scenes === 1 ? "" : "s"} · ${it.aspect} · ${ago(it.updated)}`);
    if (it.id === app.id) li.setAttribute("aria-current", "true");
    const op = li.querySelector(".st-open"), dp = li.querySelector(".st-dup"), dl = li.querySelector(".st-del");
    op.setAttribute("aria-label", `Open ${it.title}`); dp.setAttribute("aria-label", `Copy ${it.title}`); dl.setAttribute("aria-label", `Delete ${it.title}`);
    on(op, "click", async () => { if (await openProject(it.id)) { $("d-list").close(); tab("scenes"); } else toast("That story could not be opened."); });
    on(dp, "click", async () => {
      const rec = await app.store.get(it.id);
      if (!rec) return;
      await app.store.put({ ...rec, id: pid(), story: { ...rec.story, title: (rec.story.title + " (copy)").slice(0, LIMITS.title) }, updated: Date.now() });
      openList();
    });
    on(dl, "click", async () => {
      const rec = await app.store.get(it.id);
      await app.store.del(it.id);
      const wasOpen = it.id === app.id;
      toast(`Deleted "${it.title}".`, { action: "Undo", onAction: async () => { if (rec) { await app.store.put(rec); if (wasOpen) await openProject(rec.id); if ($("d-list").open) openList(); } } });
      if (wasOpen) {
        const rest = (await app.store.list()).filter((x) => x.id !== it.id);
        if (rest.length) await openProject(rest[0].id); else newProject(fromTemplate("blank"), false);
      }
      openList();
    });
    ul.appendChild(li);
  }
}
on($("ms-first-new"), "click", () => { show($("ms-first"), false); openStart(); });
on($("ms-first-x"), "click", () => { show($("ms-first"), false); $("f-view").focus(); });
on($("d-list-new"), "click", () => { $("d-list").close(); openStart(); });

// ---------- Pro ----------
async function refreshPro() {
  app.pro = await checkPro({ storage: localStorage }).catch(() => ({ pro: false, why: "offline" }));
  const chip = $("ms-tier");
  text(chip, app.pro.pro ? "Pro" : "Free");
  chip.title = tierText(app.pro);
  if (app.pro.pro) chip.dataset.pro = ""; else delete chip.dataset.pro;
  text($("d-pro-state"), app.pro.pro ? `You have ${tierText(app.pro)}. Thank you.` : tierText(app.pro) === "Free" ? "You're on the free plan." : `You're on the free plan: ${tierText(app.pro).replace(/^Free · /, "")}.`);
  show($("d-pro-skill"), app.pro.pro && app.pro.item === "mapstory-pro");
  draw();
}
function openPro() { if (!$("d-pro").open) $("d-pro").showModal(); }
on($("d-pro-go"), "click", async () => {
  const id = $("d-pro-pid").value.trim(), msg = $("d-pro-msg"), btn = $("d-pro-go");
  if (!/^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/.test(id)) { msg.className = "err"; text(msg, "A payment ID starts with pay_, pp_ or dd_ and is on your receipt."); return; }
  btn.disabled = true; msg.className = ""; text(msg, "Checking your payment…");
  let last = "We could not restore it. Please try again.";
  for (const unlocks of ["mapstory-pro", "mapstory-pass"]) {
    try {
      const r = await fetch("/apps/api/restore", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ payment_id: id, unlocks }), signal: AbortSignal.timeout ? AbortSignal.timeout(20000) : undefined });
      const j = await r.json().catch(() => ({}));
      if (j.paid && saveUnlock(localStorage, j.unlock)) { await refreshPro(); btn.disabled = false; msg.className = "okmsg"; text(msg, app.pro.pro ? "Pro is back on this device." : "Restored, but this unlock has ended."); return; }
      if (typeof j.error === "string") last = j.error.slice(0, 200);
      if (r.status === 429 || r.status === 503) break;
    } catch { last = "No connection. Please try again."; break; }
  }
  btn.disabled = false; msg.className = "err"; text(msg, last);
});

// ---------- export ----------
const xs = (name) => { for (const k of ["pick", "run", "done", "fail"]) show($("x-" + k), k === name); };
let wanted = "720p";
async function openExport() {
  if (!app.compiled) return;
  play(false);
  app.autosave.flush();
  const box = clear($("x-q"));
  const opts = qualityOptions(app.pro.pro);
  if (!app.pro.pro || !opts.some((o) => o.id === wanted)) wanted = app.pro.pro ? "1080p" : "720p";
  for (const o of opts) {
    const l = document.createElement("label"), r = document.createElement("input"), s = document.createElement("span");
    r.type = "radio"; r.name = "quality"; r.value = o.id; r.checked = o.id === wanted; r.disabled = o.locked;
    s.textContent = o.label;
    if (o.locked) { const k = document.createElement("small"); k.className = "lock"; k.textContent = "Pro"; s.appendChild(k); }
    on(r, "change", () => { wanted = o.id; planNow(); });
    l.append(r, s); box.appendChild(l);
  }
  if (!app.pro.pro) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "link"; b.textContent = "Unlock 1080p and 4K with Pro";
    on(b, "click", openPro);
    box.appendChild(b);
  }
  const night = story().style === "night" && !app.pro.pro;
  show($("x-night"), night);
  const iss = app.compiled.issues.length;
  text($("x-issues"), iss ? `${iss} place name${iss === 1 ? "" : "s"} can't be found and will be left out. Check the list under the preview.` : "");
  show($("x-issues"), !!iss);
  xs("pick");
  $("d-export").showModal();
  planNow();
}
let planned = null;
async function planNow() {
  $("x-go").disabled = true;
  text($("x-plan"), "Checking what this device can make…");
  const env = { VideoEncoder: window.VideoEncoder, MediaRecorder: window.MediaRecorder, canvasStream: typeof HTMLCanvasElement !== "undefined" && "captureStream" in HTMLCanvasElement.prototype };
  planned = await pickEncoder(env, { aspect: story().aspect, quality: wanted, fps: story().fps });
  text($("x-plan"), describePlan(planned, app.compiled.total));
  $("x-go").disabled = planned.kind === "none" || (story().style === "night" && !app.pro.pro);
}
async function runExport() {
  if (!planned || planned.kind === "none") return;
  const plan = planned, st = story(), compiled = compile(st, app.world), watermark = !app.pro.pro;
  if (!app.pro.pro && plan.quality !== "720p") return;
  const c = Object.assign(document.createElement("canvas"), { width: plan.W, height: plan.H }), ctx = c.getContext("2d");
  const render = createRenderer({ world: app.world, makePath: () => new Path2D(), makeCanvas: (w, h) => Object.assign(document.createElement("canvas"), { width: w, height: h }) });
  const ac = new AbortController();
  app.exporting = ac;
  xs("run");
  $("x-cancel").focus();
  const bar = $("x-bar"), pct = $("x-pct");
  bar.style.transform = "scaleX(0)";
  const progress = (done, total, ms) => {
    const p = total ? done / total : 0, left = eta(done, total, ms);
    bar.style.transform = `scaleX(${p.toFixed(3)})`;
    text(pct, `${Math.round(p * 100)}%${left != null ? ` · about ${left < 60 ? left + " s" : Math.ceil(left / 60) + " min"} left` : ""}`);
  };
  const guard = (e) => { e.preventDefault(); e.returnValue = ""; };
  addEventListener("beforeunload", guard);
  try {
    let blob;
    if (plan.kind === "webcodecs") {
      const frames = Math.max(1, Math.ceil(compiled.total * plan.fps));
      blob = await encodeWebCodecs({ plan, canvas: c, frames, draw: (i) => render(ctx, compiled, i / plan.fps, { W: plan.W, H: plan.H, watermark }),
        VideoEncoder: window.VideoEncoder, VideoFrame: window.VideoFrame, Muxer, ArrayBufferTarget, onProgress: progress, signal: ac.signal });
    } else {
      blob = await encodeRecorder({ plan, canvas: c, seconds: compiled.total, drawAt: (t) => render(ctx, compiled, t, { W: plan.W, H: plan.H, watermark }),
        MediaRecorder: window.MediaRecorder, onProgress: progress, signal: ac.signal, raf: (f) => requestAnimationFrame(f), clock: () => performance.now() / 1000 });
    }
    finishExport(blob, plan, st, compiled);
  } catch (e) {
    if (e && e.name === "AbortError") { xs("pick"); toast("Export cancelled."); }
    else {
      const mem = /memory|allocation|quota/i.test(String(e && e.message));
      text($("x-fail-h"), mem ? "Your device ran out of memory making this video." : `The video could not be made${e && e.message ? ` (${String(e.message).slice(0, 120)})` : ""}.`);
      show($("x-lower"), plan.quality !== "720p");
      xs("fail");
    }
  } finally {
    app.exporting = null;
    removeEventListener("beforeunload", guard);
  }
}
function finishExport(blob, plan, st, compiled) {
  if (app.dlUrl) URL.revokeObjectURL(app.dlUrl);
  app.dlUrl = URL.createObjectURL(blob);
  const name = fileName(st.title, plan), a = $("x-dl");
  a.href = app.dlUrl; a.download = name;
  text($("x-done-meta"), `${name} · ${sizeLabel(blob.size)} · ${plan.W} × ${plan.H} · ${clock(compiled.total)}`);
  const file = typeof File !== "undefined" ? new File([blob], name, { type: blob.type }) : null;
  const canShare = !!(file && navigator.canShare && navigator.canShare({ files: [file] }));
  show($("x-share"), canShare);
  $("x-share").onclick = () => navigator.share({ files: [file], title: st.title }).catch(() => {});
  show($("x-free-note"), !app.pro.pro);
  xs("done");
  a.focus();
}
on($("ms-export-open"), "click", openExport);
on($("x-go"), "click", runExport);
on($("x-cancel"), "click", () => app.exporting && app.exporting.abort());
on($("x-retry"), "click", () => { xs("pick"); planNow(); });
on($("x-lower"), "click", () => { wanted = "720p"; for (const r of document.querySelectorAll("input[name=quality]")) r.checked = r.value === "720p"; xs("pick"); planNow(); });
on($("x-again"), "click", () => { xs("pick"); planNow(); });
on($("x-to-atlas"), "click", () => { edit((st) => ({ ...st, style: "atlas" })); fillStory(); show($("x-night"), false); planNow(); });
on($("x-to-pro"), "click", () => { $("d-export").close(); openPro(); });
on($("d-export"), "cancel", (e) => { if (app.exporting) { e.preventDefault(); toast("Press Cancel to stop the export."); } });
on($("d-export-x"), "click", (e) => { if (app.exporting) { e.preventDefault(); app.exporting.abort(); } });
on($("d-export"), "close", () => { if (app.dlUrl) { URL.revokeObjectURL(app.dlUrl); app.dlUrl = null; } });

// ---------- tabs, keys, transport ----------
function tab(which) {
  for (const t of ["scenes", "story"]) {
    const b = $("tab-" + t), sel = t === which;
    b.setAttribute("aria-selected", String(sel)); b.tabIndex = sel ? 0 : -1;
    show($("panel-" + t), sel);
  }
}
on($("tab-scenes"), "click", () => tab("scenes"));
on($("tab-story"), "click", () => tab("story"));
on(document.querySelector(".tabs"), "keydown", (e) => {
  if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
  const next = $("tab-scenes").getAttribute("aria-selected") === "true" ? "story" : "scenes";
  tab(next); $("tab-" + next).focus();
});
const undo = () => { const i = app.sel; app.hist.undo(); select(Math.min(i, story().scenes.length - 1), { seek: false }); };
const redo = () => { const i = app.sel; app.hist.redo(); select(Math.min(i, story().scenes.length - 1), { seek: false }); };
on($("ms-undo"), "click", undo);
on($("ms-redo"), "click", redo);
on($("ms-add-scene"), "click", addScene);
on($("ms-list-open"), "click", () => app.store && openList());
on($("ms-tier"), "click", openPro);
on($("ms-pro-open2"), "click", openPro);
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

bindScene();
bindStory();
boot();
