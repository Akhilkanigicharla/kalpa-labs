// Turns the story into a video file on the buyer's own device. Two paths:
//  1. WebCodecs + mp4-muxer (MIT, pinned 5.2.2): every frame is drawn by the same renderer as the preview, encoded as H.264,
//     and muxed into an MP4 with the index at the front (fastStart "in-memory"), so it plays while it downloads.
//     Back-pressure: we wait while more than MAX_QUEUE frames sit in the encoder (TravelBoast's crashes were memory; research
//     note §5), and yield to the page every frame so Cancel answers at once.
//  2. MediaRecorder on canvas.captureStream (Firefox on Android has no WebCodecs; caniuse, 22 Dec 2026): the story plays in
//     real time and the recorder saves what it sees (WebM, or MP4 on Safari).
// Everything the browser provides is passed in, so node tests run both paths with fakes.

export const MAX_QUEUE = 8;

export class Cancelled extends Error {
  constructor() { super("Export cancelled."); this.name = "AbortError"; }
}

const tick = () => new Promise((r) => setTimeout(r, 0));

// draw(i) paints frame i onto `canvas`; prepare(i), when given, loads what that frame needs first. audio = {config: {mux}, write(muxer)}
// adds a sound track. Returns a Blob (video/mp4).
export async function encodeWebCodecs({ plan, canvas, frames, draw, prepare = null, audio = null, VideoEncoder, VideoFrame, Muxer, ArrayBufferTarget, onProgress = () => {}, signal, now = () => Date.now() }) {
  const { W, H, fps, config } = plan;
  const target = new ArrayBufferTarget();
  const muxer = new Muxer({ target, video: { codec: "avc", width: W, height: H, frameRate: fps }, ...(audio ? { audio: { codec: audio.config.mux, numberOfChannels: 2, sampleRate: 48000 } } : {}), fastStart: "in-memory", firstTimestampBehavior: "offset" });
  let failure = null;
  const encoder = new VideoEncoder({
    output: (chunk, meta) => { try { muxer.addVideoChunk(chunk, meta); } catch (e) { failure = failure || e; } },
    error: (e) => { failure = failure || e; },
  });
  encoder.configure(config);
  const t0 = now(), step = 1e6 / fps, keyEvery = Math.max(1, fps * 2);
  try {
    for (let i = 0; i < frames; i++) {
      if (signal && signal.aborted) throw new Cancelled();
      if (failure) throw failure;
      if (prepare) await prepare(i);
      draw(i);
      const frame = new VideoFrame(canvas, { timestamp: Math.round(i * step), duration: Math.round(step) });
      try { encoder.encode(frame, { keyFrame: i % keyEvery === 0 }); } finally { frame.close(); }
      while (encoder.encodeQueueSize > MAX_QUEUE) {
        if (signal && signal.aborted) throw new Cancelled();
        await tick();
      }
      onProgress(i + 1, frames, now() - t0);
      await tick();
    }
    await encoder.flush();
    if (failure) throw failure;
    if (audio) await audio.write(muxer);
    muxer.finalize();
    return new Blob([target.buffer], { type: "video/mp4" });
  } finally {
    try { if (encoder.state !== "closed") encoder.close(); } catch { /* already closed */ }
  }
}

// Real-time path. drawAt(t) paints the frame at t seconds. `clock` gives seconds since start (performance.now in the app).
export function encodeRecorder({ plan, canvas, seconds, drawAt, MediaRecorder, onProgress = () => {}, signal, raf = (f) => setTimeout(f, 16), clock }) {
  return new Promise((resolve, reject) => {
    const stream = canvas.captureStream(plan.fps);
    const rec = new MediaRecorder(stream, { mimeType: plan.mime, videoBitsPerSecond: Math.round(plan.W * plan.H * plan.fps * 0.1) });
    const parts = [];
    let done = false, start = null;
    const stop = (err) => {
      if (done) return;
      done = true;
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        if (err) reject(err);
        else resolve(new Blob(parts, { type: plan.mime.split(";")[0] }));
      };
      try { rec.state !== "inactive" ? rec.stop() : rec.onstop(); } catch (e) { reject(e); }
    };
    rec.ondataavailable = (e) => { if (e.data && e.data.size) parts.push(e.data); };
    rec.onerror = (e) => stop(e.error || new Error("The browser's recorder stopped."));
    if (signal) signal.addEventListener("abort", () => stop(new Cancelled()), { once: true });
    drawAt(0);
    rec.start(1000);
    const loop = () => {
      if (done) return;
      if (start === null) start = clock();
      const t = Math.min(seconds, clock() - start);
      drawAt(t);
      onProgress(Math.round(t * plan.fps), Math.round(seconds * plan.fps), t * 1000);
      if (t >= seconds) stop(null);
      else raf(loop);
    };
    raf(loop);
  });
}

// Bytes -> "4.2 MB" for the done screen.
export function sizeLabel(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
