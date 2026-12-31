import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { faceSummary, headBox, turnRatio, rollDeg, blendSummary, photoChecks, summary, LM, CROWN_ABOVE_TOP } from '../quality.mjs';
import { regionStats, autoTone, percentile } from '../adjust.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
const { specs } = JSON.parse(fs.readFileSync(path.join(dir, '../specs.json'), 'utf8'));
const byId = Object.fromEntries(specs.map(s => [s.id, s]));
const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) <= eps, `${a} != ${b}`);
const codes = rs => rs.map(r => r.code);
const lvl = (rs, code) => rs.find(r => r.code === code)?.level;

// A 478-point landmark list with only the points the app reads placed; the rest sit at the face centre.
function landmarks({ eyeY = 0.4, tiltPx = 0, noseX = 0.5 } = {}) {
  const l = Array.from({ length: 478 }, () => ({ x: 0.5, y: 0.5 }));
  const set = (i, x, y) => { l[i] = { x, y }; };
  set(LM.eyeL[0], 0.38, eyeY); set(LM.eyeL[1], 0.46, eyeY);
  set(LM.eyeR[0], 0.54, eyeY + tiltPx); set(LM.eyeR[1], 0.62, eyeY + tiltPx);
  set(LM.noseTip, noseX, 0.5); set(LM.chin, 0.5, 0.7); set(LM.top, 0.5, 0.25); set(LM.cheekL, 0.32, 0.5); set(LM.cheekR, 0.68, 0.5);
  return l;
}

test('faceSummary + headBox: crown from the hair mask when it is above the forehead point, else an estimate', () => {
  const f = faceSummary(landmarks(), 1000, 1000);
  close(f.eyeL.x, 420); close(f.eyeR.x, 580); close(f.chin.y, 700); close(f.top.y, 250);
  const est = headBox(f);
  assert.equal(est.crownFrom, 'estimate'); close(est.y, 250 - CROWN_ABOVE_TOP * 450); close(est.y + est.h, 700);
  close(est.w, 360 * 1.1); close(est.x + est.w / 2, 500);
  const m = headBox(f, 150); assert.equal(m.crownFrom, 'mask'); close(m.y, 150);
  assert.equal(headBox(f, 300).crownFrom, 'estimate', 'a "crown" below the forehead point is ignored');
});

test('turnRatio and rollDeg: straight face is 0; nose off to one side and tilted eyes are measured', () => {
  const f = faceSummary(landmarks(), 1000, 1000);
  close(turnRatio(f), 0); close(rollDeg(f), 0);
  assert.ok(turnRatio(faceSummary(landmarks({ noseX: 0.55 }), 1000, 1000)) > 0.3);
  close(rollDeg(faceSummary(landmarks({ tiltPx: 0.16 * Math.tan(Math.PI / 18) }), 1000, 1000)), 10, 1e-6);
});

test('blendSummary: worst eye, mean smile, jaw', () => {
  const b = blendSummary([{ categoryName: 'eyeBlinkLeft', score: 0.1 }, { categoryName: 'eyeBlinkRight', score: 0.7 },
    { categoryName: 'mouthSmileLeft', score: 0.4 }, { categoryName: 'mouthSmileRight', score: 0.6 }, { categoryName: 'jawOpen', score: 0.05 }]);
  assert.deepEqual(b, { blink: 0.7, smile: 0.5, jawOpen: 0.05 });
  assert.equal(blendSummary([]), null);
});

const good = () => ({ faces: 1, face: faceSummary(landmarks(), 1000, 1000), blend: { blink: 0.05, smile: 0.1, jawOpen: 0.02 },
  light: { left: 150, right: 145 }, clip: { low: 0, high: 0.01 }, bg: { std: 4, mean: 235 }, sharp: 80 });

test('photoChecks: a good photo passes every measured rule; glasses and edit rules are always shown as notes', () => {
  const rs = photoChecks(byId['uk-passport'], good());
  assert.ok(!rs.some(r => r.level === 'fail' || r.level === 'warn'), JSON.stringify(rs.filter(r => r.level !== 'pass')));
  assert.equal(lvl(rs, 'glasses'), 'info'); assert.match(rs.find(r => r.code === 'glasses').msg, /take them off/);
  assert.equal(lvl(rs, 'no-edits'), 'info');
  assert.equal(lvl(photoChecks(byId['schengen-visa'], good()), 'light-edits'), 'info');
  assert.deepEqual(summary(rs), { ok: true, text: 'All checks passed.' });
});

test('photoChecks: each problem gets its own line and a plain fix; nothing is ever a silent pass', () => {
  const bad = { ...good(), faces: 2, face: faceSummary(landmarks({ noseX: 0.53, tiltPx: 0.03 }), 1000, 1000),
    blend: { blink: 0.8, smile: 0.7, jawOpen: 0.4 }, light: { left: 180, right: 100 }, clip: { low: 0.2, high: 0.1 }, bg: { std: 30, mean: 120 }, sharp: 3 };
  const rs = photoChecks(byId['us-passport-visa'], bad);
  for (const c of ['many-faces', 'turned', 'tilted', 'eyes-closed']) assert.equal(lvl(rs, c), 'fail', c);
  for (const c of ['mouth-open', 'smile', 'side-light', 'glare', 'shadow', 'bg-busy', 'blurry']) assert.equal(lvl(rs, c), 'warn', c);
  for (const r of rs.filter(x => x.level === 'fail' || x.level === 'warn')) assert.ok(r.fix.length > 10, `${r.code} has a fix`);
  assert.match(rs.find(r => r.code === 'tilted').fix, /does not allow straightening/, 'crop-only rule: no Straighten button offered');
  assert.match(rs.find(r => r.code === 'bg-busy').fix, /does not allow changing the background/);
  const s = summary(rs); assert.equal(s.ok, false); assert.match(s.text, /You can still save/);
});

test('photoChecks: no finder, no face, replaced background and an allowed smile', () => {
  assert.equal(lvl(photoChecks(byId['jp-visa'], {}), 'no-finder'), 'info');
  assert.equal(lvl(photoChecks(byId['jp-visa'], { faces: 0 }), 'no-face'), 'warn', 'no face is a warning, never a block');
  assert.equal(lvl(photoChecks(byId['jp-visa'], { ...good(), bg: { std: 40, mean: 90 }, bgReplaced: true }), 'bg-flat'), 'pass');
  assert.equal(lvl(photoChecks({ ...byId['jp-visa'], smile_ok: true }, { ...good(), blend: { blink: 0, smile: 0.9, jawOpen: 0 } }), 'smile'), 'pass');
});

// ---------- fairness: the light checks and auto light must treat every skin tone the same ----------
// Monk Skin Tone scale, 10 tones (Google, CC BY 4.0; values from en.wikipedia.org/wiki/Monk_Skin_Tone_Scale, read 23 Dec 2026), lightest to darkest.
const MST = ['#f6ede4', '#f3e7db', '#f7ead0', '#eadaba', '#d7bd96', '#a07e56', '#825c43', '#604134', '#3a312a', '#292420'];
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));

// 120 x 160 picture: white wall (240), an oval face of one tone; side = brightness of the right half of the face.
function portrait(tone, side = 1) {
  const w = 120, h = 160, d = new Uint8ClampedArray(w * h * 4), [r, g, b] = rgb(tone);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = (y * w + x) * 4, inFace = ((x - 60) / 30) ** 2 + ((y - 70) / 40) ** 2 <= 1, k = inFace && x >= 60 ? side : 1;
    const c = inFace ? [r * k, g * k, b * k] : [240, 240, 240];
    d[i] = c[0]; d[i + 1] = c[1]; d[i + 2] = c[2]; d[i + 3] = 255;
  }
  return { d, w, h };
}
function measureSynthetic(tone, side) {
  const { d, w, h } = portrait(tone, side), inner = { x: 40, y: 50, w: 40, h: 40 };
  const L = regionStats(d, w, h, { ...inner, w: 20 }), R = regionStats(d, w, h, { ...inner, x: 60, w: 20 }), F = regionStats(d, w, h, inner);
  const bg = regionStats(d, w, h, { x: 0, y: 0, w, h: 12 });
  return { m: { faces: 1, light: { left: L.mean, right: R.mean }, clip: { low: F.clipLow, high: F.clipHigh }, bg: { std: bg.std, mean: bg.mean } }, d, w, h, bg };
}

test('fairness (synthetic, 10 Monk skin tones): even light passes for every tone; side light is flagged for every tone', () => {
  for (const tone of MST) {
    const even = photoChecks(byId['uk-passport'], measureSynthetic(tone, 1).m);
    assert.ok(!even.some(r => r.level === 'warn' || r.level === 'fail'), `${tone} even light: ${JSON.stringify(even.filter(r => r.level === 'warn'))}`);
    const sideLit = photoChecks(byId['uk-passport'], measureSynthetic(tone, 0.6).m);
    assert.equal(lvl(sideLit, 'side-light'), 'warn', `${tone} side light`);
    assert.ok(!codes(sideLit).includes('shadow'), `${tone}: a dark tone is not a "shadow"`);
  }
});

test('fairness (synthetic): auto light is set by the wall, so it is the same for every skin tone and never lightens a face', () => {
  const gains = MST.map(tone => { const s = measureSynthetic(tone, 1); return autoTone({ p99: percentile(s.d, s.w, s.h, 0.99), bgRgb: s.bg.rgb }); });
  for (const g of gains) assert.deepEqual(g, gains[0]);
  assert.equal(gains[0].gain, 1);
});
