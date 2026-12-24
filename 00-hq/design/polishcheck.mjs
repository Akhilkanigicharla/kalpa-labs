#!/usr/bin/env node
// Design polish check: the machine-checkable rows of 00-hq/design/DESIGN-POLISH.md
// (from Akhil's reel "17 Design Polish Tips to Give Claude (before you publish)", 17 Dec 2026).
// Usage: node 00-hq/design/polishcheck.mjs          -> report, exit 1 if any FAIL
//        node 00-hq/design/polishcheck.mjs --json   -> machine output
// Heuristics on source files (HTML/CSS/Astro/JS), like vibecheck.mjs. A hit is a prompt to look.
// Waive one line with a comment holding `polish: ok <reason>`.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SITES as VIBE_SITES } from './vibecheck.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
// Every customer-facing UI: the vibecheck sites plus the kit shop, tracker and the micro-apps.
export const SITES = {
  ...VIBE_SITES,
  'Kit tracker app': ['03-kits/tracker-app/web'],
  'Kit study app': ['03-kits/study-app/web'],   // b3 study app (23 Dec 2026)
  'Jyotish app': ['02-jobcard/apps/jyotish'],
  'Photo Studio app': ['02-jobcard/apps/photo-studio'],
  'Bhasha Kids app': ['02-jobcard/apps/bhasha-kids'],
  'Kalpa QR': ['08-microapps/qr'],
  'PinVeil': ['08-microapps/pinveil'],
  'Kit pay page': ['00-hq/site/netlify/functions/_kits/pay-core.mjs', '00-hq/site/netlify/functions/_apps/pay-core.mjs'],
};
const EXT = /\.(html|css|astro|mjs|js|jsx|tsx|vue)$/;
const SKIP = /(node_modules|[\\/]dist[\\/]|[\\/]vendor[\\/]|[\\/]tests?[\\/]|\.test\.|sw\.template|build\.mjs|check\.py|[\\/]research[\\/]|[\\/]tools[\\/]|\.min\.)/;
const WAIVE = /polish:\s*ok\s+\S{3,}/i;

export function files(rel) {
  const p = path.join(ROOT, rel);
  if (!fs.existsSync(p)) return [];
  if (fs.statSync(p).isFile()) return [p];
  return fs.readdirSync(p, { recursive: true }).map(f => path.join(p, f))
    .filter(f => EXT.test(f) && !SKIP.test(f) && fs.statSync(f).isFile());
}

// CSS rule blocks "selector { body }" from CSS, <style> blocks and CSS kept in JS template strings.
export function rules(t) {
  const out = [];
  const s = t.replace(/\/\*[\s\S]*?\*\//g, c => c.replace(/[^\n]/g, ' '));   // same length, so line numbers stay right
  for (const m of s.matchAll(/([^{}]{1,300})\{([^{}]*)\}/g)) {
    const line = s.slice(0, m.index).split('\n').length;
    out.push({ sel: m[1].trim().split(/[;\n]/).pop().trim(), body: m[2], line, raw: m[0] });
  }
  return out;
}
const px = v => { const m = /^([\d.]+)(px|rem|em)$/.exec(v.trim()); return m ? +m[1] * (m[2] === 'px' ? 1 : 16) : NaN; };
const waived = (t, r) => WAIVE.test(r.raw) || WAIVE.test((t.split('\n')[r.line - 1] || ''));

// ---------- per-file checks: (text) -> list of hits. Tip numbers are DESIGN-POLISH.md rows. ----------
export const CHECKS = [
  // 11. Keep the focus ring: outline removed on focus with no :focus-visible replacement in the same file.
  ['focus-ring', 'Keep the focus ring (tip 11)', 'FAIL', t => {
    const visible = /:focus-visible[^{]*\{[^}]*(outline|box-shadow|border)/i.test(t);
    return rules(t).filter(r => {
      if (!/outline\s*:\s*(none|0)\b/i.test(r.body) || /:focus-visible/i.test(r.sel) || waived(t, r)) return false;
      if (/:focus(?![-\w])/i.test(r.sel)) return !visible;   // a:focus{outline:none} is fine only next to a :focus-visible ring
      return /(^|[\s,])(\*|button|a|input|select|textarea)(?=[\s,:.[]|$)/i.test(r.sel) && !visible;   // global reset with no ring anywhere
    }).map(r => `line ${r.line}: ${r.sel.slice(0, 50)}`);
  }],
  // 13. No thin small text: weight 100-300 below 14 px.
  ['thin-small-text', 'No thin small text (tip 13)', 'FAIL', t => rules(t).filter(r => {
    const w = /font-weight\s*:\s*(100|200|300|thin|lighter)\b/i.exec(r.body);
    const s = /font-size\s*:\s*([\d.]+(?:px|rem|em))/i.exec(r.body) || /\bfont\s*:\s*(?:\w+\s+)*?(100|200|300)\s+([\d.]+(?:px|rem|em))/i.exec(r.body);
    const fw = w || (/\bfont\s*:\s*(100|200|300)\s/i.exec(r.body));
    const size = s && px(s[s.length - 1]);
    return fw && size && size < 14 && !waived(t, r);
  }).map(r => `line ${r.line}: ${r.sel.slice(0, 50)}`)],
  // 15. Full screens in svh: 100vh jumps under phone address bars; pair it with svh/dvh in the same rule.
  ['vh-not-svh', 'Full screens in svh (tip 15)', 'FAIL', t => rules(t)
    .filter(r => /\b100vh\b/.test(r.body) && !/\b\d+(svh|dvh|lvh)\b/.test(r.body) && !waived(t, r)).map(r => `line ${r.line}: ${r.sel.slice(0, 50)}`)],
  // 12. Nothing scrolls sideways: width:100vw adds the scrollbar's width; fixed widths wider than a phone.
  ['sideways', 'Nothing scrolls sideways (tip 12)', 'FAIL', t => rules(t).filter(r =>
    // a min-width inside an overflow-x scroll box (wide tables, drawn scenes) is fine, so only fixed widths and 100vw count
    (/(^|[;\s])(min-)?width\s*:\s*100vw\b/.test(r.body) || [...r.body.matchAll(/(^|[;{\s])width\s*:\s*(\d{3,4})px/g)].some(m => +m[2] > 390))
    && !/max-width\s*:\s*(100%|\d+(px|vw|rem))/.test(r.body) && !waived(t, r))
    .map(r => `line ${r.line}: ${r.sel.slice(0, 50)}`)],
  // 3. 24 fps or more: style-changing setInterval slower than 24 frames a second (42-250 ms) instead of CSS/rAF.
  ['low-fps', 'Animations at 24 fps or more (tip 3)', 'WARN', t => [...t.matchAll(/setInterval\(([\s\S]{0,300}?),\s*(\d{2,3})\s*\)/g)]
    .filter(m => +m[2] > 42 && +m[2] <= 250 && /\.style\.|transform|opacity|classList/.test(m[1]))
    .map(m => `every ${m[2]} ms`)],
  // 3b. Move with transform and opacity, not size or position (24 Dec 2026, from GreenSock's gsap-performance skill, MIT):
  // animating width, height, top, left, margin or padding makes the phone lay the page out again on every frame.
  ['layout-motion', 'Move with transform, not size (tip 3)', 'FAIL', t => {
    const LAY = '(?:(?:max-|min-)?(?:width|height)|top|left|right|bottom|inset|(?:margin|padding)(?:-[a-z]+)*|font-size)';
    const css = t.replace(/\/\*(?![^*]*polish:\s*ok)[\s\S]*?\*\//gi, c => c.replace(/[^\n]/g, ' '));
    const at = i => css.slice(0, i).split('\n').length, ok = i => WAIVE.test(css.split('\n')[at(i) - 1]);
    const out = [];
    for (const m of css.matchAll(/transition(?:-property)?\s*:\s*([^;}{]+)/g))
      if (new RegExp(`(^|,)\\s*${LAY}(?=\\s|,|$)`).test(m[1].trim()) && !ok(m.index)) out.push(`line ${at(m.index)}: transition ${m[1].trim().slice(0, 40)}`);
    for (const m of css.matchAll(/@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^{}]*\})+)/g))
      if (new RegExp(`[{;]\\s*${LAY}\\s*:`).test(m[2]) && !ok(m.index)) out.push(`line ${at(m.index)}: @keyframes ${m[1]}`);
    return out;
  }],
  // Buttons and links say what happens when read alone (BRAND-WORDS.md, 24 Dec 2026). An aria-label that says it is fine too.
  ['vague-button', 'Buttons say what they do', 'FAIL', t => [...t.matchAll(/<(button|a)\b([^>]*)>\s*([^<>{}$`]{1,40}?)\s*<\/\1>/gi)]
    .filter(m => /^(submit|click here|here|get started|learn more|read more|proceed|go|ok|okay)[.!→\s]*$/i.test(m[3]) && !/aria-label/i.test(m[2])
      && !WAIVE.test(t.split('\n')[t.slice(0, m.index).split('\n').length - 1]))
    .map(m => `line ${t.slice(0, m.index).split('\n').length}: "${m[3]}"`)],
];

// ---------- per-site checks (need the whole site's text) ----------
export const SITE_CHECKS = [
  // 7. Slashed zeros in code: a site that shows code or IDs in monospace sets slashed-zero somewhere.
  // (Only code, not prices: a slashed zero in ₹4,999 confuses a layman.)
  ['slashed-zero', 'Slashed zeros in code (tip 7)', 'WARN', all => /<(code|pre|kbd|samp)\b/i.test(all) && !/slashed-zero/i.test(all)
    ? ['code text without font-variant-numeric: slashed-zero'] : []],
  // 17. Hang the quote marks: quotes start on the text edge (hanging-punctuation or a negative indent).
  ['hang-quotes', 'Hang the quote marks (tip 17)', 'WARN', all => /<blockquote[^>]*>\s*(<p[^>]*>)?\s*[“"«]/i.test(all) && !/hanging-punctuation|text-indent\s*:\s*-/i.test(all)
    ? ['a blockquote opens with a quote mark that is not hung'] : []],
  // 2. Meta tags + preview image: pages with a <title> carry a description and an og:image (SEO-CHECKS.md covers the rest).
  // Tab Lifeboat and Ledger Peaks add their og tags when the site is built (build.mjs / build.py), so their sources are skipped.
  ['preview-image', 'Meta tags + preview image (tip 2)', 'WARN', (all, pages) => pages
    .filter(([f]) => !/^(04-extensions\/(site|src)|06-finops\/design|02-jobcard\/apps\/jyotish)\//.test(f))   // + the extension popup/options, never shared as links;
    // Jyotish: an offline app whose own test bans every remote URL, so its preview card belongs on its public landing page
    .filter(([, t]) => /<title>/i.test(t) && !/name="robots"\s+content="noindex/i.test(t) && /<html/i.test(t)
      && (!/<meta[^>]+name="description"/i.test(t) || !/<meta[^>]+property="og:image"/i.test(t)))
    .map(([f]) => `${f}: missing description or og:image`)],
];

export function scan(text) {
  const res = {};
  for (const [id, , , fn] of CHECKS) res[id] = fn(text);
  return res;
}

export function run() {
  const report = {};
  for (const [site, paths] of Object.entries(SITES)) {
    const fl = paths.flatMap(files);
    const texts = fl.map(f => [path.relative(ROOT, f), fs.readFileSync(f, 'utf8')]);
    report[site] = {};
    for (const [id, label, level, fn] of CHECKS) {
      const hits = texts.flatMap(([f, t]) => fn(t).map(h => `${f}: ${h}`));
      report[site][id] = { label, verdict: hits.length ? level : 'ok', hits };
    }
    const all = texts.map(([, t]) => t).join('\n');
    const pages = texts.filter(([f]) => f.endsWith('.html'));
    for (const [id, label, level, fn] of SITE_CHECKS) {
      const hits = fn(all, pages);
      report[site][id] = { label, verdict: hits.length ? level : 'ok', hits };
    }
  }
  return report;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const rep = run(); let fails = 0;
  if (process.argv.includes('--json')) console.log(JSON.stringify(rep, null, 1));
  for (const [site, r] of Object.entries(rep)) {
    const bad = Object.values(r).filter(v => v.verdict !== 'ok');
    fails += bad.filter(v => v.verdict === 'FAIL').length;
    if (process.argv.includes('--json')) continue;
    const n = Object.keys(r).length;
    console.log(`\n${bad.some(v => v.verdict === 'FAIL') ? '✗' : '✓'} ${site}: ${n - bad.length}/${n} clean`);
    for (const v of bad) console.log(`   ${v.verdict} ${v.label} (${v.hits.length}): ${v.hits.slice(0, 3).join(' | ')}`);
  }
  process.exit(fails ? 1 : 0);
}
