// Music and trip sounds, played by code. Nothing is sampled or downloaded, so a buyer can post the video anywhere without a
// music claim. Notes are plain triads and a pentatonic pattern; timing follows the film plan (a chime at each arrival).
const hz = (m) => 440 * 2 ** ((m - 69) / 12);
export const TRACKS = Object.freeze({
  road: { label: "Open road", bpm: 108, chords: [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]], scale: [0, 1, 2, 1, 2, 0, 2, 1], drums: 1, pluck: "triangle", pad: 0.05 },
  golden: { label: "Golden hour", bpm: 84, chords: [[50, 53, 57, 60], [55, 59, 62, 65], [48, 52, 55, 59], [57, 60, 64, 67]], scale: [0, 2, 1, 3, 2, 1, 3, 2], drums: 0.55, pluck: "sine", pad: 0.075 },
  sky: { label: "Big sky", bpm: 96, chords: [[48, 55, 64], [45, 52, 60], [53, 60, 69], [55, 62, 71]], scale: [0, 1, 2, 2, 1, 0, 1, 2], drums: 0.25, pluck: "sine", pad: 0.11 },
  none: { label: "No music" },
});

function noise(ctx) { const b = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), d = b.getChannelData(0); let s = 1234567; for (let i = 0; i < d.length; i++) { s = (s * 16807) % 2147483647; d[i] = s / 1073741823.5 - 1; } return b; }

// ctx: OfflineAudioContext (export, preview). plan: from makePlan. Schedules everything into ctx.destination.
export function score(ctx, plan, { track = "road", chimes = true, volume = 0.8 } = {}) {
  const end = plan.total, out = ctx.createGain(), t = TRACKS[track] || TRACKS.none, comp = ctx.createDynamicsCompressor();
  out.gain.setValueAtTime(volume, 0); out.gain.setValueAtTime(volume, Math.max(0, end - 2.2)); out.gain.linearRampToValueAtTime(0.0001, end); out.connect(comp); comp.connect(ctx.destination);
  const echo = ctx.createDelay(1), back = ctx.createGain(), wet = ctx.createGain(); echo.delayTime.value = t.bpm ? 45 / t.bpm : 0.4; back.gain.value = 0.32; wet.gain.value = 0.26; echo.connect(back); back.connect(echo); echo.connect(wet); wet.connect(out);
  const hiss = noise(ctx);
  const tone = (f, at, dur, gain, type = "sine", { send = 0, cut = 0, attack = 0.005 } = {}) => {
    const o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; o.frequency.setValueAtTime(f, at);
    g.gain.setValueAtTime(0.0001, at); g.gain.linearRampToValueAtTime(gain, at + attack); g.gain.exponentialRampToValueAtTime(0.0001, at + dur);
    let last = o; if (cut) { const l = ctx.createBiquadFilter(); l.type = "lowpass"; l.frequency.value = cut; o.connect(l); last = l; } last.connect(g); g.connect(out); if (send) g.connect(echo); o.start(at); o.stop(at + dur + 0.02); return o;
  };
  const puff = (at, dur, gain, type, f, f2 = f) => { const s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = hiss; s.loop = true; b.type = type; b.frequency.setValueAtTime(f, at); b.frequency.exponentialRampToValueAtTime(f2, at + dur); g.gain.setValueAtTime(0.0001, at); g.gain.linearRampToValueAtTime(gain, at + dur * 0.25); g.gain.exponentialRampToValueAtTime(0.0001, at + dur); s.connect(b); b.connect(g); g.connect(out); s.start(at); s.stop(at + dur + 0.02); };
  if (t.bpm) {
    const beat = 60 / t.bpm, bars = Math.ceil(end / (beat * 4));
    for (let b = 0; b < bars; b++) {
      const at = b * beat * 4, ch = t.chords[b % 4], full = b >= 2 && (b + 1) * beat * 4 < end - 1;
      ch.forEach((m, i) => { tone(hz(m), at, beat * 4.2, t.pad, "triangle", { attack: 0.5, cut: 900 + i * 200 }); tone(hz(m) * 1.004, at, beat * 4.2, t.pad * 0.7, "sawtooth", { attack: 0.7, cut: 620 }); });
      for (let k = 0; k < 4; k++) if (full || k === 0) tone(hz(ch[0] - 12), at + k * beat, beat * 0.9, 0.26, "sine", { attack: 0.012 });
      for (let k = 0; k < 8; k++) { const n = ch[t.scale[(k + b) % 8] % ch.length] + (k % 3 === 2 ? 24 : 12); if (b || k % 2 === 0) tone(hz(n), at + k * beat / 2, 0.42, k % 4 ? 0.1 : 0.14, t.pluck, { send: 1 }); }
      if (full) for (let k = 0; k < 4; k++) {
        const o = tone(118, at + k * beat, 0.26, 0.55 * t.drums, "sine"); o.frequency.exponentialRampToValueAtTime(44, at + k * beat + 0.12);
        if (k % 2) puff(at + k * beat, 0.16, 0.2 * t.drums, "bandpass", 1700);
        puff(at + (k + 0.5) * beat, 0.05, 0.1 * t.drums, "highpass", 7600);
      }
    }
  }
  if (chimes) for (const s of plan.segs) {
    if (s.kind === "move") puff(s.t0, Math.min(1.4, s.t1 - s.t0), 0.05, "bandpass", 320, 1500);
    if (s.kind === "stay") { tone(1318.5, s.t0, 0.7, 0.12, "sine", { send: 1 }); tone(1975.5, s.t0 + 0.07, 0.8, 0.08, "sine", { send: 1 }); }
    if (s.kind === "recap") [72, 76, 79, 84].forEach((m, i) => tone(hz(m), s.t0 + 0.9 + i * 0.09, 1.6, 0.1, "sine", { send: 1 }));
  }
}
// -> AudioBuffer, stereo, 48 kHz.
export async function renderSound(plan, opts, OAC = globalThis.OfflineAudioContext) {
  if (!OAC) return null;
  const ctx = new OAC(2, Math.ceil(plan.total * 48000), 48000); score(ctx, plan, opts);
  return ctx.startRendering();
}
