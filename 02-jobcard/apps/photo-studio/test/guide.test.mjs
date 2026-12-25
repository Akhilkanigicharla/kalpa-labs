// Live camera guide (guide.mjs): one tip at a time, in order of importance, from one frame's face measurements.
import test from 'node:test';
import assert from 'node:assert/strict';
import { frameTip, steady, TIPS, FRAME } from '../guide.mjs';

// A face in a 1000 x 1333 frame (portrait 3:4): centre (cx, cy) in 0..1, face height fh (forehead point to chin) as a share
// of the frame height, eye-line tilt in degrees, nose shift as a share of the eye distance.
function face({ cx = 0.5, cy = 0.45, fh = 0.3, tilt = 0, turn = 0, blink = 0, smile = 0 } = {}) {
  const w = 1000, h = 1333, L = Array.from({ length: 478 }, () => ({ x: cx, y: cy, z: 0 }));
  const H = fh * h, eyeY = cy * h - H * 0.1, iod = H * 0.45, t = (tilt * Math.PI) / 180;
  const eye = (dx) => ({ x: (cx * w + dx * Math.cos(t)) / w, y: (eyeY + dx * Math.sin(t)) / h, z: 0 });
  L[33] = eye(-iod / 2 - 20); L[133] = eye(-iod / 2 + 20); L[362] = eye(iod / 2 - 20); L[263] = eye(iod / 2 + 20);
  L[1] = { x: (cx * w + turn * iod) / w, y: cy, z: 0 };
  L[10] = { x: cx, y: (cy * h - H * 0.5) / h, z: 0 }; L[152] = { x: cx, y: (cy * h + H * 0.5) / h, z: 0 };
  L[234] = { x: (cx * w - iod) / w, y: cy, z: 0 }; L[454] = { x: (cx * w + iod) / w, y: cy, z: 0 };
  const blend = [{ categoryName: 'eyeBlinkLeft', score: blink }, { categoryName: 'eyeBlinkRight', score: blink },
    { categoryName: 'mouthSmileLeft', score: smile }, { categoryName: 'mouthSmileRight', score: smile }, { categoryName: 'jawOpen', score: 0 }];
  return [{ landmarks: L, blend }];
}
const tip = (o, opt) => frameTip(face(o), 1000, 1333, opt).tip;

test('a well placed, level, neutral face is "hold still"', () => {
  const r = frameTip(face(), 1000, 1333);
  assert.equal(r.tip, 'ok'); assert.equal(r.ok, true);
  const hf = r.head.h / 1333; assert.ok(hf >= FRAME.headMin && hf <= FRAME.headMax, `head ${hf}`);
});

test('no face, two faces, too far, too close, too high', () => {
  assert.equal(frameTip([], 1000, 1333).tip, 'none');
  assert.equal(frameTip([...face(), ...face({ cx: 0.2 })], 1000, 1333).tip, 'many');
  assert.equal(tip({ fh: 0.15 }), 'far');
  assert.equal(tip({ fh: 0.5 }), 'near');
  assert.equal(tip({ cy: 0.25 }), 'up');
});

test('off centre gives an arrow pointing back to the middle, never the words left or right', () => {
  const a = frameTip(face({ cx: 0.7 }), 1000, 1333), b = frameTip(face({ cx: 0.3 }), 1000, 1333);
  assert.equal(a.tip, 'centre'); assert.equal(a.arrow, 'left');
  assert.equal(b.tip, 'centre'); assert.equal(b.arrow, 'right');
  assert.doesNotMatch(TIPS.centre, /\b(left|right)\b/);
});

test('turned, tilted, eyes closed, smiling; a smile is fine where the rule allows it', () => {
  assert.equal(tip({ turn: 0.2 }), 'turn');
  assert.equal(tip({ tilt: 6 }), 'tilt');
  assert.equal(tip({ blink: 0.8 }), 'eyes');
  assert.equal(tip({ smile: 0.8 }), 'smile');
  assert.equal(tip({ smile: 0.8 }, { smileOk: true }), 'ok');
});

test('the photo is taken only after several good frames in a row', () => {
  const s = steady(3);
  assert.deepEqual([s(true), s(true), s(false), s(true), s(true), s(true)], [false, false, false, false, false, true]);
});

test('every tip is plain words a person can act on', () => {
  for (const [k, v] of Object.entries(TIPS)) assert.ok(v.length > 8 && v.length < 80, k);
});
