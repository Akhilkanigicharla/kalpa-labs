// First-screen example (25 Dec 2026): the before / after pair follows the document chosen below it, so a buyer never
// sees a result their own rule forbids. A rule that does not forbid edits shows a busy room made plain; a rule that
// forbids changing the background shows the person in front of a plain wall. The after picture is cut to the rule's
// own shape (CSSOM aspect-ratio, allowed by the page's style rules).
const $ = id => document.getElementById(id);
export function showExample(s) {
  const b = $('exBefore'), a = $('exAfter'), c = $('exCap');
  if (!b || !a || !c || !s) return;
  const edits = s.edits === 'light', w = s.print_mm.w, h = s.print_mm.h, doc = `${s.country} · ${s.document.replace(/\s*\(.*\)$/, '')}`;
  b.src = edits ? 'examples/before.svg' : 'examples/plain.svg';
  b.alt = edits ? 'Before: a made-up person in a busy room' : 'Before: a made-up person in front of a plain light wall';
  a.style.aspectRatio = `${w} / ${h}`;
  a.alt = `After: the same person cut to ${w} x ${h} mm on a plain light background`;
  c.textContent = `Illustration of a made-up person, drawn by Kalpa Labs. Example for ${doc}, ${w} x ${h} mm: ` +
    (edits ? 'its rule does not forbid a new background, so the app can make it plain.' : 'its rule does not allow changing the background, so take your photo against a plain light wall.');
}
