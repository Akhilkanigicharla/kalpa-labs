// Music and trip sounds on the page: the buyer's own file, the start point, volumes, and playing the sound in step with the
// picture. The export asks the same soundFor(), so what a buyer hears is what the video gets.
import { ACCEPT, AudioProblem, openAudio, shape, unpack } from "../audio-file.js";
import { RATE, mix, needs } from "../sound.js";
import { newId } from "../model.js";
import { $, clock, on, show, text, toast } from "../../ui/dom.js";
import { app, edit, trip } from "./ctx.js";

const bank = {},
  coming = new Map(),
  files = new Map(); // built-in sounds; downloads under way; own audio by id
let made = { key: "", pcm: null },
  ac = null,
  node = null,
  began = 0,
  turn = 0,
  failed = "";
const base = () => {
  const m = document.querySelector('meta[name="trip-audio"]');
  return (m && m.content) || "/map-story/trip/audio";
};

function fetchSound(name) {
  if (bank[name]) return bank[name];
  if (!coming.has(name))
    coming.set(
      name,
      app.assets
        .bytes(`${base()}/${name}.mp3`)
        .then((b) => {
          if (!b) throw new Error("load");
          return unpack(b);
        })
        .then((s) => (bank[name] = s))
        .finally(() => coming.delete(name)),
    );
  return coming.get(name);
}
async function ownSound(t) {
  if (!t.own) return null;
  if (files.has(t.own.id)) return files.get(t.own.id).sound;
  const r = await app.store.get(t.own.id);
  if (!r || !r.audio) throw new AudioProblem("Your audio file is no longer in this browser. Pick it again.");
  const f = await openAudio(new File([r.audio], t.own.name, { type: r.audio.type }));
  files.set(t.own.id, f);
  return f.sound;
}
// The finished sound for a film plan, as [left, right] at 48,000 a second, or null when the trip is silent.
export async function soundFor(plan, t = trip()) {
  const own = t.track === "own";
  if ((t.track === "none" || !t.musicVol || (own && !t.own)) && !(t.chimes && t.tripVol)) return null;
  const segs = plan.segs.map((s) => [s.kind, s.mode || "", s.t0, s.t1]),
    key = JSON.stringify([
      segs,
      t.track,
      own && t.own && t.own.id,
      own && t.from,
      t.musicVol,
      t.tripVol,
      t.softStart,
      t.softEnd,
      t.chimes,
    ]);
  if (made.key === key) return made.pcm;
  const mine = own ? await ownSound(t) : null;
  await Promise.all(needs(plan, t).map(fetchSound));
  const pcm = mix(plan, t, bank, mine);
  made = { key, pcm };
  return pcm;
}

export function stopSound() {
  turn++;
  if (node) {
    try {
      node.stop();
    } catch {
      /* not started yet */
    }
    node.disconnect();
    node = null;
  }
}
// Called straight from a tap: phones only allow sound that a tap started. The picture runs on; the sound joins where it is.
export async function startSound() {
  stopSound();
  const my = turn,
    AC = window.AudioContext || window.webkitAudioContext;
  if (!AC || !app.plan) return;
  if (!ac) ac = new AC();
  if (ac.state !== "running")
    ac.resume().catch(() => {
      /* the browser wants a tap first: the film still plays, silent */
    });
  let pcm = null;
  try {
    pcm = await soundFor(app.plan);
    failed = "";
  } catch (e) {
    const m = e instanceof AudioProblem ? e.message : "The music did not load. Check your connection; the picture still plays.";
    if (m !== failed) toast(m);
    failed = m;
    return;
  }
  if (my !== turn || !pcm || !app.playing || app.t >= app.plan.total) return;
  const buf = ac.createBuffer(2, pcm[0].length, RATE);
  buf.copyToChannel(pcm[0], 0);
  buf.copyToChannel(pcm[1], 1);
  node = ac.createBufferSource();
  node.buffer = buf;
  node.connect(ac.destination);
  began = ac.currentTime - app.t;
  node.start(0, Math.min(app.t, buf.duration));
}
// Where the sound is, so the picture follows it and the two can't drift apart. null = no sound running.
export const soundTime = () => (node && ac.state === "running" ? ac.currentTime - began : null);

let heard = "";
export function fillSound() {
  const t = trip(),
    own = t.track === "own",
    f = t.own && files.get(t.own.id),
    need = app.plan ? app.plan.total : 0;
  show($("o-box"), own);
  show($("o-set"), own && !!t.own);
  show($("m-set"), t.track !== "none");
  if (t.own) fillOwn(t);
  text($("o-from-t"), clock(t.from));
  text($("o-fit"), fitText(t, need));
  fillVolumes(t);
  if (own && t.own && !f) loadOwn(t);
  wave(f, t.from, need);
  const now = JSON.stringify([t.track, t.own && t.own.id, t.from, t.musicVol, t.tripVol, t.softStart, t.softEnd, t.chimes]);
  if (heard && heard !== now && node) startSound();
  heard = now;
}
function fillOwn(t) {
  text($("o-name"), t.own.name);
  text($("o-len"), clock(t.own.seconds));
  const r = $("o-from");
  r.max = Math.max(0, t.own.seconds - 1).toFixed(1);
  if (document.activeElement !== r) r.value = t.from;
  r.setAttribute("aria-valuetext", clock(t.from));
}
function fitText(t, need) {
  if (!t.own || !need) return "";
  if (t.own.seconds - t.from >= need) return `The video uses ${clock(t.from)} to ${clock(t.from + need)}.`;
  return `The audio is shorter than the ${clock(need)} video, so it repeats.`;
}
function fillVolumes(t) {
  for (const [id, k] of [
    ["v-music", "musicVol"],
    ["v-trip", "tripVol"],
  ]) {
    if (document.activeElement !== $(id)) $(id).value = t[k];
    text($(`${id}-t`), `${t[k]}%`);
  }
  $("c-softStart").checked = t.softStart;
  $("c-softEnd").checked = t.softEnd;
  show($("v-trip-box"), t.chimes);
}
function loadOwn(t) {
  ownSound(t).then(fillSound, (e) => {
    if (e instanceof AudioProblem) text($("o-msg"), e.message);
  });
}
function wave(f, from, need) {
  const c = $("o-wave");
  show(c, !!f);
  if (!f) return;
  const w = c.clientWidth || 300,
    k = Math.min(2, devicePixelRatio || 1),
    h = 56;
  c.width = w * k;
  c.height = h * k;
  const x = c.getContext("2d"),
    css = getComputedStyle(c),
    n = Math.floor(w / 4);
  if (!f.bars || f.bars.length !== n) f.bars = shape(f.sound, n);
  x.scale(k, k);
  f.bars.forEach((p, i) => {
    const s = (i / n) * f.seconds,
      on = s >= from && s < from + need;
    x.fillStyle = css.color;
    x.globalAlpha = on ? 1 : 0.28;
    const b = Math.max(2, p * (h - 6));
    x.fillRect(i * 4, (h - b) / 2, 2.5, b);
  });
}
async function pickFile(e) {
  const f = e.target.files[0];
  if (!f) return;
  const box = $("o-box");
  box.setAttribute("aria-busy", "true");
  text($("o-msg"), "Reading your file…");
  try {
    const got = await openAudio(f),
      id = `a${newId()}`;
    files.set(id, got);
    text($("o-msg"), "Added. Press “Hear it with the video”.");
    edit((t) => ({ ...t, own: { id, name: got.name, seconds: +got.seconds.toFixed(2) }, from: 0, track: "own" }));
    try {
      await app.store.put({ id, audio: f });
    } catch {
      text($("o-msg"), "Added for now, but this browser has no room to keep it. Pick it again next time.");
    }
  } catch (err) {
    text($("o-msg"), err instanceof AudioProblem ? err.message : "That file could not be opened on this device. Try an MP3.");
  } finally {
    box.removeAttribute("aria-busy");
    e.target.value = "";
  }
}
export function bindSound({ play }) {
  $("o-file").accept = ACCEPT;
  on($("o-file"), "change", pickFile);
  on($("o-from"), "input", (e) => edit((t) => ({ ...t, from: +e.target.value }), "o-from"));
  on($("o-x"), "click", () => {
    edit((t) => ({ ...t, own: undefined, from: 0 }));
    text($("o-msg"), "");
    toast("Audio removed.");
    $("o-file").focus();
  });
  on($("v-music"), "input", (e) => edit((t) => ({ ...t, musicVol: +e.target.value }), "v-music"));
  on($("v-trip"), "input", (e) => edit((t) => ({ ...t, tripVol: +e.target.value }), "v-trip"));
  for (const k of ["softStart", "softEnd"]) on($(`c-${k}`), "change", (e) => edit((t) => ({ ...t, [k]: e.target.checked })));
  on($("s-play"), "click", () => {
    if (app.playing && soundTime() !== null) play(false);
    else {
      play(false);
      app.t = 0;
      play(true);
    }
  });
}
