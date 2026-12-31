// Kalpa Photo Studio: live camera guide (25 Dec 2026). One frame's face measurements -> the single most useful thing to
// change right now, the way a photographer would say it. Pure: no DOM, no camera; camera.mjs feeds it a few times a second.
// Paid rivals (PhotoAiD, Passport Photo Online) guide people live; ours does it on the phone, with nothing sent anywhere.
import { faceSummary, headBox, turnRatio, rollDeg, blendSummary, LIMITS } from './quality.mjs';

// Where the head should sit in the camera frame so the crop keeps a sharp, big enough head with room around it:
// head (crown to chin) between 30% and 55% of the frame height, centred within 12% of the frame width.
export const FRAME = { headMin: 0.30, headMax: 0.55, centre: 0.12, top: 0.06, stableFrames: 4 };

// The words for each tip; camera.mjs shows exactly one, in this order of importance.
export const TIPS = {
  none: 'Point the camera at the face, at eye level.',
  many: 'Only one person in the photo, please.',
  far: 'Come closer (or zoom in a little).',
  near: 'Step back a little.',
  centre: 'Move the face into the middle of the oval.',   // the arrow on screen shows which way
  up: 'Lower the camera a little, or step back: keep space above the hair.',
  turn: 'Face the camera straight on.',
  tilt: 'Hold your head level.',
  eyes: 'Eyes open, looking at the lens.',
  smile: 'Relax your mouth: a neutral face.',
  ok: 'Hold still…',
};

/** faces: [{landmarks, blend}] from MediaPipe for one frame of w x h (as the camera sees it, not mirrored).
 *  Returns { tip, ok, head, arrow? }: head is the head box in frame pixels (for drawing) or null; arrow is the way the
 *  face should move on the unmirrored frame. */
export function frameTip(faces, w, h, { smileOk = false } = {}) {
  if (!faces || !faces.length) return { tip: 'none', ok: false, head: null };
  if (faces.length > 1) return { tip: 'many', ok: false, head: null };
  const f = faceSummary(faces[0].landmarks, w, h), head = headBox(f);
  const frac = head.h / h, cx = (head.x + head.w / 2) / w - 0.5;
  if (frac < FRAME.headMin) return { tip: 'far', ok: false, head };
  if (frac > FRAME.headMax) return { tip: 'near', ok: false, head };
  if (head.y < FRAME.top * h) return { tip: 'up', ok: false, head };
  // Which way is said with an arrow on the screen, not "left" or "right": with a front camera the preview is a mirror,
  // and the person and the one holding the phone see sides the other way round.
  if (Math.abs(cx) > FRAME.centre) return { tip: 'centre', ok: false, head, arrow: cx > 0 ? 'left' : 'right' };
  if (turnRatio(f) > LIMITS.turnWarn) return { tip: 'turn', ok: false, head };
  if (Math.abs(rollDeg(f)) > LIMITS.rollWarn) return { tip: 'tilt', ok: false, head };
  const b = blendSummary(faces[0].blend);
  if (b && b.blink > LIMITS.blinkWarn) return { tip: 'eyes', ok: false, head };
  if (b && !smileOk && (b.smile > LIMITS.smile || b.jawOpen > LIMITS.jawOpen)) return { tip: 'smile', ok: false, head };
  return { tip: 'ok', ok: true, head };
}

/** Counts good frames in a row; the photo is taken by itself once `need` good frames come in a row. */
export function steady(need = FRAME.stableFrames) {
  let n = 0;
  return (ok) => { n = ok ? n + 1 : 0; return n >= need; };
}
