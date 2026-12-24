// Run: node 00-hq/design/polishcheck.test.mjs — each design-polish detector catches its bad example,
// lets the Kalpa way through, and every customer UI in the repo has no FAIL today.
import assert from 'node:assert/strict';
import { scan, CHECKS, SITE_CHECKS, run } from './polishcheck.mjs';

const BAD = {
  'focus-ring': 'button:focus{outline:none}',
  'thin-small-text': '.note{font-weight:300;font-size:12px}',
  'vh-not-svh': '.hero{min-height:100vh}',
  'sideways': '.wide{width:100vw}',
  'low-fps': 'setInterval(() => { el.style.transform = `rotate(${a++}deg)` }, 100)',
  'layout-motion': '.bar i{transition:width .3s ease}',
  'vague-button': '<button type="submit">Submit</button>',
};
const GOOD = {
  'focus-ring': 'button:focus{outline:none}button:focus-visible{outline:2px solid var(--accent)}',
  'thin-small-text': '.note{font-weight:300;font-size:18px}.small{font-weight:500;font-size:12px}',
  'vh-not-svh': '.hero{min-height:100vh;min-height:100svh}',
  'sideways': '.table{min-width:640px}.box{width:320px}.page{width:1200px;max-width:100%}',
  'low-fps': 'setInterval(refreshClock, 1000); requestAnimationFrame(step)',
  'layout-motion': '.bar i{width:40%;transition:transform .3s,opacity .2s}@keyframes in{from{transform:none}}.a{transition:border-top-color .2s}',
  'vague-button': '<button>Create project</button><a href="/x" aria-label="Read more about QR codes">Read more</a>',
};
assert.equal(CHECKS.length, Object.keys(BAD).length);
for (const [id] of CHECKS) {
  assert.ok(scan(BAD[id])[id].length > 0, `${id} should catch: ${BAD[id]}`);
  assert.equal(scan(GOOD[id])[id].length, 0, `${id} should pass: ${GOOD[id]}`);
}
assert.equal(scan('a:focus{outline:0}/* polish: ok custom ring drawn by .ring */')['focus-ring'].length, 0, 'waiver works');
assert.equal(scan('*{margin:0;outline:none}')['focus-ring'].length, 1, 'a global reset with no ring fails');
assert.equal(scan('@keyframes bar{50%{height:28px}}')['layout-motion'].length, 1, 'keyframes that change size fail');
assert.equal(scan('.x{transition:color .2s, margin-left .2s}')['layout-motion'].length, 1, 'second in a list is caught');
assert.equal(scan('.x{transition:height .2s}/* polish: ok one small panel, opened by hand */')['layout-motion'].length, 0, 'waiver works');
console.log(`  ✓ ${CHECKS.length} per-file detectors catch the bad example and pass the good one`);

const site = Object.fromEntries(SITE_CHECKS.map(([id, , , fn]) => [id, fn]));
assert.equal(site['slashed-zero']('<pre>id 100</pre>', []).length, 1);
assert.equal(site['slashed-zero']('<pre>id 100</pre><style>pre{font-variant-numeric:slashed-zero}</style>', []).length, 0);
assert.equal(site['slashed-zero']('<p class="price" style="font-family:monospace">₹4,999</p>', []).length, 0, 'prices are not code');
assert.equal(site['hang-quotes']('<blockquote><p>“Not a pixel off.”</p></blockquote>', []).length, 1);
assert.equal(site['hang-quotes']('<blockquote><p>“Not a pixel off.”</p></blockquote><style>blockquote{hanging-punctuation:first}</style>', []).length, 0);
const page = '<html><head><title>x</title><meta name="description" content="d"><meta property="og:image" content="o.png"></head></html>';
assert.equal(site['preview-image']('', [['a/index.html', page]]).length, 0);
assert.equal(site['preview-image']('', [['a/index.html', '<html><title>x</title></html>']]).length, 1);
assert.equal(site['preview-image']('', [['a/app.html', '<html><title>x</title><meta name="robots" content="noindex"></html>']]).length, 0, 'noindex pages skip');
console.log(`  ✓ ${SITE_CHECKS.length} site-wide detectors work`);

const fails = Object.entries(run()).flatMap(([s, r]) => Object.values(r).filter(v => v.verdict === 'FAIL').map(v => `${s}: ${v.label} ${v.hits[0]}`));
assert.deepEqual(fails, [], 'every Kalpa UI passes the design-polish FAIL rows');
console.log('  ✓ no design-polish FAIL in any Kalpa UI');
