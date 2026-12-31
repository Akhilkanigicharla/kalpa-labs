// The soundtrack: pieces fit the film, levels stay clean, and a buyer's own file is checked before it is unpacked.
import { test } from "node:test";
import assert from "node:assert/strict";
import { RATE, TRACKS, builtInPieces, limit, mix, needs, ownPieces, rms } from "../src/trip/sound.js";
import { AudioProblem, check, openAudio, peekSeconds, shape } from "../src/trip/audio-file.js";
import { clean } from "../src/trip/model.js";

const near = (a, b, t, m) => assert.ok(Math.abs(a - b) <= t, `${m || ""} ${a} should be within ${t} of ${b}`);
const tone = (sec, amp = 0.3, hz = 220) => { const a = new Float32Array(sec * RATE); for (let i = 0; i < a.length; i++) a[i] = amp * Math.sin(2 * Math.PI * hz * i / RATE); return [a, a]; };
const plan = (total) => ({ total, segs: [{ kind: "intro", t0: 0, t1: 2 }, { kind: "move", mode: "train", t0: 2, t1: total - 6 }, { kind: "stay", t0: total - 6, t1: total - 5 }, { kind: "recap", t0: total - 5, t1: total }] });
const opts = (o) => ({ ...clean({}), ...o });

test("built-in music ends with the film, whatever the length, and repeats with no gap", () => {
  for (const total of [6, 15, 40, 84, 130, 300, 700]) for (const { file, end } of Object.values(TRACKS).filter((t) => t.file)) {
    const p = builtInPieces(end + 4, end, total), last = p[p.length - 1]; near(p[0].at, 0, 0.02, `${file} ${total} start`); near(last.at + (end - last.from), Math.max(0.5, total - 2.1), 0.02, `${file} ${total} last hit`);
    for (let i = 1; i < p.length; i++) near(p[i - 1].at + p[i - 1].dur - p[i].at, 1.2, 0.05, `${file} ${total} join`); for (const q of p) assert.ok(q.from >= -1e-6 && q.from + q.dur <= end + 4.001);
  }
});
test("own audio starts where the buyer says, is cut at the film's end, and repeats when it is short", () => {
  assert.deepEqual(ownPieces(200, 30, 20), [{ from: 30, at: 0, dur: 20 }]); const p = ownPieces(6, 0, 20); assert.ok(p.length >= 4); near(p[p.length - 1].at + p[p.length - 1].dur, 20, 0.01); for (let i = 1; i < p.length; i++) assert.ok(p[i].at < p[i - 1].at + p[i - 1].dur); assert.ok(ownPieces(6, 99, 20).length > 1);
});
test("the mix is the film's length, never clips and is never silent in the middle", () => {
  const bank = { upbeat: tone(135, 0.9), "s-train": tone(12, 0.9, 90), "s-arrive": tone(1, 0.9, 500) }, m = mix(plan(30), opts({ musicVol: 100, tripVol: 100 }), bank); assert.equal(m[0].length, 30 * RATE);
  let top = 0; for (const v of m[0]) top = Math.max(top, Math.abs(v)); assert.ok(top <= 0.8 + 1e-6 && top > 0.5); for (let s = 1; s < 27; s++) assert.ok(rms(m, s, 1) > 0.05, `second ${s}`);
});
test("a quiet own file is brought up, fades work, and volume 0 means silence", () => {
  const o = opts({ track: "own", chimes: false, softStart: true }), m = mix(plan(20), o, {}, tone(60, 0.03)); assert.ok(rms(m, 5, 5) > 0.08); assert.ok(rms(m, 0, 0.1) < rms(m, 5, 5) / 4); assert.ok(rms(m, 19.9, 0.1) < rms(m, 5, 5) / 4);
  const q = mix(plan(20), { ...o, musicVol: 0 }, {}, tone(60)); assert.equal(rms(q), 0); assert.deepEqual(needs(plan(20), { ...o, track: "none" }), []); assert.deepEqual(needs(plan(20), opts({})), ["upbeat", "s-train", "s-arrive"]);
});
test("the limiter leaves quiet sound alone and holds a sudden peak", () => { const a = tone(1, 0.2), b = [a[0].slice(), a[1].slice()]; limit(a); assert.deepEqual(a[0][5000], b[0][5000]); b[0][24000] = 3; limit(b); assert.ok(Math.abs(b[0][24000]) <= 0.8 + 1e-6); near(b[0][47000], a[0][47000], 0.02); });

function wav(sec, rate = 8000) { const n = sec * rate * 2, v = new DataView(new ArrayBuffer(44 + n)), w = (i, s) => [...s].forEach((c, j) => v.setUint8(i + j, c.charCodeAt(0))); w(0, "RIFF"); v.setUint32(4, 36 + n, true); w(8, "WAVEfmt "); v.setUint32(16, 16, true); v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); w(36, "data"); v.setUint32(40, n, true); return new Uint8Array(v.buffer); }
test("a file's length is read before it is unpacked", () => {
  assert.equal(peekSeconds(wav(12)), 12); const mp3 = new Uint8Array(160000); for (let i = 0; i < 160000; i += 417) mp3.set([255, 0xfb, 0x90, 0], i); near(peekSeconds(mp3), 10, 0.1);
  const mp4 = new Uint8Array(200), d = new DataView(mp4.buffer), w = (i, s) => [...s].forEach((c, j) => { mp4[i + j] = c.charCodeAt(0); }); d.setUint32(0, 16); w(4, "ftypM4A "); d.setUint32(16, 120); w(20, "moov"); d.setUint32(24, 108); w(28, "mvhd"); d.setUint32(44, 1000); d.setUint32(48, 95000); assert.equal(peekSeconds(mp4), 95); assert.equal(peekSeconds(new Uint8Array(300)), null);
});
test("bad files get plain words", async () => {
  const say = (p, rx) => assert.rejects(p, (e) => e instanceof AudioProblem && rx.test(e.message)), bad = class { decodeAudioData() { return Promise.reject(new Error("x")); } };
  assert.throws(() => check(60e6, 10), /57 MB/); assert.throws(() => check(1000, 3700), /62 minutes/); await say(openAudio(new File([], "a.mp3"), bad), /empty/); await say(openAudio(new File([new Uint8Array(900)], "a.mp3"), bad), /can't be read/); await say(openAudio(new File([wav(700, 1000)], "a.wav"), bad), /12 minutes/); await say(openAudio(new File(["x"], "a.jpg", { type: "image/jpeg" }), bad), /not an audio/); await say(openAudio(new File([new Uint8Array(900)], "a.mp3"), null), /can't open audio/);
  const ok = class { async decodeAudioData() { const a = tone(3)[0]; return { numberOfChannels: 1, getChannelData: () => a }; } }, f = await openAudio(new File([wav(3)], "My\u202e song.wav"), ok); assert.equal(f.seconds, 3); assert.equal(f.name, "My song.wav"); assert.equal(shape(f.sound, 50).length, 50);
});
test("a saved trip keeps its own audio and drops a broken one", () => { const t = clean({ track: "own", own: { id: "a1", name: "x", seconds: 30 }, from: 400, musicVol: 150 }); assert.equal(t.own.id, "a1"); assert.equal(t.from, 29); assert.equal(t.musicVol, 80); assert.equal(clean({ own: { id: "../x", seconds: 3 } }).own, undefined); assert.equal(clean({ track: "road" }).track, "upbeat"); });
test("the page hands a paid unlock to the export (31 Dec 2026: Pro showed as on, but 1080p stayed locked)", async () => {
  const s = await (await import("node:fs/promises")).readFile(new URL("../src/trip/main.js", import.meta.url), "utf8"); assert.match(s, /onPro\(\(s\) => \{\s*app\.pro = s;/); assert.match(s, /\$\("ms-tier"\), "click", openPro/);
});
