// Video export on the buyer's own device. MP4 (H.264) through WebCodecs + mp4-muxer (MIT); where WebCodecs or H.264
// encoding is missing (older Safari, Firefox before 130), a WebM recorded in real time with MediaRecorder.
// Frames are drawn by the same drawFrame as the preview. Progress is reported; an AbortSignal cancels.
import { drawFrame } from './draw.js';
import { timeline, ASPECTS, exportSeconds } from './project.js';

export const FPS = 30;
export const SIZES = { 720: { label: '720p', pro: false, bitrate: 5e6 }, 1080: { label: '1080p', pro: true, bitrate: 10e6 }, 2160: { label: '4K', pro: true, bitrate: 35e6 } };

// Frame size for an aspect at a size class (the short side = size). Always even numbers, as H.264 needs.
export function frameSize(aspect, size) {
  const [w, h] = ASPECTS[aspect] || ASPECTS['9:16'];
  const k = size / Math.min(w, h);
  const even = (x) => 2 * Math.round((x * k) / 2);
  return [even(w), even(h)];
}

// H.264 profiles to try, best first. Level 5.1 covers 4K at 30 fps; 4.0 covers 1080p.
export function codecsFor(w, h) {
  const big = w * h > 1920 * 1088;
  return big ? ['avc1.640033', 'avc1.4d0033', 'avc1.420033'] : ['avc1.640028', 'avc1.4d0028', 'avc1.42001f'];
}

export function plan(p, { size = 720, pro = false } = {}) {
  const tl = timeline(p);
  const seconds = exportSeconds(tl, pro);
  const [w, h] = frameSize(p.style.aspect, pro ? size : 720);
  return { tl, seconds, w, h, frames: Math.max(1, Math.round(seconds * FPS)), watermark: !pro };
}

async function pickConfig(w, h, bitrate, VE) {
  for (const codec of codecsFor(w, h)) {
    const cfg = { codec, width: w, height: h, bitrate, framerate: FPS, latencyMode: 'quality', avc: { format: 'avc' } };
    try { const r = await VE.isConfigSupported(cfg); if (r && r.supported) return r.config; } catch { /* try the next one */ }
  }
  return null;
}

export async function canMp4(w, h, g = globalThis) {
  if (!g.VideoEncoder || !g.VideoFrame) return false;
  return !!(await pickConfig(w, h, 5e6, g.VideoEncoder));
}

const tick = () => new Promise((r) => setTimeout(r, 0));

// -> { blob, type: 'mp4'|'webm', w, h, seconds }. onProgress(done, total). Throws DOMException AbortError on cancel.
export async function exportVideo(p, { size = 720, pro = false, signal, onProgress = () => {}, makeCanvas, g = globalThis } = {}) {
  const pl = plan(p, { size, pro });
  const canvas = makeCanvas(pl.w, pl.h);
  const ctx = canvas.getContext('2d', { alpha: false });
  const cfg = g.VideoEncoder ? await pickConfig(pl.w, pl.h, SIZES[pro ? size : 720].bitrate, g.VideoEncoder) : null;
  if (cfg) return mp4(p, pl, canvas, ctx, cfg, { signal, onProgress, g });
  return webm(p, pl, canvas, ctx, { signal, onProgress, g });
}

async function mp4(p, pl, canvas, ctx, cfg, { signal, onProgress, g }) {
  const { Muxer, ArrayBufferTarget } = await import('../vendor/mp4-muxer.min.js');
  const target = new ArrayBufferTarget();
  const muxer = new Muxer({ target, video: { codec: 'avc', width: pl.w, height: pl.h, frameRate: FPS }, fastStart: 'in-memory' });
  let failed = null;
  const enc = new g.VideoEncoder({ output: (chunk, meta) => muxer.addVideoChunk(chunk, meta), error: (e) => { failed = e; } });
  enc.configure(cfg);
  try {
    for (let i = 0; i < pl.frames; i++) {
      if (signal && signal.aborted) throw new DOMException('Export cancelled', 'AbortError');
      if (failed) throw failed;
      drawFrame(ctx, pl.w, pl.h, p, i / FPS, { watermark: pl.watermark, tl: pl.tl });
      const frame = new g.VideoFrame(canvas, { timestamp: Math.round((i * 1e6) / FPS), duration: Math.round(1e6 / FPS) });
      enc.encode(frame, { keyFrame: i % (FPS * 2) === 0 });
      frame.close();
      while (enc.encodeQueueSize > 6) await tick();   // back-pressure: memory stays flat on long 4K videos
      if (i % 5 === 0) { onProgress(i + 1, pl.frames); await tick(); }
    }
    await enc.flush();
    if (failed) throw failed;
    muxer.finalize();
  } finally {
    if (enc.state !== 'closed') enc.close();
  }
  onProgress(pl.frames, pl.frames);
  return { blob: new Blob([target.buffer], { type: 'video/mp4' }), type: 'mp4', w: pl.w, h: pl.h, seconds: pl.seconds };
}

function webm(p, pl, canvas, ctx, { signal, onProgress, g }) {
  return new Promise((resolve, reject) => {
    if (!canvas.captureStream || !g.MediaRecorder) { reject(new Error('This browser cannot make videos. Please use the latest Chrome, Edge or Safari.')); return; }
    const type = ['video/webm;codecs=vp9', 'video/webm;codecs=vp8', 'video/webm'].find((t) => g.MediaRecorder.isTypeSupported(t));
    if (!type) { reject(new Error('This browser cannot record video. Please use the latest Chrome, Edge or Safari.')); return; }
    const rec = new g.MediaRecorder(canvas.captureStream(FPS), { mimeType: type, videoBitsPerSecond: SIZES[720].bitrate });
    const parts = [];
    let start = 0, raf = 0, stopped = false;
    rec.ondataavailable = (e) => { if (e.data && e.data.size) parts.push(e.data); };
    rec.onstop = () => {
      if (signal && signal.aborted) { reject(new DOMException('Export cancelled', 'AbortError')); return; }
      resolve({ blob: new Blob(parts, { type: 'video/webm' }), type: 'webm', w: pl.w, h: pl.h, seconds: pl.seconds });
    };
    const stop = () => { if (!stopped) { stopped = true; g.cancelAnimationFrame(raf); rec.stop(); } };
    if (signal) signal.addEventListener('abort', stop, { once: true });
    const step = (now) => {
      if (!start) start = now;
      const t = (now - start) / 1000;
      drawFrame(ctx, pl.w, pl.h, p, Math.min(t, pl.seconds), { watermark: pl.watermark, tl: pl.tl });
      onProgress(Math.min(pl.frames, Math.round(t * FPS)), pl.frames);
      if (t >= pl.seconds) { stop(); return; }
      raf = g.requestAnimationFrame(step);
    };
    rec.start(1000);
    raf = g.requestAnimationFrame(step);
  });
}

export function fileName(p, res) {
  const slug = String(p.title || 'chart-story').toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40) || 'chart-story';
  return `${slug}-${res.w}x${res.h}.${res.type}`;
}
