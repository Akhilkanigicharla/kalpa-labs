// One photo, every country (25 Dec 2026): the same photo and head box checked against every rule the app holds.
// For each document it says one of three things, from the same checks the app runs for the chosen rule:
//   ready  - the app's own crop for that rule passes every check (it still never promises acceptance);
//   fix    - only something this rule lets the app change is wrong (a busy background where the rule does not forbid
//            a new one, a small tilt it can level);
//   retake - something only a new photo can change (a smile where the rule wants a neutral face, closed eyes, glasses
//            where the rule says off, too little detail, the head too near the edge for this rule's framing).
// Pure: no DOM, so test/countries.test.mjs runs it in Node.
import { computeCrop, outputSize, validate } from './core.mjs';
import { photoChecks } from './quality.mjs';

const FIXABLE = new Set(['bg-busy', 'tilted', 'padded']);   // only where spec.edits === 'light' (the rule does not forbid edits)
// Notes about the rule itself, not the photo: shown elsewhere, they never decide the group.
// 'upscaled' (a little stretching) is advice, not a rule breach; too little detail shows as 'low-res' and does count.
const ABOUT_RULE = new Set(['head-fallback', 'studio-only', 'spec-unchecked', 'upscaled']);

export function checkOne(spec, { image, box, metrics = { faces: null } }) {
  const crop = computeCrop(spec, image, box);
  const out = outputSize(spec, spec.digital ? 'digital' : 300);
  const reasons = [...validate(spec, { image, crop, out }).reasons, ...photoChecks(spec, { ...metrics, bgReplaced: false, levelled: 0 })];
  const bad = reasons.filter(r => (r.level === 'fail' || r.level === 'warn') && !ABOUT_RULE.has(r.code));
  const canFix = r => spec.edits === 'light' && FIXABLE.has(r.code) && !(r.code === 'tilted' && r.level === 'fail');
  const fixHere = bad.filter(canFix), retake = bad.filter(r => !canFix(r)).sort((a, b) => (a.level === 'fail' ? 0 : 1) - (b.level === 'fail' ? 0 : 1));
  return { spec, level: retake.length ? 'retake' : fixHere.length ? 'fix' : 'ready', fixHere, retake };
}

export function checkAll(specs, input) {
  const order = { ready: 0, fix: 1, retake: 2 };
  return specs.map(s => checkOne(s, input)).sort((a, b) => order[a.level] - order[b.level]);
}

export function countLevels(results) {
  const n = { ready: 0, fix: 0, retake: 0 };
  for (const r of results) n[r.level]++;
  return n;
}
