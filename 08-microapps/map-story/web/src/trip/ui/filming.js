// Making the file: every frame is drawn with its own map pictures loaded, then packed into the video with the sound.
import { ArrayBufferTarget, Muxer } from "mp4-muxer";
import { Cancelled, encodeRecorder, encodeWebCodecs } from "../../export/encode.js";
import { TripScene } from "../scene.js";
import { addSound } from "../audio-track.js";
import { soundFor } from "./sound-ui.js";
import { flagNow, country } from "../flags.js";
import { $, text } from "../../ui/dom.js";
import { app, trip } from "./ctx.js";

// Keeps the page open and the screen on while a video is made. Returns the function that lets both go again.
export async function holdPage() {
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
async function soundTrack(plan, t, audio) {
  if (!audio) return null;
  try {
    const pcm = await soundFor(plan, t);
    return pcm && { config: audio, write: (muxer) => addSound(muxer, pcm, audio, window.AudioEncoder, window.AudioData) };
  } catch (e) {
    throw Object.assign(new Error("sound"), { say: e && e.name === "AudioProblem" ? e.message : "" });
  }
}
// Makes the file as fast as the device can: each frame waits for its map pictures, then is drawn and packed.
async function makeFast({ audio, plan, canvas, scene, look, onProgress, signal }) {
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
    audio: await soundTrack(scene.plan, trip(), audio),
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
// In: the plan from pickEncoder, the sound choice from pickAudio (or null). Out: {blob, total}, total in seconds.
export async function film(plan, audio, signal, onProgress) {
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
    return { blob: await make({ audio, plan, canvas, scene, look, onProgress, signal }), total: scene.plan.total };
  } finally {
    scene.dispose();
  }
}
