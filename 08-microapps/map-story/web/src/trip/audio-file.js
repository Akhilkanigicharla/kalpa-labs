// A buyer's own music file: reads its length before unpacking it (a two-hour mix would fill a phone's memory), then unpacks it
// on the device. Nothing is uploaded.
import { peekSeconds } from "./audio-length.js";
import { RATE } from "./sound.js";

export { peekSeconds };

export const MAX_MB = 40,
  MAX_MIN = 10;
export const ACCEPT = ".mp3,.m4a,.aac,.wav,.ogg,.opus,.flac,audio/*";
export class AudioProblem extends Error {
  constructor(m) {
    super(m);
    this.name = "AudioProblem";
  }
}
export const minutes = (s) => (s < 90 ? `${Math.round(s)} seconds` : `${Math.round(s / 60)} minutes`);
export function check(size, seconds) {
  if (!size) throw new AudioProblem("That file is empty. Pick another one.");
  if (size > MAX_MB * 1048576)
    throw new AudioProblem(
      `That file is ${Math.round(size / 1048576)} MB. Pick one up to ${MAX_MB} MB, or save it as an MP3 first.`,
    );
  if (seconds > MAX_MIN * 60 + 1)
    throw new AudioProblem(`That file is ${minutes(seconds)} long. Pick one up to ${MAX_MIN} minutes.`);
}
export async function unpack(bytes, OAC = globalThis.OfflineAudioContext || globalThis.webkitOfflineAudioContext) {
  if (!OAC) throw new AudioProblem("This browser can't open audio files here. Try Chrome, Edge or Safari.");
  let a;
  try {
    a = await new OAC(2, 1, RATE).decodeAudioData(bytes);
  } catch {
    throw new AudioProblem("This file can't be read as audio. It may be damaged or protected. Try an MP3, M4A or WAV.");
  }
  return [a.getChannelData(0), a.numberOfChannels > 1 ? a.getChannelData(1) : a.getChannelData(0)];
}
// File -> {name, seconds, sound}. Throws AudioProblem with words a buyer can act on.
export async function openAudio(file, OAC) {
  check(file.size, 0);
  if (/^(video|image|text)\//.test(file.type) && !/mp4|webm|ogg/.test(file.type))
    throw new AudioProblem("That is not an audio file. Pick an MP3, M4A or WAV.");
  const buf = await file.arrayBuffer().catch(() => {
    throw new AudioProblem("The file could not be opened. Download it to this device first, then pick it again.");
  });
  const s = peekSeconds(new Uint8Array(buf));
  if (s) check(file.size, s);
  const sound = await unpack(buf, OAC),
    seconds = sound[0].length / RATE;
  check(file.size, seconds);
  if (seconds < 1) throw new AudioProblem("That sound is shorter than a second. Pick a longer one.");
  return {
    name: String(file.name || "Your audio")
      .replace(/[\u0000-\u001f\u202a-\u202e\u2066-\u2069]/g, "")
      .slice(0, 80),
    seconds,
    sound,
  };
}
// Loudest point in each of n slices, 0 to 1, for the little picture of the sound.
export function shape(sound, n = 120) {
  const d = sound[0],
    k = Math.max(1, Math.floor(d.length / n)),
    out = [];
  let top = 0;
  for (let i = 0; i < n; i++) {
    let p = 0;
    for (let j = i * k, e = Math.min(d.length, j + k); j < e; j += 11) p = Math.max(p, Math.abs(d[j]));
    out.push(p);
    top = Math.max(top, p);
  }
  return out.map((p) => (top ? p / top : 0));
}
