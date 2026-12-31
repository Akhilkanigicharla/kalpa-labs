// A buyer's own music file: reads its length before unpacking it (a two-hour mix would fill a phone's memory), then unpacks it
// on the device. Nothing is uploaded.
import { RATE } from "./sound.js";

export const MAX_MB = 40, MAX_MIN = 10;
export const ACCEPT = ".mp3,.m4a,.aac,.wav,.ogg,.opus,.flac,audio/*";
export class AudioProblem extends Error { constructor(m) { super(m); this.name = "AudioProblem"; } }
const txt = (b, i, n) => String.fromCharCode(...b.subarray(i, i + n));
const MP3 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320], MP3B = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160], HZ = [44100, 48000, 32000];

// Seconds of sound, or null when this kind of file doesn't say (the browser then finds out by unpacking it).
export function peekSeconds(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  try {
    if (txt(b, 0, 4) === "RIFF" && txt(b, 8, 4) === "WAVE") {
      let rate = 0; for (let i = 12; i + 8 <= b.length;) { const id = txt(b, i, 4), n = v.getUint32(i + 4, true); if (id === "fmt ") rate = v.getUint32(i + 16, true); if (id === "data") return rate ? Math.min(n, b.length - i - 8) / rate : null; i += 8 + n + (n & 1); }
      return null;
    }
    if (txt(b, 4, 4) === "ftyp") {
      const walk = (i, end) => { while (i + 8 <= end) { let n = v.getUint32(i), id = txt(b, i + 4, 4), h = 8; if (n === 1) { n = Number(v.getBigUint64(i + 8)); h = 16; } if (n === 0) n = end - i; if (n < h) return null; if (id === "moov") return walk(i + h, Math.min(end, i + n)); if (id === "mvhd") { const p = i + h, big = b[p] === 1, s = v.getUint32(p + (big ? 20 : 12)), d = big ? Number(v.getBigUint64(p + 24)) : v.getUint32(p + 16); return s ? d / s : null; } i += n; } return null; };
      return walk(0, b.length);
    }
    let i = txt(b, 0, 3) === "ID3" ? 10 + ((b[6] & 127) << 21 | (b[7] & 127) << 14 | (b[8] & 127) << 7 | (b[9] & 127)) : 0;
    for (const stop = Math.min(b.length - 200, i + 65536); i < stop; i++) {
      if (b[i] !== 255 || (b[i + 1] & 0xe6) !== 0xe2) continue; // a layer 3 frame
      const v1 = (b[i + 1] >> 3 & 3) === 3, ver = b[i + 1] >> 3 & 3, kb = (v1 ? MP3 : MP3B)[b[i + 2] >> 4], hz = HZ[b[i + 2] >> 2 & 3]; if (!kb || !hz || ver === 1) continue;
      const rate = v1 ? hz : ver === 2 ? hz / 2 : hz / 4, mono = b[i + 3] >> 6 === 3, x = i + 4 + (v1 ? (mono ? 17 : 32) : mono ? 9 : 17), tag = txt(b, x, 4);
      if ((tag === "Xing" || tag === "Info") && b[x + 7] & 1) return v.getUint32(x + 8) * (v1 ? 1152 : 576) / rate;
      return (b.length - i) * 8 / (kb * 1000);
    }
  } catch { /* a cut-off header: let the browser try */ }
  return null;
}
export const minutes = (s) => (s < 90 ? `${Math.round(s)} seconds` : `${Math.round(s / 60)} minutes`);
export function check(size, seconds) {
  if (!size) throw new AudioProblem("That file is empty. Pick another one.");
  if (size > MAX_MB * 1048576) throw new AudioProblem(`That file is ${Math.round(size / 1048576)} MB. Pick one up to ${MAX_MB} MB, or save it as an MP3 first.`);
  if (seconds > MAX_MIN * 60 + 1) throw new AudioProblem(`That file is ${minutes(seconds)} long. Pick one up to ${MAX_MIN} minutes.`);
}
export async function unpack(bytes, OAC = globalThis.OfflineAudioContext || globalThis.webkitOfflineAudioContext) {
  if (!OAC) throw new AudioProblem("This browser can't open audio files here. Try Chrome, Edge or Safari.");
  let a; try { a = await new OAC(2, 1, RATE).decodeAudioData(bytes); } catch { throw new AudioProblem("This file can't be read as audio. It may be damaged or protected. Try an MP3, M4A or WAV."); }
  return [a.getChannelData(0), a.numberOfChannels > 1 ? a.getChannelData(1) : a.getChannelData(0)];
}
// File -> {name, seconds, sound}. Throws AudioProblem with words a buyer can act on.
export async function openAudio(file, OAC) {
  check(file.size, 0); if (/^(video|image|text)\//.test(file.type) && !/mp4|webm|ogg/.test(file.type)) throw new AudioProblem("That is not an audio file. Pick an MP3, M4A or WAV.");
  const buf = await file.arrayBuffer().catch(() => { throw new AudioProblem("The file could not be opened. Download it to this device first, then pick it again."); });
  const s = peekSeconds(new Uint8Array(buf)); if (s) check(file.size, s);
  const sound = await unpack(buf, OAC), seconds = sound[0].length / RATE; check(file.size, seconds);
  if (seconds < 1) throw new AudioProblem("That sound is shorter than a second. Pick a longer one.");
  return { name: String(file.name || "Your audio").replace(/[\u0000-\u001f\u202a-\u202e\u2066-\u2069]/g, "").slice(0, 80), seconds, sound };
}
// Loudest point in each of n slices, 0 to 1, for the little picture of the sound.
export function shape(sound, n = 120) {
  const d = sound[0], k = Math.max(1, Math.floor(d.length / n)), out = []; let top = 0;
  for (let i = 0; i < n; i++) { let p = 0; for (let j = i * k, e = Math.min(d.length, j + k); j < e; j += 11) p = Math.max(p, Math.abs(d[j])); out.push(p); top = Math.max(top, p); }
  return out.map((p) => (top ? p / top : 0));
}
