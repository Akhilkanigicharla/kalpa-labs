// Trip video maker (Map Story Studio): starts the page and joins the parts. Edits flow one way: a change -> cleaned trip ->
// legs worked out -> scene -> preview; every step can fail on its own and says so in plain words.
import { createAutosave } from "../state/autosave.js";
import { openStore, persist } from "../state/idb.js";
import { refreshPro, bindPro, onPro, openPro } from "../studio/pro-sheet.js";
import { $, clone, isTyping, on, show, text, toast } from "../ui/dom.js";
import { createAssets } from "./assets.js";
import { createLegs } from "./legs.js";
import { createRouter } from "./route.js";
import { createSearch } from "./places.js";
import { clean, newId, summary } from "./model.js";
import { SAMPLES } from "./samples.js";
import { app, history, trip } from "./ui/ctx.js";
import { bindList } from "./ui/list-ui.js";
import { bindMini } from "./ui/mini.js";
import { bindPreview, draw, play, seek, stage, startScene } from "./ui/preview.js";
import { bindRoute, fillNotes, fillRoute } from "./ui/route-ui.js";
import { loadPhotos } from "./ui/photos.js";
import { buildLook, fillLook } from "./ui/look-ui.js";
import { bindSound } from "./ui/sound-ui.js";
import { bindExport, carryOn } from "./ui/export-ui.js";
import { bindPay, finishPayment } from "../studio/pay.js";

const meta = (n, d) => {
  const m = document.querySelector(`meta[name="${n}"]`);
  return (m && m.content) || d;
};
let turn = 0;

// Works out every leg, showing each as it lands; a newer edit makes an older run stop counting.
async function work() {
  const my = ++turn,
    t = trip();
  for (const s of t.stops) if (s.cc) app.assets.flag(s.cc);
  app.legs = t.stops
    .slice(1)
    .map((s, i) =>
      s.jump
        ? null
        : app.legs[i] && app.legs[i].id === s.id
          ? { ...app.legs[i], stale: true }
          : { stale: true, line: { length: 0 } },
    );
  fillNotes();
  if (t.stops.length < 2) {
    app.legs = [];
    stage();
    return;
  }
  try {
    const [legs] = await Promise.all([app.route(t), loadPhotos(t), ...t.stops.map((s) => (s.cc ? app.assets.flag(s.cc) : null))]);
    if (my !== turn) return;
    app.legs = legs.map((l, i) => l && { ...l, id: t.stops[i + 1].id });
    stage();
    fillNotes();
    show($("ms-error"), false);
  } catch {
    if (my === turn) {
      show($("ms-error"), true);
      $("ms-stage").setAttribute("aria-busy", "false");
    }
  }
}
function changed(t, why) {
  fillRoute();
  fillLook();
  $("ms-undo").disabled = !history.canUndo();
  $("ms-redo").disabled = !history.canRedo();
  if (why !== "load") app.autosave.schedule({ id: app.id, story: t });
  else {
    app.t = 0;
  }
  work();
}
export async function open(rec) {
  await app.autosave.flush();
  play(false);
  app.id = rec.id;
  app.legs = [];
  history.reset(clean(rec.story));
  try {
    localStorage.setItem("kalpa-trip-last", rec.id);
  } catch {
    /* private window */
  }
}
// After paying on a page that closed: back to the trip that was being exported, then the export itself.
async function resumeTrip(want) {
  if (want.trip && want.trip !== app.id) {
    const rec = await app.store.get(want.trip).catch(() => null /* without the saved trip, the open one is exported */);
    if (rec) await open(rec);
  }
  await carryOn(want);
}
const start = (story) => open({ id: newId(), story });

function tabs() {
  const all = [...document.querySelectorAll("[role=tab]")],
    pick = (b, focus) => {
      for (const x of all) {
        const y = x === b;
        x.setAttribute("aria-selected", String(y));
        x.tabIndex = y ? 0 : -1;
        show($(x.getAttribute("aria-controls")), y);
      }
      if (focus) b.focus();
    };
  all.forEach((b, i) => {
    on(b, "click", () => pick(b));
    on(b, "keydown", (e) => {
      const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (d) {
        e.preventDefault();
        pick(all[(i + d + all.length) % all.length], true);
      }
    });
  });
}
function keys(e) {
  if (e.ctrlKey || e.metaKey) {
    if (e.key.toLowerCase() === "z" && !isTyping(document.activeElement)) {
      e.preventDefault();
      e.shiftKey ? history.redo() : history.undo();
    }
    return;
  }
  if (
    isTyping(document.activeElement) ||
    document.querySelector("dialog[open]") ||
    /^(BUTTON|A|SUMMARY)$/.test((document.activeElement || {}).tagName)
  )
    return;
  if (e.key === " ") {
    e.preventDefault();
    play();
  } else if (e.key === "ArrowRight") seek(app.t + 1);
  else if (e.key === "ArrowLeft") seek(app.t - 1);
}
async function services() {
  app.assets = createAssets({ data: meta("trip-data", "/map-story/trip/data"), sat: meta("trip-sat", "/map-story/trip/sat") });
  app.maxZoom = +meta("trip-zoom", "10");
  app.find = createSearch(app.assets.json);
  app.route = createLegs(createRouter(app.assets.road));
  app.store = await openStore(globalThis.indexedDB, { db: "kalpa-maptrip", summary, only: (r) => !!r.story });
  app.autosave = createAutosave(app.store, {
    onState: (s, msg) => {
      const c = $("ms-save");
      c.dataset.state = s;
      text(c, { saving: "Saving…", saved: "Saved on this device", error: "Not saved" }[s]);
      if (msg) toast(msg, { ms: 8000 });
    },
  });
}
function bindPage() {
  buildLook();
  bindPreview();
  bindMini();
  bindRoute();
  bindExport();
  bindSound({ play });
  bindList({ open, start });
  bindPro();
  bindPay(resumeTrip);
  onPro((s) => {
    app.pro = s;
    draw();
  });
  tabs();
  on($("ms-tier"), "click", openPro);
  on($("ms-undo"), "click", () => history.undo());
  on($("ms-redo"), "click", () => history.redo());
  on(document, "keydown", keys);
  on($("ms-retry"), "click", () => {
    show($("ms-error"), false);
    work();
  });
  on(window, "pagehide", () => app.autosave.flush());
  for (const [id, s] of Object.entries(SAMPLES)) $("t-samples").appendChild(sampleCard(id, s));
}
function sampleCard(id, s) {
  const b = clone("tpl-sample");
  text(b.querySelector("b"), s.name);
  text(b.querySelector("small"), s.about);
  on(b, "click", () => {
    start(s.trip);
    app.autosave.schedule({ id: app.id, story: trip() });
    $("tab-route").focus({ preventScroll: true });
  });
  b.dataset.sample = id;
  return b;
}
function no3d() {
  $("ms-stage").setAttribute("aria-busy", "false");
  text(
    $("ms-error-text"),
    "This browser has 3D graphics switched off, which the map needs. Try Chrome, Edge or Safari on a newer phone or computer.",
  );
  show($("ms-retry"), false);
  show($("ms-error"), true);
}
async function lastTrip() {
  try {
    const id = localStorage.getItem("kalpa-trip-last");
    return (id && (await app.store.get(id))) || null;
  } catch {
    return null;
  }
}
async function boot() {
  await services();
  bindPage();
  try {
    startScene();
  } catch {
    no3d();
    return;
  }
  app.listeners.add(changed);
  if (document.fonts && document.fonts.load)
    Promise.all(['700 40px "IBM Plex Sans"', '600 30px "Noto Sans Telugu"'].map((f) => document.fonts.load(f, "Aaతె"))).then(
      () => draw(),
      () => {},
    );
  const rec = await lastTrip();
  if (rec && rec.story) await open(rec);
  else await start(Object.values(SAMPLES)[0].trip);
  $("ms-stage").setAttribute("aria-busy", "false");
  persist();
  refreshPro().then((s) => finishPayment(s, resumeTrip));
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const go = () => {
    if (app.plan && !app.playing && app.t === 0) play(true, { quiet: true });
  };
  app.plan ? go() : setTimeout(go, 1500); // the film speaks for itself
}
if (typeof document !== "undefined" && document.getElementById("ms-canvas")) boot();
