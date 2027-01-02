// Export: quality choice, encoder plan, the export run with progress and cancel, and the finished file.

import { encodeRecorder, encodeWebCodecs, sizeLabel } from "../export/encode.js";
import { describePlan, eta, fileName, pickEncoder, qualityOptions } from "../export/plan.js";
import { createRenderer } from "../render/frame.js";
import { compile } from "../story/compile.js";
import { $, clear, clock, on, show, text, toast } from "../ui/dom.js";
import { ArrayBufferTarget, Muxer } from "mp4-muxer";
import { app, edit, story } from "./ctx.js";
import { play } from "./preview.js";
import { openPro } from "./pro.js";
import { placesSettled } from "./places.js";
import { pay } from "./pay.js";
import { fillStory } from "./story-ui.js";

export const xs = (name) => { for (const k of ["pick", "run", "done", "fail"]) show($("x-" + k), k === name); };
export let wanted = "720p";
export async function openExport(want) {
  if (!app.compiled) return;
  play(false);
  app.autosave.flush();
  $("x-name").value = story().title;
  const box = clear($("x-q"));
  const opts = qualityOptions(app.pro.pro);
  if (opts.some((o) => o.id === want)) wanted = want;
  else if (!app.pro.pro || !opts.some((o) => o.id === wanted)) wanted = app.pro.pro ? "1080p" : "720p";
  for (const o of opts) {
    const l = document.createElement("label"), r = document.createElement("input"), s = document.createElement("span");
    r.type = "radio"; r.name = "quality"; r.value = o.id; r.checked = o.id === wanted;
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
  show($("x-night"), night());
  xs("pick");
  $("d-export").showModal();
  $("x-go").disabled = true;
  await placesSettled(4000);
  const iss = app.compiled.issues.length;
  text($("x-issues"), iss ? `${iss} place name${iss === 1 ? "" : "s"} can't be found and will be left out. Check the list under the preview.` : "");
  show($("x-issues"), !!iss);
  await planNow();
}
// What a free user pays for: a size above 720p, or the night look at any size. The button stays live; pressing it opens the payment.
const night = () => story().style === "night" && !app.pro.pro;
const bigSize = (p) => p.quality !== "720p" && !app.pro.pro;
const needsPro = (p) => !!p && p.kind !== "none" && (bigSize(p) || night());
// After paying, here or on the next visit: the size that was asked for, straight to the finished file.
export async function carryOn({ quality }) {
  if (app.exporting || !app.compiled) return;
  if ($("d-export").open) $("d-export").close();
  await openExport(quality);
  await runExport();
}
export let planned = null;
let asked = 0; // each choice of size asks the browser again; only the newest answer counts
export async function planNow() {
  const mine = ++asked;
  $("x-go").disabled = true;
  text($("x-plan"), "Checking what this device can make…");
  const env = { VideoEncoder: window.VideoEncoder, MediaRecorder: window.MediaRecorder, canvasStream: typeof HTMLCanvasElement !== "undefined" && "captureStream" in HTMLCanvasElement.prototype };
  const plan = await pickEncoder(env, { aspect: story().aspect, quality: wanted, fps: story().fps });
  if (mine !== asked) return;
  planned = plan;
  text($("x-plan"), describePlan(planned, app.compiled.total));
  $("x-go").disabled = planned.kind === "none";
  text($("x-pay"), `${bigSize(planned) ? "This size is part of Pro. " : ""}You pay once, right here, and your video starts.`);
  show($("x-pay"), needsPro(planned));
}
export async function runExport() {
  if (!planned || planned.kind === "none") return;
  const plan = planned, st = story(), compiled = compile(st, app.world), watermark = !app.pro.pro;
  if (needsPro(plan)) { if (!pay({ want: { quality: wanted }, then: carryOn })) openPro(); return; }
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
export function finishExport(blob, plan, st, compiled) {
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
export function bindExport() {
  on($("ms-export-open"), "click", () => openExport());
  on($("x-go"), "click", runExport);
  on($("x-name"), "input", (e) => { edit((st) => ({ ...st, title: e.target.value, named: !!e.target.value.trim() }), "title"); fillStory(); });
  on($("x-cancel"), "click", () => app.exporting && app.exporting.abort());
  on($("x-retry"), "click", () => { xs("pick"); planNow(); });
  on($("x-lower"), "click", () => { wanted = "720p"; for (const r of document.querySelectorAll("input[name=quality]")) r.checked = r.value === "720p"; xs("pick"); planNow(); });
  on($("x-again"), "click", () => { xs("pick"); planNow(); });
  on($("x-to-atlas"), "click", () => { edit((st) => ({ ...st, style: "atlas" })); fillStory(); show($("x-night"), false); planNow(); });
  on($("x-to-pro"), "click", () => { $("d-export").close(); openPro(); });
  on($("d-export"), "cancel", (e) => { if (app.exporting) { e.preventDefault(); toast("Press Cancel to stop the export."); } });
  on($("d-export-x"), "click", (e) => { if (app.exporting) { e.preventDefault(); app.exporting.abort(); } });
  on($("d-export"), "close", () => { if (app.dlUrl) { URL.revokeObjectURL(app.dlUrl); app.dlUrl = null; } });
}
