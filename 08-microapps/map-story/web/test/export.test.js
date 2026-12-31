import test from "node:test";
import assert from "node:assert/strict";
import { frameSize, avcLevel, avcCandidates, bitrate, qualityOptions, pickEncoder, describePlan, fileName, eta, QUALITIES } from "../src/export/plan.js";
import { encodeWebCodecs, encodeRecorder, Cancelled, sizeLabel, MAX_QUEUE } from "../src/export/encode.js";
import { ArrayBufferTarget, Muxer } from "mp4-muxer";

test("frame sizes: the short side is the quality, the long side follows the aspect, always even", () => {
  assert.deepEqual(frameSize("9:16", "720p"), { W: 720, H: 1280 });
  assert.deepEqual(frameSize("16:9", "1080p"), { W: 1920, H: 1080 });
  assert.deepEqual(frameSize("1:1", "4k"), { W: 2160, H: 2160 });
  assert.deepEqual(frameSize("9:16", "4k"), { W: 2160, H: 3840 });
  assert.deepEqual(frameSize("4:5", "720p"), { W: 720, H: 900 });
  for (const a of ["9:16", "1:1", "16:9", "4:5"]) for (const q of Object.keys(QUALITIES)) {
    const { W, H } = frameSize(a, q);
    assert.equal(W % 2, 0); assert.equal(H % 2, 0);
  }
});

test("H.264 level fits the frame: 720p 3.1, portrait 1080p 4.0, 4K 5.1, 4K60 5.2", () => {
  assert.equal(avcLevel(1280, 720, 30), "1f");
  assert.equal(avcLevel(1080, 1920, 30), "28");
  assert.equal(avcLevel(2160, 3840, 30), "33");
  assert.equal(avcLevel(3840, 2160, 60), "34");
  assert.equal(avcLevel(8000, 8000, 30), null);
  assert.deepEqual(avcCandidates(1280, 720, 30), ["avc1.64001f", "avc1.4d001f", "avc1.42001f"]);
  assert.ok(bitrate(720, 1280, 30) >= 1.5e6 && bitrate(3840, 2160, 60) <= 40e6);
});

test("free buyers see 1080p and 4K locked; Pro sees all three open", () => {
  assert.deepEqual(qualityOptions(false).map((q) => [q.id, q.locked]), [["720p", false], ["1080p", true], ["4k", true]]);
  assert.ok(qualityOptions(true).every((q) => !q.locked));
});

const fakeVE = (maxShort) => ({ isConfigSupported: async (c) => ({ supported: Math.min(c.width, c.height) <= maxShort && c.codec.startsWith("avc1.6400") }) });

test("pickEncoder: WebCodecs at the wanted quality, stepping down when the device can't do 4K", async () => {
  const ok = await pickEncoder({ VideoEncoder: fakeVE(2160) }, { aspect: "9:16", quality: "4k" });
  assert.equal(ok.kind, "webcodecs"); assert.equal(ok.quality, "4k"); assert.equal(ok.config.codec, "avc1.640033"); assert.equal(ok.stepped, null);
  const down = await pickEncoder({ VideoEncoder: fakeVE(1080) }, { aspect: "16:9", quality: "4k" });
  assert.equal(down.quality, "1080p"); assert.equal(down.stepped, "4k");
  assert.match(describePlan(down, 20), /can't encode 4K, so it makes 1080p HD/);
});

test("pickEncoder: MediaRecorder fallback (Firefox on Android), WebM, held to 1080p; nothing at all says so", async () => {
  const MR = { isTypeSupported: (t) => t.startsWith("video/webm") };
  const rec = await pickEncoder({ MediaRecorder: MR, canvasStream: true }, { aspect: "9:16", quality: "4k" });
  assert.equal(rec.kind, "recorder"); assert.equal(rec.ext, "webm"); assert.equal(rec.quality, "1080p");
  assert.match(describePlan(rec, 23.4), /WebM.*takes 24 seconds/);
  const small = await pickEncoder({ MediaRecorder: MR, canvasStream: true }, { aspect: "1:1", quality: "720p" });
  assert.equal(small.quality, "720p"); assert.equal(small.stepped, null);
  const broken = await pickEncoder({ VideoEncoder: { isConfigSupported: async () => { throw new Error("x"); } } }, { aspect: "1:1", quality: "720p" });
  assert.equal(broken.kind, "none");
  assert.match(describePlan(broken, 10), /can't make video files/);
});

test("file names are safe in any script and never empty", () => {
  const plan = { quality: "1080p", ext: "mp4" };
  assert.equal(fileName("The Salt March, 1930!", plan), "the-salt-march-1930-1080p.mp4");
  assert.equal(fileName("తెలంగాణ ఆవిర్భావం", plan), "తెలంగాణ-ఆవిర్భావం-1080p.mp4".normalize("NFKC"));
  assert.equal(fileName("../../etc/passwd", plan), "etc-passwd-1080p.mp4");
  assert.equal(fileName("", plan), "map-story-1080p.mp4");
});

test("eta waits for enough frames, then counts down", () => {
  assert.equal(eta(1, 100, 200), null);
  assert.equal(eta(50, 100, 10000), 10);
  assert.equal(eta(100, 100, 20000), 0);
  assert.equal(sizeLabel(2048), "2 KB");
  assert.equal(sizeLabel(4.2 * 1024 * 1024), "4.2 MB");
});

// Node has no WebCodecs: a minimal EncodedVideoChunk so the real muxer's type check passes.
class EncodedVideoChunk {
  constructor({ type, timestamp, duration, data }) { this.type = type; this.timestamp = timestamp; this.duration = duration; this.data = data; this.byteLength = data.length; }
  copyTo(d) { d.set(this.data); }
}
globalThis.EncodedVideoChunk = globalThis.EncodedVideoChunk || EncodedVideoChunk;

// A fake encoder that hands chunks to the real mp4-muxer, so the test proves the muxer gets valid input and finalises.
function fakes({ failAt = -1, slow = false } = {}) {
  const log = { frames: 0, closed: 0, keys: [], maxQueue: 0 };
  class VideoFrame { constructor(src, o) { this.timestamp = o.timestamp; this.duration = o.duration; } close() { log.closed++; } }
  class VideoEncoder {
    constructor({ output, error }) { this.output = output; this.error = error; this.encodeQueueSize = 0; this.state = "unconfigured"; this.n = 0; }
    configure(c) { this.config = c; this.state = "configured"; }
    encode(frame, { keyFrame }) {
      if (log.frames === failAt) throw new Error("encoder broke");
      log.frames++; log.keys.push(keyFrame);
      this.encodeQueueSize++;
      log.maxQueue = Math.max(log.maxQueue, this.encodeQueueSize);
      const ts = frame.timestamp, dur = frame.duration, first = this.n++ === 0;
      const emit = () => {
        this.encodeQueueSize--;
        const data = new Uint8Array([0, 0, 0, 1, 0x65, 0x88]);
        const chunk = new globalThis.EncodedVideoChunk({ type: keyFrame ? "key" : "delta", timestamp: ts, duration: dur, data });
        this.output(chunk, first ? { decoderConfig: { codec: this.config.codec, codedWidth: this.config.width, codedHeight: this.config.height, description: new Uint8Array([1, 0x64, 0, 0x1f, 0xff, 0xe0, 0, 0]) } } : undefined);
      };
      slow ? setTimeout(emit, 1) : emit();
    }
    async flush() { await new Promise((r) => setTimeout(r, 20)); }
    close() { this.state = "closed"; }
  }
  return { log, VideoFrame, VideoEncoder };
}

const PLAN = { W: 64, H: 64, fps: 30, config: { codec: "avc1.64001f", width: 64, height: 64, bitrate: 1e6, framerate: 30 } };

test("WebCodecs path: every frame drawn, encoded, closed and muxed into an MP4 with a moov box", async () => {
  const f = fakes({ slow: true }), drawn = [], progress = [];
  const blob = await encodeWebCodecs({ plan: PLAN, canvas: {}, frames: 75, draw: (i) => drawn.push(i), ...f, Muxer, ArrayBufferTarget, onProgress: (d, t) => progress.push([d, t]) });
  assert.equal(drawn.length, 75); assert.equal(f.log.frames, 75); assert.equal(f.log.closed, 75);
  assert.deepEqual(progress.at(-1), [75, 75]);
  assert.ok(f.log.maxQueue <= MAX_QUEUE + 1, `queue stayed small (${f.log.maxQueue})`);
  assert.deepEqual(f.log.keys.map((k, i) => (k ? i : -1)).filter((i) => i >= 0), [0, 60], "a key frame every 2 s");
  const bytes = new Uint8Array(await blob.arrayBuffer()), text = new TextDecoder("latin1").decode(bytes);
  assert.equal(blob.type, "video/mp4");
  assert.equal(text.slice(4, 8), "ftyp");
  assert.ok(text.indexOf("moov") < text.indexOf("mdat"), "fast start: index before the data");
});

test("WebCodecs path: Cancel stops at once and closes the encoder; an encoder error comes back as an error", async () => {
  const f = fakes(), ac = new AbortController();
  let n = 0;
  await assert.rejects(encodeWebCodecs({ plan: PLAN, canvas: {}, frames: 300, draw: () => { if (++n === 10) ac.abort(); }, ...f, Muxer, ArrayBufferTarget, signal: ac.signal }), Cancelled);
  assert.ok(f.log.frames <= 11);
  const g = fakes({ failAt: 5 });
  await assert.rejects(encodeWebCodecs({ plan: PLAN, canvas: {}, frames: 30, draw: () => {}, ...g, Muxer, ArrayBufferTarget }), /encoder broke/);
  assert.equal(g.log.closed, 6, "the frame that failed was still closed");
});

test("recorder path: plays in real time, stops at the end, returns the recorded parts; Cancel rejects", async () => {
  let clock = 0;
  const tracks = [{ stopped: false, stop() { this.stopped = true; } }];
  class MR {
    constructor(stream, o) { this.o = o; this.state = "inactive"; }
    start() { this.state = "recording"; }
    stop() { this.state = "inactive"; this.ondataavailable({ data: { size: 3, part: 1 } }); setTimeout(() => this.onstop(), 0); }
  }
  const canvas = { captureStream: () => ({ getTracks: () => tracks }) };
  const plan = { W: 720, H: 1280, fps: 30, mime: "video/webm;codecs=vp9" };
  const drawn = [];
  const blob = await encodeRecorder({ plan, canvas, seconds: 2, drawAt: (t) => drawn.push(t), MediaRecorder: MR, raf: (f) => setTimeout(() => { clock += 0.25; f(); }, 0), clock: () => clock });
  assert.equal(blob.type, "video/webm"); assert.equal(drawn.at(-1), 2); assert.ok(tracks[0].stopped);
  const ac = new AbortController();
  const p = encodeRecorder({ plan, canvas, seconds: 60, drawAt: () => {}, MediaRecorder: MR, signal: ac.signal, raf: (f) => setTimeout(f, 5), clock: () => 0 });
  setTimeout(() => ac.abort(), 20);
  await assert.rejects(p, Cancelled);
});
