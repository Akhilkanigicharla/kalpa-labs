// Export planning: frame size for an aspect and quality, the H.264 level and bitrate for that size, and which encoder this
// browser has. Pure functions (the browser's VideoEncoder / MediaRecorder are passed in), so node tests cover every branch.
//
// Tiers follow the research note (§1, Mult.dev's split): free = 720p with the Kalpa mark; Pro = 1080p and 4K, no mark.
// 4K is only offered when this device's encoder says it can (VideoEncoder.isConfigSupported); otherwise the plan steps down
// and says so in words (Mult.dev buyers asked for 4K; a crash at frame 900 is worse than an honest 1080p).

import { ASPECTS } from "../story/schema.js";

export const QUALITIES = Object.freeze({
  "720p": { short: 720, pro: false, label: "720p" },
  "1080p": { short: 1080, pro: true, label: "1080p HD" },
  "4k": { short: 2160, pro: true, label: "4K" },
});
export const ORDER = ["4k", "1080p", "720p"];

const even = (n) => Math.max(2, Math.round(n / 2) * 2);

// Short side = the quality's height; the long side follows the aspect. 9:16 720p -> 720 x 1280.
export function frameSize(aspect, quality) {
  const a = ASPECTS[aspect] || 9 / 16, q = QUALITIES[quality] || QUALITIES["720p"];
  return a >= 1 ? { W: even(q.short * a), H: q.short } : { W: q.short, H: even(q.short / a) };
}

// H.264 High profile, level by macroblocks per frame and per second (ITU-T H.264 Table A-1).
const LEVELS = [
  { id: "1f", fs: 3600, mbps: 108000 }, // 3.1
  { id: "20", fs: 5120, mbps: 216000 }, // 3.2
  { id: "28", fs: 8192, mbps: 245760 }, // 4.0
  { id: "2a", fs: 8704, mbps: 522240 }, // 4.2
  { id: "32", fs: 22080, mbps: 589824 }, // 5.0
  { id: "33", fs: 36864, mbps: 983040 }, // 5.1
  { id: "34", fs: 36864, mbps: 2073600 }, // 5.2
];
export function avcLevel(W, H, fps) {
  const fs = Math.ceil(W / 16) * Math.ceil(H / 16), rate = fs * fps;
  const l = LEVELS.find((x) => fs <= x.fs && rate <= x.mbps);
  return l ? l.id : null;
}
// Profiles tried in order: High, Main, Baseline (older Android encoders only do Baseline).
export function avcCandidates(W, H, fps) {
  const lv = avcLevel(W, H, fps);
  return lv ? ["6400", "4d00", "4200"].map((p) => `avc1.${p}${lv}`) : [];
}

// About 0.1 bits per pixel per frame: map videos are flat colour, so this is generous and still small (720p30 ≈ 2.8 Mbit/s).
export const bitrate = (W, H, fps) => Math.round(Math.min(40e6, Math.max(1.5e6, W * H * fps * 0.1)));

// What the buyer may pick. Locked rows stay visible with a lock (they show what Pro adds) but can't be chosen.
export function qualityOptions(pro) {
  return ["720p", "1080p", "4k"].map((id) => ({ id, ...QUALITIES[id], locked: QUALITIES[id].pro && !pro }));
}

const RECORDER_TYPES = ["video/mp4;codecs=avc1.42E01E", "video/mp4", "video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm"];

// Picks the encoder for a wanted quality, stepping down when the device can't do it. env = {VideoEncoder, MediaRecorder,
// canvasStream}. Returns {kind: "webcodecs", config, quality, W, H, stepped} | {kind: "recorder", mime, ext, ...} | {kind: "none"}.
export async function pickEncoder(env, { aspect, quality, fps = 30 }) {
  const start = Math.max(0, ORDER.indexOf(quality));
  const VE = env && env.VideoEncoder;
  if (VE && typeof VE.isConfigSupported === "function") {
    for (let i = start; i < ORDER.length; i++) {
      const q = ORDER[i], { W, H } = frameSize(aspect, q);
      for (const codec of avcCandidates(W, H, fps)) {
        const config = { codec, width: W, height: H, bitrate: bitrate(W, H, fps), framerate: fps, avc: { format: "avc" }, latencyMode: "quality" };
        let ok = false;
        try { ok = !!(await VE.isConfigSupported(config)).supported; } catch { ok = false; }
        if (ok) return { kind: "webcodecs", config, quality: q, W, H, fps, ext: "mp4", mime: "video/mp4", stepped: q !== ORDER[start] ? ORDER[start] : null };
      }
    }
  }
  const MR = env && env.MediaRecorder;
  if (MR && env.canvasStream) {
    const mime = RECORDER_TYPES.find((t) => { try { return MR.isTypeSupported(t); } catch { return false; } });
    if (mime) {
      // The recorder plays the story in real time on this tab, so it is held to 1080p to keep frames from dropping.
      const q = ORDER.indexOf(quality) < ORDER.indexOf("1080p") ? "1080p" : quality, { W, H } = frameSize(aspect, q);
      return { kind: "recorder", mime, ext: mime.startsWith("video/mp4") ? "mp4" : "webm", quality: q, W, H, fps, stepped: q !== quality ? quality : null };
    }
  }
  return { kind: "none" };
}

// One line for the export dialog, before the buyer starts.
export function describePlan(plan, seconds) {
  if (plan.kind === "none") return "This browser can't make video files. Please open Map Story in Chrome, Edge, Safari 17+ or Firefox on a computer.";
  const size = `${plan.W} × ${plan.H}`;
  const step = plan.stepped ? ` This device can't encode ${QUALITIES[plan.stepped].label}, so it makes ${QUALITIES[plan.quality].label}.` : "";
  if (plan.kind === "webcodecs") return `MP4 (H.264), ${size}, ${plan.fps} frames a second, made on this device.${step}`;
  const kind = plan.ext === "mp4" ? "MP4" : "WebM";
  return `${kind}, ${size}. This browser records the story while it plays, so export takes ${Math.ceil(seconds)} seconds; keep this tab open and in front.${step}`;
}

// File name from the story title: letters, digits and dashes only (any script), never empty.
export function fileName(title, plan) {
  const base = String(title || "").normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu, "-").replace(/^-+|-+$/g, "").slice(0, 48) || "map-story";
  return `${base}-${plan.quality}.${plan.ext}`;
}

// Time left from frames done, for the progress line. Null until there is enough to go on.
export function eta(done, total, elapsedMs) {
  if (done < 3 || elapsedMs < 400) return null;
  return Math.max(0, Math.round(((total - done) * elapsedMs) / done / 1000));
}
