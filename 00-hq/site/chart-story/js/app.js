// Chart Story app: state, undo/redo, autosave, the live preview loop, tabs and keyboard shortcuts.
// The tabs themselves are in ui-data.js (data in) and ui-panels.js (design, scenes, export).
import { defaultProject, sanitize, sanitizeModel, timeline } from './project.js';
import { History, autosaver, debounce } from './store.js';
import { drawFrame } from './draw.js';
import { checkUnlock } from './unlock.js';
import { $, $$, toast, confirmBox, clock, reduced } from './dom.js';
import { mountData } from './ui-data.js';
import { mountDesign, mountScenes, mountExport, fontsReady } from './ui-panels.js';

const hist = new History(100);
const saver = autosaver();
let P = defaultProject();
const listeners = new Set();

export const app = {
  get p() { return P; },
  pro: false,
  unlock: { paid: false, why: 'none' },
  // Replace the project. `coalesce` (typing) records one undo step per pause instead of one per key.
  commit(next, { coalesce = false, silent = false } = {}) {
    if (!coalesce) pushLater.flush();   // first record the typed state still waiting, so undo goes back to it
    P = sanitize(next);
    if (coalesce) pushLater(); else pushNow();
    if (!silent) emit();
    preview.reset();
  },
  on(fn) { listeners.add(fn); return () => listeners.delete(fn); },
  emit,
};

function emit() { for (const fn of listeners) { try { fn(P); } catch (e) { console.error(e); } } }

// ---------- undo / redo + autosave ----------
const status = () => $('#save-state');
function pushNow() {
  const json = JSON.stringify(P);
  if (hist.push(json)) save(json);
  syncUndo();
}
const pushLater = debounce(pushNow, 600);
const save = debounce(async (json) => {
  const s = status();
  if (s) { s.textContent = 'Saving…'; s.dataset.state = 'saving'; }
  const r = await saver.save(json);
  if (!s) return;
  if (r.ok) { s.textContent = 'Saved on this device'; s.dataset.state = 'ok'; }
  else {
    s.textContent = r.why === 'full' ? 'Not saved: storage full' : 'Not saved (private window?)';
    s.dataset.state = 'bad';
  }
}, 400);

function syncUndo() {
  const u = $('#undo'), r = $('#redo');
  if (u) u.disabled = !hist.canUndo;
  if (r) r.disabled = !hist.canRedo;
}

function undo() {
  pushLater.flush();
  const s = hist.undo();
  if (s === null) return;
  P = sanitize(JSON.parse(s)); save(s); syncUndo(); emit(); preview.reset();
  toast('Undone', { ms: 1500 });
}
function redo() {
  const s = hist.redo();
  if (s === null) return;
  P = sanitize(JSON.parse(s)); save(s); syncUndo(); emit(); preview.reset();
  toast('Redone', { ms: 1500 });
}

// ---------- live preview: the same drawFrame the exporter uses ----------
const preview = (() => {
  let t = 0, playing = false, last = 0, raf = 0, tl = timeline(P), dirty = true;
  const cv = () => $('#preview'), scrub = () => $('#scrub');
  function size() {
    const c = cv();
    if (!c) return;
    const [aw, ah] = P.style.aspect === '16:9' ? [16, 9] : P.style.aspect === '1:1' ? [1, 1] : [9, 16];
    const box = c.parentElement.getBoundingClientRect();
    const maxH = Math.max(220, Math.min(window.innerHeight * (window.innerWidth < 760 ? 0.42 : 0.7), 760));
    let w = Math.min(box.width || 320, 640), hh = (w * ah) / aw;
    if (hh > maxH) { hh = maxH; w = (hh * aw) / ah; }
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const W = Math.round(w * dpr), H = Math.round(hh * dpr);
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H; }
    c.style.width = `${Math.round(w)}px`; c.style.height = `${Math.round(hh)}px`;
    c.parentElement.dataset.aspect = P.style.aspect;
    dirty = true;
  }
  function draw() {
    const c = cv();
    if (!c) return;
    try {
      drawFrame(c.getContext('2d'), c.width, c.height, P, t, { watermark: !app.pro, tl });
      $('#frame-error').hidden = true;
    } catch (e) {
      const box = $('#frame-error');
      box.hidden = false; box.textContent = `This frame could not be drawn: ${e && e.message ? e.message : e}. Your work is saved.`;
    }
    const s = scrub();
    if (s) { s.max = String(tl.total); s.value = String(t); s.setAttribute('aria-valuetext', `${clock(t)} of ${clock(tl.total)}`); }
    const time = $('#time');
    if (time) time.textContent = `${clock(t)} / ${clock(tl.total)}`;
    dirty = false;
  }
  function loop(now) {
    if (playing) {
      t += Math.min(0.1, (now - (last || now)) / 1000);
      last = now;
      if (t >= tl.total) { t = tl.total; setPlaying(false); }
      draw();
    } else if (dirty) draw();
    raf = requestAnimationFrame(loop);
  }
  function setPlaying(v) {
    playing = v; last = 0;
    const b = $('#play');
    if (b) { b.setAttribute('aria-pressed', String(v)); b.querySelector('span').textContent = v ? 'Pause' : 'Play'; }
  }
  return {
    start() { size(); cancelAnimationFrame(raf); raf = requestAnimationFrame(loop); },
    reset() { tl = timeline(P); if (t > tl.total) t = 0; dirty = true; },
    resize: size,
    toggle() { if (!playing && t >= tl.total - 0.05) t = 0; setPlaying(!playing); },
    seek(x) { t = Math.min(Math.max(0, x), tl.total); dirty = true; },
    jump(sec) { t = sec; setPlaying(false); dirty = true; },
    pause() { setPlaying(false); },
    get t() { return t; },
  };
})();
app.preview = preview;

// ---------- tabs (WAI-ARIA tabs pattern: arrow keys move, Home/End, one tab stop) ----------
function tabs() {
  const list = $('[role=tablist]');
  const all = $$('[role=tab]', list);
  const show = (tab, focus = true) => {
    all.forEach((t) => {
      const on = t === tab;
      t.setAttribute('aria-selected', String(on)); t.tabIndex = on ? 0 : -1;
      $('#' + t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tab.focus();
    try { sessionStorage.setItem('cs-tab', tab.id); } catch { /* private mode */ }
  };
  all.forEach((t, i) => {
    t.addEventListener('click', () => show(t));
    t.addEventListener('keydown', (e) => {
      const k = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (k) { e.preventDefault(); show(all[(i + k + all.length) % all.length]); }
      if (e.key === 'Home') { e.preventDefault(); show(all[0]); }
      if (e.key === 'End') { e.preventDefault(); show(all[all.length - 1]); }
    });
  });
  let first = all[0];
  try { first = all.find((t) => t.id === sessionStorage.getItem('cs-tab')) || first; } catch { /* ignore */ }
  show(first, false);
  app.showTab = (id) => show($('#' + id));
}

// ---------- page theme (light by default; dark only when chosen) ----------
function themeToggle() {
  const b = $('#theme');
  const set = (v) => {
    document.documentElement.dataset.theme = v;
    b.setAttribute('aria-pressed', String(v === 'dark'));
    b.querySelector('span').textContent = v === 'dark' ? 'Light page' : 'Dark page';
    try { localStorage.setItem('cs-theme', v); } catch { /* ignore */ }
  };
  let v = 'light';
  try { v = localStorage.getItem('cs-theme') === 'dark' ? 'dark' : 'light'; } catch { /* ignore */ }
  set(v);
  b.addEventListener('click', () => set(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'));
}

// ---------- Pro unlock, checked with the server on load ----------
export async function refreshUnlock() {
  const r = await checkUnlock(localStorage);
  app.unlock = r; app.pro = !!r.paid;
  document.documentElement.classList.toggle('is-pro', app.pro);
  emit(); preview.reset();
  return r;
}

async function boot() {
  themeToggle();
  tabs();
  mountData(app); mountDesign(app); mountScenes(app); mountExport(app);

  $('#undo').addEventListener('click', undo);
  $('#redo').addEventListener('click', redo);
  $('#play').addEventListener('click', () => preview.toggle());
  $('#scrub').addEventListener('input', (e) => { preview.pause(); preview.seek(Number(e.target.value)); });
  $('#new').addEventListener('click', async () => {
    if (!(await confirmBox('Start a new video?', 'This clears the data, design and scenes on this device. You can undo it right after.', 'Start new'))) return;
    app.commit(defaultProject());
    toast('Started a new video.', { action: 'Undo', onAction: undo });
  });
  document.addEventListener('keydown', (e) => {
    const mod = e.ctrlKey || e.metaKey;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target && e.target.tagName) || '') || (e.target && e.target.isContentEditable);
    if (mod && e.key.toLowerCase() === 'z' && !typing) { e.preventDefault(); if (e.shiftKey) redo(); else undo(); }
    else if (mod && e.key.toLowerCase() === 'y' && !typing) { e.preventDefault(); redo(); }
    else if (e.key === ' ' && !typing && !(e.target && /^(BUTTON|A|SUMMARY)$/.test(e.target.tagName))) { e.preventDefault(); preview.toggle(); }
  });
  // The step tabs stick just under the header; on a phone the header wraps to two rows, so track its real height.
  const topBar = $('header.top');
  const topH = () => { if (topBar) document.documentElement.style.setProperty('--top-h', `${topBar.offsetHeight}px`); };
  topH();
  window.addEventListener('resize', debounce(() => { topH(); preview.resize(); }, 120));
  window.addEventListener('offline', () => toast('You are offline. Editing and making videos still work; live data and Pro checks wait until you are back.', { kind: 'warn', ms: 8000 }));
  // Closing the tab or switching apps right after typing: write the last words now, not a second later.
  const saveNow = () => { pushLater.flush(); save.flush(JSON.stringify(P)); };
  window.addEventListener('pagehide', saveNow);
  document.addEventListener('visibilitychange', () => { if (document.hidden) saveNow(); });
  window.addEventListener('online', () => toast('Back online.', { ms: 2500 }));
  $('#forget').addEventListener('click', async () => {
    if (!(await confirmBox('Delete your saved project?', 'This removes the project and the Google Sheet link saved in this browser. It cannot be undone.', 'Delete'))) return;
    pushLater.cancel && pushLater.cancel(); save.cancel && save.cancel();
    await saver.clear();
    try { ['cs-sheet', 'cs-tab', 'cs-theme'].forEach((k) => { localStorage.removeItem(k); sessionStorage.removeItem(k); }); } catch { /* ignore */ }
    P = defaultProject(); hist.past = []; hist.future = []; hist.now = JSON.stringify(P); syncUndo(); emit(); preview.reset();
    const s = status(); if (s) { s.textContent = 'Deleted from this device'; s.dataset.state = ''; }
    toast('Your saved project was deleted from this device.');
  });
  app.on(() => preview.resize());
  if (document.fonts && document.fonts.addEventListener) document.fonts.addEventListener('loadingdone', () => preview.reset());
  let lang = '';
  app.on((p) => { if (p.style.lang !== lang) { lang = p.style.lang; fontsReady(p).then(() => preview.reset()); } });

  // Restore the last project from this device, or start from the example.
  const stored = await saver.load();
  let restored = false;
  if (stored) {
    try { P = sanitize(JSON.parse(stored.json)); restored = P.data.names.length > 0 || !!P.title; } catch { P = defaultProject(); }
  }
  if (!restored) P = await exampleProject();
  hist.push(JSON.stringify(P)); syncUndo();
  emit();
  preview.start();
  document.documentElement.classList.add('ready');
  $('#app').setAttribute('aria-busy', 'false');
  // The MP4 writer comes down now, so a first video can be made after the internet drops, as the offline note says.
  (window.requestIdleCallback || setTimeout)(() => { import('../vendor/mp4-muxer.min.js').catch(() => { /* fetched again at the first video */ }); });
  if (restored) toast('Welcome back. Your last video is restored from this device.', { ms: 4000 });
  if (!reduced() && !restored) preview.toggle();
  refreshUnlock().then((r) => {
    if (r.why === 'refunded') toast('Chart Story Pro was refunded on this browser, so videos are back to the free version.', { kind: 'error' });
  }).catch(() => {});
}

export async function exampleProject() {
  try {
    const r = await fetch('/chart-story/examples/gdp.json', { signal: AbortSignal.timeout ? AbortSignal.timeout(8000) : undefined });
    const ex = await r.json();
    const p = defaultProject(sanitizeModel(ex));
    p.title = ex.title || ''; p.source = ex.source || '';
    if (ex.unit) p.style.unit = { ...p.style.unit, ...ex.unit };
    p.scenes[0].caption = 'Thirty years of the world economy';
    p.scenes[1].caption = 'Watch who climbs and who slips';
    return sanitize(p);
  } catch {
    return defaultProject();
  }
}
app.undo = undo; app.redo = redo; app.refreshUnlock = refreshUnlock;

if (typeof document !== 'undefined') {
  window.addEventListener('error', () => toast(`Something went wrong on this page. ${(status() || { dataset: {} }).dataset.state === 'ok' ? 'Your work is saved; reload' : 'Reload'} to carry on.`, { kind: 'error' }));
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot); else boot();
}
