// "Same photo, other countries" card on the result screen (25 Dec 2026). Draws checkAll() after the person stops
// moving the box, never on every drag frame. Rules that share a reason are listed once under it, as tappable names,
// so 14 rules fit on one phone screen. Text goes in with textContent only.
import { checkAll, countLevels } from './countries.mjs';

const $ = id => document.getElementById(id);
const LABEL = { ready: 'Fits, cut to each rule', fix: 'Fits after a fix in this app', retake: 'Needs a new photo' };
// What the app itself does for each fixable check, for the 'fits after a fix' group.
const FIX = { 'bg-busy': 'Turn on Plain background: these rules allow it', tilted: 'Tap Straighten: these rules allow it', padded: 'The edge is filled with the background colour' };
let timer = 0;

const reasonOf = r => r.level === 'ready' ? 'Every check passes with each rule\'s own crop'
  : r.level === 'fix' ? r.fixHere.map(x => FIX[x.code]).join('. ') : (r.retake[0].fix || r.retake[0].msg);

function chip(r, current, use) {
  const name = `${r.spec.country} · ${r.spec.document.replace(/\s*\(.*\)$/, '')}`;
  const b = document.createElement('button'); b.type = 'button'; b.className = 'ctry-chip'; b.textContent = name;
  if (r.spec.id === current) { b.setAttribute('aria-current', 'true'); b.disabled = true; b.textContent = `${name} (chosen)`; }
  else { b.setAttribute('aria-label', `Use the ${name} rule`); b.addEventListener('click', () => use(r.spec.id)); }
  return b;
}

export function drawCountries(state, metrics, use) {
  clearTimeout(timer);
  timer = setTimeout(() => {
    const box = $('countries'); if (!box || !state.box || !state.specs) return;
    let results;
    try { results = checkAll(state.specs, { image: state.img, box: state.box, metrics }); } catch { box.hidden = true; return; }
    const n = countLevels(results);
    const others = results.filter(r => r.spec.id !== state.spec.id && r.level !== 'retake'), other = others.length, fixes = others.filter(r => r.level === 'fix').length;
    // Lead with what the person can do; the counts follow. Checked against the app's rules; only the office decides.
    $('ctrySum').textContent = (other ? `This photo also works for ${other} other document${other > 1 ? 's' : ''}` + (!fixes ? '.' : fixes === other ? ' after one fix here.' : `, ${fixes} of them after one fix here.`)
      : 'This photo does not fit the other documents yet; the reason for each is below.') + ' Checked against each rule the app holds; only the office decides.';
    const list = $('ctryList'); list.textContent = '';
    for (const level of ['ready', 'fix', 'retake']) {
      const group = results.filter(r => r.level === level);
      if (!group.length) continue;
      const h = document.createElement('li'); h.className = `ctry-h ${level}`; h.textContent = `${LABEL[level]} (${group.length})`;
      list.append(h);
      const byReason = new Map();
      for (const r of group) { const k = reasonOf(r); byReason.set(k, [...(byReason.get(k) || []), r]); }
      for (const [why, rs] of byReason) {
        const li = document.createElement('li'); li.className = `ctry ${level}`;
        const p = document.createElement('p'); p.className = 'ctry-why'; p.textContent = why;
        const chips = document.createElement('div'); chips.className = 'ctry-chips';
        chips.append(...rs.map(r => chip(r, state.spec.id, use)));
        li.append(p, chips); list.append(li);
      }
    }
    box.hidden = false;
  }, 300);
}
