// Puts the rendered music into the MP4: AAC where the browser can encode it (Chrome, Edge, Safari 26), Opus otherwise.
const RATE = 48000,
  FRAMES = 4800;
export async function pickAudio(AE) {
  if (!AE || typeof AE.isConfigSupported !== "function") return null;
  for (const [codec, mux] of [
    ["mp4a.40.2", "aac"],
    ["opus", "opus"],
  ]) {
    const config = { codec, sampleRate: RATE, numberOfChannels: 2, bitrate: 160000 };
    try {
      if ((await AE.isConfigSupported(config)).supported) return { ...config, mux };
    } catch {
      /* try the next */
    }
  }
  return null;
}
export async function addSound(muxer, pcm, { mux, ...config }, AudioEncoder, AudioData) {
  let bad = null;
  const enc = new AudioEncoder({
    output: (chunk, meta) => muxer.addAudioChunk(chunk, meta),
    error: (e) => {
      bad = e;
    },
  });
  enc.configure(config);
  const [L, R] = pcm;
  for (let i = 0; i < L.length && !bad; i += FRAMES) {
    const n = Math.min(FRAMES, L.length - i),
      data = new Float32Array(n * 2);
    data.set(L.subarray(i, i + n), 0);
    data.set(R.subarray(i, i + n), n);
    const a = new AudioData({
      format: "f32-planar",
      sampleRate: RATE,
      numberOfFrames: n,
      numberOfChannels: 2,
      timestamp: Math.round((i / RATE) * 1e6),
      data,
    });
    enc.encode(a);
    a.close();
    if (enc.encodeQueueSize > 20) await new Promise((r) => setTimeout(r, 0));
  }
  await enc.flush();
  enc.close();
  if (bad) throw bad;
}
