// Export: quality, the run with progress and cancel, and the finished file. Every frame waits for its map pictures, so a slow
// connection makes the export slower, never blurry.
import { ArrayBufferTarget, Muxer } from "mp4-muxer";
import { Cancelled, encodeRecorder, encodeWebCodecs, sizeLabel } from "../../export/encode.js";
import { QUALITIES, describePlan, eta, fileName, pickEncoder, qualityOptions } from "../../export/plan.js";
import { TripScene } from "../scene.js";
import { addSound, pickAudio } from "../audio-track.js";
import { soundFor } from "./sound-ui.js";
import { ASPECTS, summary } from "../model.js";
import { flagNow, country } from "../flags.js";
import { $, clear, clock, on, show, text, toast } from "../../ui/dom.js";
import { play } from "./preview.js";
import { openPro } from "../../studio/pro-sheet.js";
import { pay } from "../../studio/pay.js";
import { app, trip } from "./ctx.js";

const xs = (n) => {
  for (const k of ["pick", "run", "done", "fail"]) show($(`x-${k}`), k === n);
};
let wanted = "720p",
  planned = null,
  audio = null;
const name = () => summary({ id: "", story: trip() }).title;

function qualityRow(o) {
  const l = document.createElement("label"),
    r = document.createElement("input"),
    s = document.createElement("span");
  Object.assign(r, { type: "radio", name: "quality", value: o.id, checked: o.id === wanted });
  s.textContent = o.label;
  if (o.locked) {
    const k = document.createElement("small");
    k.className = "lock";
    k.textContent = "Pro";
    s.appendChild(k);
  }
  on(r, "change", () => {
    wanted = o.id;
    planNow();
  });
  l.append(r, s);
  return l;
}
export async function openExport(want) {
  if (!app.plan) return;
  play(false);
  app.autosave.flush();
  const box = clear($("x-q")),
    opts = qualityOptions(app.pro.pro);
  if (QUALITIES[want]) wanted = want;
  else if (!app.pro.pro) wanted = "720p";
  else if (wanted === "720p") wanted = "1080p";
  for (const o of opts) box.appendChild(qualityRow(o));
  if (!app.pro.pro) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "link";
    b.textContent = "Unlock 1080p and 4K with Pro";
    on(b, "click", openPro);
    box.appendChild(b);
  }
  const plain = app.legs.filter((l) => l && (l.note === "noroad" || l.note === "norail" || l.note === "offline")).length;
  text(
    $("x-issues"),
    plain
      ? `${plain} leg${plain === 1 ? " is" : "s are"} drawn as a plain line because no road or railway was found. Check the Route tab if that's not what you want.`
      : "",
  );
  show($("x-issues"), !!plain);
  xs("pick");
  $("d-export").showModal();
  await planNow();
}
async function planNow() {
  $("x-go").disabled = true;
  text($("x-plan"), "Checking what this device can make…");
  const canvasStream = "captureStream" in HTMLCanvasElement.prototype;
  planned = await pickEncoder(
    { VideoEncoder: window.VideoEncoder, MediaRecorder: window.MediaRecorder, canvasStream },
    { aspect: trip().aspect, quality: wanted, fps: 30 },
  );
  const parts = soundParts(trip());
  audio = parts.length && planned.kind === "webcodecs" ? await pickAudio(window.AudioEncoder) : null;
  text($("x-plan"), `${describePlan(planned, app.plan.total)}${soundNote(parts, audio)}`);
  $("x-go").disabled = planned.kind === "none";
  show($("x-pay"), needsPro(planned));
}
const needsPro = (p) => p.kind !== "none" && QUALITIES[p.quality].pro && !app.pro.pro;
// Carries on after paying, here or on the next visit: the size that was asked for, straight to the finished file.
export async function carryOn({ quality }) {
  if (!QUALITIES[quality]) return;
  for (let i = 0; i < 150 && !settled(); i++) await new Promise((ok) => setTimeout(ok, 200));
  if (!settled() || app.exporting) return;
  if ($("d-export").open) $("d-export").close();
  await openExport(quality);
  await run();
}
const settled = () => !!app.plan && app.legs.every((l) => !l || !l.stale);
// What will be heard, in words.
function soundParts(t) {
  const own = t.track === "own",
    music = t.musicVol > 0 && t.track !== "none" && (!own || !!t.own);
  return [music && (own ? "your audio" : "music"), t.chimes && t.tripVol > 0 && "trip sounds"].filter(Boolean);
}
function soundNote(parts, can) {
  if (!parts.length) return "";
  if (can) return ` With ${parts.join(" and ")}.`;
  return " This browser can't add sound to the file, so the video is silent; add music in your editing app.";
}
function timeLeft(s) {
  if (s == null) return "";
  return ` · about ${s < 60 ? `${s} s` : `${Math.ceil(s / 60)} min`} left`;
}
function progressBar() {
  const bar = $("x-bar"),
    t0 = performance.now();
  bar.style.transform = "scaleX(0)";
  text($("x-pct"), "0%");
  return (done, total) => {
    const p = total ? done / total : 0;
    bar.style.transform = `scaleX(${p.toFixed(3)})`;
    text($("x-pct"), `${Math.round(p * 100)}%${timeLeft(eta(done, total, performance.now() - t0))}`);
  };
}
// Keeps the page open and the screen on while a video is made. Returns the function that lets both go again.
async function holdPage() {
  const guard = (e) => {
    e.preventDefault();
    e.returnValue = "";
  };
  addEventListener("beforeunload", guard);
  let lock = null;
  try {
    lock = await navigator.wakeLock.request("screen");
  } catch {
    /* the screen may dim; the export carries on */
  }
  return () => {
    removeEventListener("beforeunload", guard);
    if (lock)
      lock.release().catch(() => {
        /* the screen lock may already be gone */
      });
  };
}
async function soundTrack(plan, t) {
  if (!audio) return null;
  try {
    const pcm = await soundFor(plan, t);
    return pcm && { config: audio, write: (muxer) => addSound(muxer, pcm, audio, window.AudioEncoder, window.AudioData) };
  } catch (e) {
    throw Object.assign(new Error("sound"), { say: e && e.name === "AudioProblem" ? e.message : "" });
  }
}
// Makes the file as fast as the device can: each frame waits for its map pictures, then is drawn and packed.
async function makeFast({ plan, canvas, scene, look, onProgress, signal }) {
  return encodeWebCodecs({
    plan,
    canvas,
    frames: Math.max(1, Math.ceil(scene.plan.total * plan.fps)),
    prepare: (i) => scene.ready(i / plan.fps, look.sharp),
    draw: (i) => scene.draw(i / plan.fps, look),
    VideoEncoder: window.VideoEncoder,
    VideoFrame: window.VideoFrame,
    Muxer,
    ArrayBufferTarget,
    audio: await soundTrack(scene.plan, trip()),
    onProgress,
    signal,
  });
}
// A recorder films in real time, so all pictures are fetched before it starts.
async function makeLive({ plan, canvas, scene, look, onProgress, signal }) {
  const total = scene.plan.total;
  for (let s = 0; s <= total; s += 0.25) {
    if (signal.aborted) throw new Cancelled();
    await scene.ready(s, look.sharp);
    text($("x-pct"), `Loading the map, ${Math.round((s / total) * 100)}%`);
  }
  return encodeRecorder({
    plan,
    canvas,
    seconds: total,
    drawAt: (s) => scene.draw(s, look),
    MediaRecorder: window.MediaRecorder,
    onProgress,
    signal,
    raf: (f) => requestAnimationFrame(f),
    clock: () => performance.now() / 1000,
  });
}
async function film(plan, signal, onProgress) {
  const canvas = Object.assign(document.createElement("canvas"), { width: plan.W, height: plan.H }),
    look = { mark: app.pro.pro ? "" : "Made with Kalpa Map Story", sharp: plan.H * plan.W > 3e6 ? 1.5 : 1.15 },
    scene = new TripScene({
      canvas,
      loadTile: app.assets.tile,
      flags: flagNow,
      countries: country,
      photos: (id) => app.photos.get(id) || null,
      maxZoom: app.maxZoom,
    });
  try {
    scene.set(trip(), app.legs);
    const make = plan.kind === "webcodecs" ? makeFast : makeLive;
    finish(await make({ plan, canvas, scene, look, onProgress, signal }), plan, scene.plan.total);
  } finally {
    scene.dispose();
  }
}
const REASONS = [
  [/^sound$/, "The music did not load. Check your connection and try again, or pick “No music”; your trip is safe."],
  [/memory|allocation|quota/i, "Your device ran out of memory making this video."],
  [/fetch|network|HTTP|load/i, "The map pictures stopped loading. Check your connection and try again; your trip is safe."],
  [/(?:)/, "The video could not be made on this device."],
];
function failed(e, plan) {
  if (e && e.name === "AbortError") {
    xs("pick");
    toast("Export cancelled.");
    return;
  }
  const m = String((e && e.message) || "");
  text($("x-fail-h"), (e && e.say) || REASONS.find(([re]) => re.test(m))[1]);
  show($("x-lower"), plan.quality !== "720p");
  xs("fail");
}
async function run() {
  const plan = planned;
  if (!plan || plan.kind === "none") return;
  if (needsPro(plan)) {
    if (!pay({ want: { quality: wanted, trip: app.id }, then: carryOn })) openPro();
    return;
  }
  app.exporting = new AbortController();
  app.locked = true;
  xs("run");
  $("x-cancel").focus();
  const onProgress = progressBar(),
    release = await holdPage();
  try {
    await film(plan, app.exporting.signal, onProgress);
  } catch (e) {
    failed(e, plan);
  } finally {
    release();
    app.exporting = null;
    app.locked = false;
  }
}
function finish(blob, plan, total) {
  if (app.dlUrl) URL.revokeObjectURL(app.dlUrl);
  app.dlUrl = URL.createObjectURL(blob);
  const n = fileName(name(), plan),
    a = $("x-dl");
  a.href = app.dlUrl;
  a.download = n;
  text($("x-done-meta"), `${n} · ${sizeLabel(blob.size)} · ${plan.W} × ${plan.H} · ${clock(total)}`);
  const file = typeof File === "function" ? new File([blob], n, { type: blob.type }) : null,
    can = !!(file && navigator.canShare && navigator.canShare({ files: [file] }));
  show($("x-share"), can);
  $("x-share").onclick = () =>
    navigator.share({ files: [file], title: name() }).catch(() => {
      /* closing the share sheet is not a fault */
    });
  show($("x-free-note"), !app.pro.pro);
  xs("done");
  a.focus();
}
export function bindExport() {
  on($("ms-export-open"), "click", () => openExport());
  on($("x-go"), "click", run);
  on($("x-cancel"), "click", () => app.exporting && app.exporting.abort());
  on($("x-retry"), "click", () => {
    xs("pick");
    planNow();
  });
  on($("x-again"), "click", () => {
    xs("pick");
    planNow();
  });
  on($("x-lower"), "click", () => {
    wanted = "720p";
    for (const r of document.querySelectorAll("input[name=quality]")) r.checked = r.value === "720p";
    xs("pick");
    planNow();
  });
  on($("x-to-pro"), "click", () => {
    $("d-export").close();
    openPro();
  });
  on($("d-export"), "cancel", (e) => {
    if (app.exporting) {
      e.preventDefault();
      toast("Press Cancel to stop the export.");
    }
  });
  on($("d-export-x"), "click", (e) => {
    if (app.exporting) {
      e.preventDefault();
      app.exporting.abort();
    }
  });
  on($("d-export"), "close", () => {
    if (app.dlUrl) {
      URL.revokeObjectURL(app.dlUrl);
      app.dlUrl = null;
    }
  });
}
export { ASPECTS };
