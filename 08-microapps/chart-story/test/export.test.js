// The MP4 path end to end in node: frames drawn by drawFrame, a fake WebCodecs encoder, the real mp4-muxer (MIT).
// Checks the file is an MP4 (ftyp + moov), progress reaches the end, the free tier stops at 10 s, Cancel stops it,
// and an encoder error is reported instead of hanging.
import test from 'node:test';
import assert from 'node:assert/strict';
import { exportVideo, FPS } from '../web/js/export.js';
import { defaultProject } from '../web/js/project.js';

const ctx = new Proxy({}, { get: (o, k) => (k in o ? o[k] : k === 'measureText' ? (s) => ({ width: String(s).length * 9 }) : () => {}), set: (o, k, v) => ((o[k] = v), true) });
const makeCanvas = (w, h) => ({ width: w, height: h, getContext: () => ctx });
// What WebCodecs hands the muxer (the muxer checks the type).
globalThis.EncodedVideoChunk ||= class EncodedVideoChunk {
  constructor({ type, timestamp, duration, data }) { Object.assign(this, { type, timestamp, duration, byteLength: data.length }); this.data = data; }
  copyTo(b) { b.set(this.data); }
};

function fakeG({ failAt = -1 } = {}) {
  let n = 0;
  class VideoFrame { constructor(c, o) { this.timestamp = o.timestamp; } close() {} }
  class VideoEncoder {
    static async isConfigSupported(cfg) { return { supported: cfg.codec === 'avc1.42001f' || cfg.codec === 'avc1.420033', config: cfg }; }
    constructor({ output, error }) { this.output = output; this.error = error; this.state = 'unconfigured'; this.encodeQueueSize = 0; }
    configure(cfg) { this.cfg = cfg; this.state = 'configured'; }
    encode(frame, { keyFrame }) {
      if (n === failAt) { this.error(new Error('encoder broke')); n++; return; }
      const data = new Uint8Array([0, 0, 0, 2, 9, n++ & 255]);
      const chunk = new EncodedVideoChunk({ type: keyFrame ? 'key' : 'delta', timestamp: frame.timestamp, duration: Math.round(1e6 / FPS), data });
      const meta = keyFrame && frame.timestamp === 0 ? { decoderConfig: { codec: this.cfg.codec, codedWidth: this.cfg.width, codedHeight: this.cfg.height, description: new Uint8Array([1, 66, 0, 31, 255, 225, 0, 4, 103, 66, 0, 31, 1, 0, 4, 104, 206, 60, 128]) } } : undefined;
      this.output(chunk, meta);
    }
    async flush() {}
    close() { this.state = 'closed'; }
  }
  return { VideoEncoder, VideoFrame };
}

function project(seconds) {
  const p = defaultProject({ names: ['A', 'B', 'C'], periods: ['2020', '2021', '2022'], values: [[1, 2, 3], [3, 2, 1], [2, 2, 2]], notes: [] });
  p.scenes = [{ id: 's1', type: 'chart', duration: seconds, caption: 'hello there' }];
  return p;
}

test('free export: a real MP4 of 10 s at 720p, progress to the last frame', async () => {
  const seen = [];
  const r = await exportVideo(project(30), { size: 1080, pro: false, makeCanvas, g: fakeG(), onProgress: (d, t) => seen.push([d, t]) });
  assert.equal(r.type, 'mp4'); assert.equal(r.seconds, 10); assert.deepEqual([r.w, r.h], [720, 1280]);
  const head = new Uint8Array(await r.blob.arrayBuffer());
  const txt = new TextDecoder('latin1').decode(head);
  assert.equal(txt.slice(4, 8), 'ftyp'); assert.ok(txt.includes('moov') && txt.includes('mdat') && txt.includes('avcC'));
  assert.deepEqual(seen.at(-1), [10 * FPS, 10 * FPS]);
});

test('Pro export keeps the full length and chosen size', async () => {
  const r = await exportVideo(project(12), { size: 2160, pro: true, makeCanvas, g: fakeG() });
  assert.equal(r.seconds, 12); assert.deepEqual([r.w, r.h], [2160, 3840]);
});

test('Cancel stops the export with AbortError', async () => {
  const ac = new AbortController();
  const p = exportVideo(project(30), { pro: true, makeCanvas, g: fakeG(), signal: ac.signal, onProgress: (d) => { if (d > 30) ac.abort(); } });
  await assert.rejects(p, (e) => e.name === 'AbortError');
});

test('an encoder error is reported, not left hanging', async () => {
  await assert.rejects(exportVideo(project(5), { pro: true, makeCanvas, g: fakeG({ failAt: 40 }) }), /encoder broke/);
});

test('no H.264 and no MediaRecorder: a plain-words error', async () => {
  const g = { VideoEncoder: { isConfigSupported: async () => ({ supported: false }) }, VideoFrame: class {} };
  await assert.rejects(exportVideo(project(5), { makeCanvas, g }), /cannot make videos/);
});
