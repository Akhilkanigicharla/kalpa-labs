// Kalpa Photo Studio: per-rule photo checks (BioGaze-style: one line per requirement, with a plain fix).
// Inputs are numbers measured on the phone (face landmarks, blendshapes, pixel stats); no DOM, no network.
// A check never blocks saving: the person can always fit the box by hand and "Save anyway" (research note: detectors
// are weaker on darker skin, older faces and dim light, so the app advises and never auto-rejects).

// MediaPipe Face Mesh landmark numbers (478-point model).
export const LM = { eyeL: [33, 133], eyeR: [362, 263], noseTip: 1, chin: 152, top: 10, cheekL: 234, cheekR: 454 };
// With no hair mask, the crown sits this share of the top-of-forehead-to-chin height above the forehead point.
export const CROWN_ABOVE_TOP = 0.3;

const mid = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });

// Landmarks (normalised 0..1, as MediaPipe returns them) to the few points the app uses, in pixels of a w x h image.
export function faceSummary(lms, w, h) {
  const P = i => ({ x: lms[i].x * w, y: lms[i].y * h });
  const eyeL = mid(P(LM.eyeL[0]), P(LM.eyeL[1])), eyeR = mid(P(LM.eyeR[0]), P(LM.eyeR[1]));
  const top = P(LM.top), chin = P(LM.chin), nose = P(LM.noseTip), cl = P(LM.cheekL), cr = P(LM.cheekR);
  const xs = lms.map(p => p.x * w), ys = lms.map(p => p.y * h);
  return {
    eyeL, eyeR, nose, chin, top,
    faceBox: { x: Math.min(...xs), y: Math.min(...ys), w: Math.max(...xs) - Math.min(...xs), h: Math.max(...ys) - Math.min(...ys) },
    cheekL: cl, cheekR: cr,
  };
}

// Head box (top of hair to chin) for core.computeCrop. crownY from the hair mask when there is one, else an estimate.
export function headBox(f, crownY = null) {
  const faceH = f.chin.y - f.top.y;
  const crown = crownY != null && crownY < f.top.y ? crownY : f.top.y - CROWN_ABOVE_TOP * faceH;
  const cx = (f.cheekL.x + f.cheekR.x) / 2, w = Math.abs(f.cheekR.x - f.cheekL.x) * 1.1;
  return { x: cx - w / 2, y: crown, w, h: f.chin.y - crown, crownFrom: crownY != null && crownY < f.top.y ? 'mask' : 'estimate' };
}

// Head turned left/right: nose offset from the eye midpoint, as a share of the eye distance (0 = straight on).
export function turnRatio(f) {
  const m = mid(f.eyeL, f.eyeR), iod = Math.hypot(f.eyeR.x - f.eyeL.x, f.eyeR.y - f.eyeL.y);
  return iod > 0 ? Math.abs(f.nose.x - m.x) / iod : 0;
}
export const rollDeg = f => (Math.atan2(f.eyeR.y - f.eyeL.y, f.eyeR.x - f.eyeL.x) * 180) / Math.PI;

// MediaPipe blendshape categories ([{categoryName, score}]) to what the checks need.
export function blendSummary(cats) {
  if (!Array.isArray(cats) || !cats.length) return null;
  const s = Object.fromEntries(cats.map(c => [c.categoryName, c.score]));
  const n = k => (typeof s[k] === 'number' ? s[k] : 0);
  return { blink: Math.max(n('eyeBlinkLeft'), n('eyeBlinkRight')), smile: (n('mouthSmileLeft') + n('mouthSmileRight')) / 2, jawOpen: n('jawOpen') };
}

export const LIMITS = {
  turnWarn: 0.08, turnFail: 0.16, rollWarn: 3, rollFail: 8, blinkWarn: 0.35, blinkFail: 0.55, smile: 0.5, jawOpen: 0.25,
  sideLightWarn: 1.3, clipHigh: 0.06, clipLow: 0.12, bgStd: 14, bgDark: 165, blur: 12,
};

const GLASSES = {
  off: 'Glasses: this rule says take them off (only for a medical reason with a doctor\'s note).',
  'clear-ok': 'Glasses: allowed only if your eyes are clearly visible, with no tint and no glare on the lenses.',
  unstated: 'Glasses: the rule does not say. Taking them off is the safest choice.',
};

// m = {
//   faces: number of faces found (null = face finder not run), face: faceSummary, blend: blendSummary,
//   light: { left, right } mean luma of the two halves of the face, clip: { low, high } shares of the face,
//   bg: { std, mean } of the background before any change, bgReplaced: bool, sharp: number|null, levelled: degrees applied
// }
// Returns [{ level: 'pass'|'warn'|'fail'|'info', code, msg, fix }].
export function photoChecks(spec, m = {}) {
  const out = [];
  const add = (level, code, msg, fix = '') => out.push({ level, code, msg, fix });
  const L = LIMITS;

  if (m.faces == null) add('info', 'no-finder', 'Face finder not used on this photo', 'Fit the box by hand and look at your photo with the list below in mind.');
  else if (m.faces === 0) add('warn', 'no-face', 'No face found', 'Fit the box by hand. Face the camera in even light; the finder can miss faces in dim or side light.');
  else if (m.faces > 1) add('fail', 'many-faces', `${m.faces} faces found`, 'Only you may be in the photo. Retake it with nobody behind you.');
  else add('pass', 'one-face', 'One face found');

  if (m.face) {
    const turn = turnRatio(m.face);
    if (turn > L.turnFail) add('fail', 'turned', 'Head is turned to one side', 'Look straight into the camera, nose pointing at the lens.');
    else if (turn > L.turnWarn) add('warn', 'turned', 'Head looks slightly turned', 'Look straight into the camera.');
    else add('pass', 'facing', 'Facing the camera');

    const roll = Math.abs(rollDeg(m.face));
    if (roll > L.rollFail) add('fail', 'tilted', `Head tilted ${roll.toFixed(0)}°`, spec.edits === 'none' ? 'Hold your head level and retake: this rule does not allow straightening.' : 'Tap Straighten, or hold your head level and retake.');
    else if (roll > L.rollWarn) add('warn', 'tilted', `Head tilted ${roll.toFixed(0)}°`, spec.edits === 'none' ? 'Hold your head level and retake.' : 'Tap Straighten.');
    else add('pass', 'level', m.levelled ? `Straightened by ${Math.abs(m.levelled).toFixed(1)}°` : 'Head is level');
  }

  if (m.blend) {
    const b = m.blend;
    if (b.blink > L.blinkFail) add('fail', 'eyes-closed', 'Eyes look closed', 'Keep both eyes open and look at the lens.');
    else if (b.blink > L.blinkWarn) add('warn', 'eyes-half', 'Eyes look half closed', 'Open your eyes fully; avoid squinting into bright light.');
    else add('pass', 'eyes-open', 'Eyes open');
    if (b.jawOpen > L.jawOpen) add('warn', 'mouth-open', 'Mouth looks open', 'Close your mouth.');
    if (b.smile > L.smile) {
      if (spec.smile_ok) add('pass', 'smile', 'Smile with mouth closed is allowed by this rule');
      else add('warn', 'smile', 'You seem to be smiling', 'This rule asks for a neutral face: relax your mouth.');
    } else add('pass', 'neutral', 'Neutral expression');
  }

  if (m.light) {
    const hi = Math.max(m.light.left, m.light.right), lo = Math.max(1, Math.min(m.light.left, m.light.right));
    if (hi / lo > L.sideLightWarn) add('warn', 'side-light', 'One side of your face is darker', 'Face a window or a lamp straight on; turn off light from one side.');
    else add('pass', 'even-light', 'Even light on the face');
  }
  if (m.clip) {
    if (m.clip.high > L.clipHigh) add('warn', 'glare', 'Bright spots on the face (flash or sun)', 'Turn off the flash; use soft daylight from a window.');
    if (m.clip.low > L.clipLow) add('warn', 'shadow', 'Deep shadows on the face', 'Add light from the front.');
  }

  if (m.bgReplaced) add('pass', 'bg-flat', 'Background replaced with one flat colour');
  else if (m.bg) {
    if (m.bg.std > L.bgStd) add('warn', 'bg-busy', 'Background is not plain', spec.edits === 'none' ? 'Stand in front of a plain light wall: this rule does not allow changing the background.' : 'Stand in front of a plain light wall, or turn on Plain background.');
    else if (m.bg.mean < L.bgDark) add('warn', 'bg-dark', 'Background looks dark or shadowed', `This rule asks for: ${spec.background}. Step away from the wall so your shadow falls behind you.`);
    else add('pass', 'bg-plain', 'Background looks plain and light');
  }

  if (m.sharp != null) {
    if (m.sharp < L.blur) add('warn', 'blurry', 'Photo may be blurry', 'Hold the phone still, or rest it on something, and retake in good light.');
    else add('pass', 'sharp', 'Photo looks sharp');
  }

  add('info', 'glasses', GLASSES[spec.glasses] || GLASSES.unstated);
  if (spec.edits === 'none') add('info', 'no-edits', 'This rule does not accept edited photos, so only crop is used. Take the photo against a plain light wall.');
  else add('info', 'light-edits', 'No rule on editing was found. Light, colour, straightening and background tools are offered; some offices still prefer an unedited photo.');
  return out;
}

// One line for the top of the list.
export function summary(reasons) {
  const fails = reasons.filter(r => r.level === 'fail').length, warns = reasons.filter(r => r.level === 'warn').length;
  if (!fails && !warns) return { ok: true, text: 'All checks passed.' };
  const parts = [fails && `${fails} to fix`, warns && `${warns} to look at`].filter(Boolean).join(', ');
  return { ok: false, text: `${parts}. You can still save: it is your choice.` };
}
