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
import { app, trip } from "./ctx.js";

const xs = (n) => { for (const k of ["pick", "run", "done", "fail"]) show($(`x-${k}`), k === n); };
let wanted = "720p", planned = null, audio = null;
const name = () => summary({ id: "", story: trip() }).title;

export async function openExport() {
  if (!app.plan) return; play(false); app.autosave.flush();
  const box = clear($("x-q")), opts = qualityOptions(app.pro.pro); wanted = app.pro.pro ? (wanted === "720p" ? "1080p" : wanted) : "720p";
  for (const o of opts) {
    const l = document.createElement("label"), r = document.createElement("input"), s = document.createElement("span"); r.type = "radio"; r.name = "quality"; r.value = o.id; r.checked = o.id === wanted; r.disabled = o.locked; s.textContent = o.label;
    if (o.locked) { const k = document.createElement("small"); k.className = "lock"; k.textContent = "Pro"; s.appendChild(k); }
    on(r, "change", () => { wanted = o.id; planNow(); }); l.append(r, s); box.appendChild(l);
  }
  if (!app.pro.pro) { const b = document.createElement("button"); b.type = "button"; b.className = "link"; b.textContent = "Unlock 1080p and 4K with Pro"; on(b, "click", openPro); box.appendChild(b); }
  const plain = app.legs.filter((l) => l && (l.note === "noroad" || l.note === "norail" || l.note === "offline")).length;
  text($("x-issues"), plain ? `${plain} leg${plain === 1 ? " is" : "s are"} drawn as a plain line because no road or railway was found. Check the Route tab if that's not what you want.` : ""); show($("x-issues"), !!plain);
  xs("pick"); $("d-export").showModal(); planNow();
}
async function planNow() {
  $("x-go").disabled = true; text($("x-plan"), "Checking what this device can make…");
  const canvasStream = "captureStream" in HTMLCanvasElement.prototype; planned = await pickEncoder({ VideoEncoder: window.VideoEncoder, MediaRecorder: window.MediaRecorder, canvasStream }, { aspect: trip().aspect, quality: wanted, fps: 30 });
  const t = trip(), music = t.track === "own" ? !!t.own && t.musicVol > 0 : t.track !== "none" && t.musicVol > 0, sfx = t.chimes && t.tripVol > 0, sound = music || sfx; audio = sound && planned.kind === "webcodecs" ? await pickAudio(window.AudioEncoder) : null;
  text($("x-plan"), `${describePlan(planned, app.plan.total)}${sound ? (audio ? ` With ${[music && (t.track === "own" ? "your audio" : "music"), sfx && "trip sounds"].filter(Boolean).join(" and ")}.` : " This browser can't add sound to the file, so the video is silent; add music in your editing app.") : ""}`);
  $("x-go").disabled = planned.kind === "none";
}
async function run() {
  if (!planned || planned.kind === "none") return; if (!app.pro.pro && QUALITIES[planned.quality].pro) return;
  const plan = planned, t = trip(), mark = app.pro.pro ? "" : "Made with Kalpa Map Story", ac = new AbortController(); app.exporting = ac; app.locked = true; xs("run"); $("x-cancel").focus();
  const bar = $("x-bar"), guard = (e) => { e.preventDefault(); e.returnValue = ""; }, t0 = performance.now(); bar.style.transform = "scaleX(0)"; text($("x-pct"), "0%");
  const progress = (done, total) => { const p = total ? done / total : 0, left = eta(done, total, performance.now() - t0); bar.style.transform = `scaleX(${p.toFixed(3)})`; text($("x-pct"), `${Math.round(p * 100)}%${left != null ? ` · about ${left < 60 ? `${left} s` : `${Math.ceil(left / 60)} min`} left` : ""}`); };
  addEventListener("beforeunload", guard); let lock = null; try { lock = await navigator.wakeLock.request("screen"); } catch { /* the screen may dim; the export carries on */ }
  let scene = null;
  try {
    const c = Object.assign(document.createElement("canvas"), { width: plan.W, height: plan.H }); scene = new TripScene({ canvas: c, loadTile: app.assets.tile, flags: flagNow, countries: country, photos: (id) => app.photos.get(id) || null, maxZoom: app.maxZoom }); scene.set(t, app.legs);
    const total = scene.plan.total, sharp = plan.H * plan.W > 3e6 ? 1.5 : 1.15; let blob;
    if (plan.kind === "webcodecs") {
      const pcm = audio ? await soundFor(scene.plan, t).catch((e) => { throw Object.assign(new Error("sound"), { say: e && e.name === "AudioProblem" ? e.message : "" }); }) : null;
      blob = await encodeWebCodecs({ plan, canvas: c, frames: Math.max(1, Math.ceil(total * plan.fps)), prepare: (i) => scene.ready(i / plan.fps, sharp), draw: (i) => scene.draw(i / plan.fps, { mark, sharp }), VideoEncoder: window.VideoEncoder, VideoFrame: window.VideoFrame, Muxer, ArrayBufferTarget, audio: pcm && audio ? { config: audio, write: (muxer) => addSound(muxer, pcm, audio, window.AudioEncoder, window.AudioData) } : null, onProgress: progress, signal: ac.signal });
    } else {
      // a recorder films in real time, so all pictures are fetched before it starts
      for (let s = 0; s <= total; s += 0.25) { if (ac.signal.aborted) throw new Cancelled(); await scene.ready(s, sharp); text($("x-pct"), `Loading the map, ${Math.round(s / total * 100)}%`); }
      blob = await encodeRecorder({ plan, canvas: c, seconds: total, drawAt: (s) => scene.draw(s, { mark, sharp }), MediaRecorder: window.MediaRecorder, onProgress: progress, signal: ac.signal, raf: (f) => requestAnimationFrame(f), clock: () => performance.now() / 1000 });
    }
    finish(blob, plan, total);
  } catch (e) {
    if (e && e.name === "AbortError") { xs("pick"); toast("Export cancelled."); }
    else { const m = String((e && e.message) || ""); text($("x-fail-h"), m === "sound" ? e.say || "The music did not load. Check your connection and try again, or pick “No music”; your trip is safe." : /memory|allocation|quota/i.test(m) ? "Your device ran out of memory making this video." : /fetch|network|HTTP|load/i.test(m) ? "The map pictures stopped loading. Check your connection and try again; your trip is safe." : "The video could not be made on this device."); show($("x-lower"), plan.quality !== "720p"); xs("fail"); }
  } finally { if (scene) scene.dispose(); if (lock) lock.release().catch(() => { /* the screen lock may already be gone */ }); app.exporting = null; app.locked = false; removeEventListener("beforeunload", guard); }
}
function finish(blob, plan, total) {
  if (app.dlUrl) URL.revokeObjectURL(app.dlUrl); app.dlUrl = URL.createObjectURL(blob);
  const n = fileName(name(), plan), a = $("x-dl"); a.href = app.dlUrl; a.download = n; text($("x-done-meta"), `${n} · ${sizeLabel(blob.size)} · ${plan.W} × ${plan.H} · ${clock(total)}`);
  const file = typeof File === "function" ? new File([blob], n, { type: blob.type }) : null, can = !!(file && navigator.canShare && navigator.canShare({ files: [file] })); show($("x-share"), can); $("x-share").onclick = () => navigator.share({ files: [file], title: name() }).catch(() => { /* closing the share sheet is not a fault */ });
  show($("x-free-note"), !app.pro.pro); xs("done"); a.focus();
}
export function bindExport() {
  on($("ms-export-open"), "click", openExport); on($("x-go"), "click", run); on($("x-cancel"), "click", () => app.exporting && app.exporting.abort());
  on($("x-retry"), "click", () => { xs("pick"); planNow(); }); on($("x-again"), "click", () => { xs("pick"); planNow(); });
  on($("x-lower"), "click", () => { wanted = "720p"; for (const r of document.querySelectorAll("input[name=quality]")) r.checked = r.value === "720p"; xs("pick"); planNow(); });
  on($("x-to-pro"), "click", () => { $("d-export").close(); openPro(); });
  on($("d-export"), "cancel", (e) => { if (app.exporting) { e.preventDefault(); toast("Press Cancel to stop the export."); } }); on($("d-export-x"), "click", (e) => { if (app.exporting) { e.preventDefault(); app.exporting.abort(); } });
  on($("d-export"), "close", () => { if (app.dlUrl) { URL.revokeObjectURL(app.dlUrl); app.dlUrl = null; } });
}
export { ASPECTS };
