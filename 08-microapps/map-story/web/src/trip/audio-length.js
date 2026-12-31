// How long a sound file is, read from its header alone: WAV, M4A/MP4 and MP3. Nothing is unpacked.
const txt = (b, i, n) => String.fromCharCode(...b.subarray(i, i + n));
const MP3 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320],
  MP3B = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160],
  HZ = [44100, 48000, 32000];

// Seconds of sound, or null when this kind of file doesn't say (the browser then finds out by unpacking it).
export function peekSeconds(b) {
  const v = new DataView(b.buffer, b.byteOffset, b.byteLength);
  try {
    if (txt(b, 0, 4) === "RIFF" && txt(b, 8, 4) === "WAVE") return wav(b, v);
    if (txt(b, 4, 4) === "ftyp") return mp4(b, v, 0, b.length);
    return mp3(b, v);
  } catch {
    return null; // header cut short: let the browser try
  }
}
function wav(b, v) {
  let rate = 0;
  for (let i = 12; i + 8 <= b.length; ) {
    const id = txt(b, i, 4),
      n = v.getUint32(i + 4, true);
    if (id === "fmt ") rate = v.getUint32(i + 16, true);
    if (id === "data") return rate ? Math.min(n, b.length - i - 8) / rate : null;
    i += 8 + n + (n & 1);
  }
  return null;
}
// One box of an MP4: its name, where its contents start and where it ends. null when the size makes no sense.
function mp4Box(b, v, i, end) {
  const long = v.getUint32(i) === 1,
    head = long ? 16 : 8,
    size = (long ? Number(v.getBigUint64(i + 8)) : v.getUint32(i)) || end - i;
  return size < head ? null : { id: txt(b, i + 4, 4), from: i + head, to: i + size };
}
function mp4(b, v, i, end) {
  while (i + 8 <= end) {
    const box = mp4Box(b, v, i, end);
    if (!box) return null;
    if (box.id === "moov") return mp4(b, v, box.from, Math.min(end, box.to));
    if (box.id === "mvhd") return movie(b, v, box.from);
    i = box.to;
  }
  return null;
}
function movie(b, v, p) {
  const big = b[p] === 1,
    scale = v.getUint32(p + (big ? 20 : 12)),
    length = big ? Number(v.getBigUint64(p + 24)) : v.getUint32(p + 16);
  return scale ? length / scale : null;
}
// A layer 3 frame header at i: {v1, kb, rate}, or null.
function frame(b, i) {
  if (b[i] !== 255 || (b[i + 1] & 0xe6) !== 0xe2) return null;
  const version = (b[i + 1] >> 3) & 3,
    v1 = version === 3,
    kb = (v1 ? MP3 : MP3B)[b[i + 2] >> 4],
    hz = HZ[(b[i + 2] >> 2) & 3];
  if (!kb || !hz || version === 1) return null;
  return { v1, kb, rate: hz / { 3: 1, 2: 2, 0: 4 }[version] };
}
// Where the frame count sits inside the first frame: it depends on the version and on mono or stereo.
function tagAt(b, i, v1) {
  const mono = b[i + 3] >> 6 === 3;
  if (v1) return i + 4 + (mono ? 17 : 32);
  return i + 4 + (mono ? 9 : 17);
}
function mp3(b, v) {
  const id3 = txt(b, 0, 3) === "ID3",
    skip = id3 ? 10 + (((b[6] & 127) << 21) | ((b[7] & 127) << 14) | ((b[8] & 127) << 7) | (b[9] & 127)) : 0;
  for (let i = skip, stop = Math.min(b.length - 200, skip + 65536); i < stop; i++) {
    const f = frame(b, i);
    if (!f) continue;
    const x = tagAt(b, i, f.v1),
      counted = ["Xing", "Info"].includes(txt(b, x, 4)) && b[x + 7] & 1;
    if (counted) return (v.getUint32(x + 8) * (f.v1 ? 1152 : 576)) / f.rate;
    return ((b.length - i) * 8) / (f.kb * 1000);
  }
  return null;
}
