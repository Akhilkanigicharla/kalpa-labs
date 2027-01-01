// Design, Scenes and Export tabs.
import { CHARTS, CHART_NAMES, TEXT, newId, timeline, moveScene, FREE_SECONDS, MAX_TOTAL } from './project.js';
import { fmt } from './fmt.js';
import { exportVideo, plan, canMp4, fileName, SIZES } from './export.js';
import { readStored, restoreUnlock, PAY } from './unlock.js';
import { $, $$, h, clear, toast, saveBlob, bytes, clock, confirmBox } from './dom.js';

const focused = (el) => document.activeElement === el;
const setVal = (el, v) => { if (el && !focused(el) && el.value !== String(v)) el.value = String(v); };
const radios = (name) => $$(`input[name="${name}"]`);
const setRadio = (name, v) => radios(name).forEach((r) => { r.checked = r.value === String(v); });

// ---------------- Design ----------------
export function mountDesign(app) {
  const patch = (fn, opts) => { const p = structuredClone(app.p); fn(p); app.commit(p, opts); };
  radios('chart').forEach((r) => r.addEventListener('change', () => patch((p) => { p.style.chart = r.value; })));
  for (const k of ['title', 'subtitle', 'source']) {
    const el = $('#' + k);
    el.maxLength = TEXT[k];
    el.addEventListener('input', () => patch((p) => { p[k] = el.value; }, { coalesce: true }));
    el.addEventListener('change', () => patch((p) => { p[k] = el.value; }));
  }
  const unit = () => patch((p) => {
    p.style.unit = { style: $('#unit-style').value, prefix: $('#unit-prefix').value, suffix: $('#unit-suffix').value, decimals: Number($('#unit-dec').value) || 0 };
  }, { coalesce: true });
  ['#unit-style', '#unit-prefix', '#unit-suffix', '#unit-dec'].forEach((s) => $(s).addEventListener('input', unit));
  $('#top').addEventListener('input', (e) => patch((p) => { p.style.top = Number(e.target.value); }, { coalesce: true }));
  radios('palette').forEach((r) => r.addEventListener('change', () => patch((p) => { p.style.brand = r.value === 'brand' ? $('#brand').value : ''; })));
  $('#brand').addEventListener('input', (e) => { setRadio('palette', 'brand'); patch((p) => { p.style.brand = e.target.value; }, { coalesce: true }); });
  radios('aspect').forEach((r) => r.addEventListener('change', () => patch((p) => { p.style.aspect = r.value; })));
  radios('vtheme').forEach((r) => r.addEventListener('change', () => patch((p) => { p.style.theme = r.value; })));
  $('#lang').addEventListener('change', (e) => patch((p) => { p.style.lang = e.target.value; }));

  app.on((p) => {
    setRadio('chart', p.style.chart);
    setVal($('#title'), p.title); setVal($('#subtitle'), p.subtitle); setVal($('#source'), p.source);
    setVal($('#unit-style'), p.style.unit.style); setVal($('#unit-prefix'), p.style.unit.prefix);
    setVal($('#unit-suffix'), p.style.unit.suffix); setVal($('#unit-dec'), p.style.unit.decimals);
    $('#unit-demo').textContent = `12345678 shows as ${fmt(12345678, p.style.unit)}`;
    setVal($('#top'), p.style.top); $('#top-out').textContent = String(p.style.top);
    setRadio('palette', p.style.brand ? 'brand' : 'kalpa'); if (p.style.brand) setVal($('#brand'), p.style.brand);
    setRadio('aspect', p.style.aspect); setRadio('vtheme', p.style.theme); setVal($('#lang'), p.style.lang);
    for (const k of ['title', 'subtitle', 'source']) $(`#${k}-count`).textContent = `${(p[k] || '').length}/${TEXT[k]}`;
  });
}

// ---------------- Scenes ----------------
const TYPE_NAMES = { title: 'Title card', chart: 'Chart', card: 'Closing card' };

export function mountScenes(app) {
  const add = (type) => {
    const p = structuredClone(app.p);
    if (p.scenes.length >= 12) return toast('A video can have up to 12 scenes.', { kind: 'warn' });
    const sc = { id: newId(), type, duration: type === 'chart' ? 12 : 3, caption: '' };
    if (type === 'card') sc.text = '';
    p.scenes.push(sc);
    app.commit(p);
    requestAnimationFrame(() => { const el = document.querySelector(`[data-scene="${sc.id}"] textarea`); if (el) el.focus(); });
  };
  $('#add-title').addEventListener('click', () => add('title'));
  $('#add-chart').addEventListener('click', () => add('chart'));
  $('#add-card').addEventListener('click', () => add('card'));
  app.on((p) => renderScenes(app, p));
}

function renderScenes(app, p) {
  const box = $('#scenes');
  if (box.contains(document.activeElement) && /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)) {
    updateTotals(app, p); return;
  }
  clear(box);
  const tl = timeline(p);
  const edit = (id, fn, opts) => { const q = structuredClone(app.p); const sc = q.scenes.find((s) => s.id === id); if (sc) { fn(sc); app.commit(q, opts); } };
  p.scenes.forEach((sc, k) => {
    const part = tl.parts.find((x) => x.scene.id === sc.id);
    const head = h('div', { class: 'scene-head' },
      h('span', { class: 'badge' }, String(k + 1)),
      h('strong', {}, TYPE_NAMES[sc.type]),
      h('span', { class: 'muted small' }, part ? `${clock(part.start)}–${clock(part.end)}` : 'past 3 min, not in the video'),
      h('span', { class: 'grow' }),
      h('button', { type: 'button', class: 'icon', 'aria-label': `Play scene ${k + 1}`, onclick: () => { if (part) { app.preview.jump(part.start); app.preview.toggle(); } } }, '▶'),
      h('button', { type: 'button', class: 'icon', 'aria-label': `Move scene ${k + 1} up`, disabled: k === 0, onclick: () => app.commit(moveScene(app.p, sc.id, -1)) }, '↑'),
      h('button', { type: 'button', class: 'icon', 'aria-label': `Move scene ${k + 1} down`, disabled: k === p.scenes.length - 1, onclick: () => app.commit(moveScene(app.p, sc.id, 1)) }, '↓'),
      h('button', { type: 'button', class: 'icon', 'aria-label': `Duplicate scene ${k + 1}`, disabled: p.scenes.length >= 12, onclick: () => {
        const q = structuredClone(app.p); q.scenes.splice(k + 1, 0, { ...structuredClone(sc), id: newId() }); app.commit(q);
      } }, '⧉'),
      h('button', { type: 'button', class: 'icon danger', 'aria-label': `Delete scene ${k + 1}`, disabled: p.scenes.length <= 1, onclick: () => {
        const q = structuredClone(app.p); q.scenes.splice(k, 1); app.commit(q);
        toast(`Deleted scene ${k + 1}.`, { action: 'Undo', onAction: app.undo });
      } }, '×'));
    const dur = h('label', { class: 'f small-f' }, 'Seconds',
      h('input', { type: 'number', min: 1, max: 60, step: 0.5, value: sc.duration, inputmode: 'decimal',
        onchange: (e) => edit(sc.id, (s) => { s.duration = Math.min(60, Math.max(1, Number(e.target.value) || 3)); }) }));
    const fields = [dur];
    if (sc.type === 'chart') {
      fields.push(h('label', { class: 'f small-f' }, 'Chart',
        h('select', { onchange: (e) => edit(sc.id, (s) => { if (e.target.value) s.chart = e.target.value; else delete s.chart; }) },
          h('option', { value: '', selected: !sc.chart }, `Same as design (${CHART_NAMES[p.style.chart]})`),
          CHARTS.map((c) => h('option', { value: c, selected: sc.chart === c }, CHART_NAMES[c])))));
      const kind = sc.chart || p.style.chart;
      if ((kind === 'columns' || kind === 'cards') && p.data.periods.length) {
        fields.push(h('label', { class: 'f small-f' }, 'Period',
          h('select', { onchange: (e) => edit(sc.id, (s) => { const v = Number(e.target.value); if (v >= 0) s.period = v; else delete s.period; }) },
            h('option', { value: -1, selected: !Number.isInteger(sc.period) }, 'Latest'),
            p.data.periods.map((per, j) => h('option', { value: j, selected: sc.period === j }, per)))));
      }
    }
    const body = h('div', { class: 'scene-body' }, h('div', { class: 'row wrap' }, fields));
    if (sc.type === 'card') {
      body.append(h('label', { class: 'f' }, 'Card text (empty = written from your data)',
        h('textarea', { rows: 2, maxlength: TEXT.title, lang: p.style.lang, value: sc.text || '', placeholder: 'e.g. China grew 14x in 24 years',
          oninput: (e) => edit(sc.id, (s) => { s.text = e.target.value; }, { coalesce: true }) })));
    }
    body.append(h('label', { class: 'f' }, 'Subtitle (shown word by word)',
      h('textarea', { rows: 2, maxlength: TEXT.caption, lang: p.style.lang, value: sc.caption || '',
        placeholder: p.style.lang === 'te' ? 'ఉదా: 30 ఏళ్లలో ఎవరు ముందుకు వచ్చారు?' : p.style.lang === 'hi' ? 'जैसे: 30 साल में कौन आगे निकला?' : 'e.g. Who climbed the most in 30 years?',
        oninput: (e) => edit(sc.id, (s) => { s.caption = e.target.value; }, { coalesce: true }) })));
    box.append(h('li', { class: 'scene card', 'data-scene': sc.id }, head, body));
  });
  updateTotals(app, p);
}

function updateTotals(app, p) {
  const tl = timeline(p);
  $('#total-length').textContent = `Video length ${clock(tl.total)}${tl.total >= MAX_TOTAL ? ' (3 min, the most)' : ''}`;
  $('#free-note').hidden = app.pro || tl.total <= FREE_SECONDS;
}

// ---------------- Export ----------------
let job = null;

export function mountExport(app) {
  const sizeOf = () => Number((radios('size').find((r) => r.checked) || {}).value || 720);
  $('#make').addEventListener('click', () => make(app, sizeOf()));
  $('#cancel').addEventListener('click', () => { if (job) job.abort(); });
  radios('size').forEach((r) => r.addEventListener('change', () => describe(app, sizeOf())));

  $('#restore-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = $('#restore-btn'), msg = $('#restore-msg');
    btn.disabled = true; btn.setAttribute('aria-busy', 'true'); msg.textContent = 'Checking…'; msg.dataset.state = '';
    const r = await restoreUnlock(localStorage, $('#pid').value);
    btn.disabled = false; btn.removeAttribute('aria-busy');
    if (!r.ok) { msg.textContent = r.message; msg.dataset.state = 'bad'; return; }
    const u = await app.refreshUnlock();
    msg.textContent = u.paid ? 'Chart Story Pro is on for this browser.' : 'Saved. We could not confirm it just now; try again in a minute.';
    msg.dataset.state = u.paid ? 'ok' : 'bad';
    if (u.paid) toast('Chart Story Pro is on. Full length, no watermark, 1080p and 4K.', { kind: 'ok' });
  });
  $('#skill-dl').addEventListener('click', async () => {
    const btn = $('#skill-dl'), u = readStored(localStorage);
    if (!u) return toast('Chart Story Pro is not on this browser yet.', { kind: 'warn' });
    btn.disabled = true; btn.setAttribute('aria-busy', 'true');
    try {
      const r = await fetch('/chart-story/api/skill', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ unlock: u }),
        signal: AbortSignal.timeout ? AbortSignal.timeout(30000) : undefined });
      if (!r.ok) { let j = {}; try { j = await r.json(); } catch { /* not json */ } throw new Error(j.error || 'The download did not start. Try again in a minute.'); }
      saveBlob(await r.blob(), 'chart-story-skill.zip');
    } catch (e) {
      toast(e && e.message && !/abort|timeout/i.test(e.name || '') ? e.message : 'Could not reach Kalpa. Check your internet and try again.', { kind: 'error' });
    } finally { btn.disabled = false; btn.removeAttribute('aria-busy'); }
  });
  $$('[data-pay]').forEach((a) => { a.href = PAY[a.dataset.pay]; });
  $('#export-share').addEventListener('click', share);
  app.on(() => { proState(app); describe(app, sizeOf()); });
}

function proState(app) {
  const on = app.pro;
  radios('size').forEach((r) => {
    const pro = SIZES[r.value] && SIZES[r.value].pro;
    r.disabled = pro && !on;
    if (r.disabled && r.checked) setRadio('size', 720);
  });
  $('#pro-on').hidden = !on; $('#pro-off').hidden = on;
  const why = app.unlock && app.unlock.why;
  $('#pro-why').textContent = why === 'offline' ? 'We could not check your Pro unlock (offline?). Free settings are used until it is checked.'
    : why === 'off' ? 'Pro unlocks are being switched on. Please try again later.'
      : why === 'expired' ? 'This unlock has ended.' : '';
}

let canH264 = null;
async function describe(app, size) {
  const pl = plan(app.p, { size, pro: app.pro });
  if (canH264 === null) canH264 = await canMp4(pl.w, pl.h).catch(() => false);
  $('#plan').textContent = `${canH264 ? 'MP4 (H.264)' : 'WebM'} · ${pl.w}×${pl.h} · ${clock(pl.seconds)}${pl.watermark ? ' · with watermark' : ''}`;
  $('#webm-note').hidden = !!canH264;
}

// The canvas only uses a web font once it has loaded, so the video's first frames would otherwise show a fallback face.
export async function fontsReady(p) {
  if (!document.fonts || !document.fonts.load) return;
  const sample = p.style.lang === 'te' ? 'తెలుగు' : p.style.lang === 'hi' ? 'हिन्दी' : 'Aa1';
  try { await Promise.race([Promise.all([document.fonts.load('650 40px "IBM Plex Sans"', 'Aa1'), document.fonts.load('600 40px "IBM Plex Sans"', sample + 'Aa')]), new Promise((r) => setTimeout(r, 3000))]); } catch { /* draw with the fallback */ }
}

let last = null;
async function make(app, size) {
  if (job) return;
  const p = app.p;
  if (!p.data.names.length) { toast('Add some data first (Data tab).', { kind: 'warn' }); app.showTab('t-data'); return; }
  const pl = plan(p, { size, pro: app.pro });
  if (pl.seconds > 60 && !(await confirmBox('Make a long video?', `This video is ${clock(pl.seconds)} long. Keep this tab open while it is made; it can take a few minutes on a phone.`, 'Make it'))) return;
  job = new AbortController();
  await fontsReady(p);
  const started = performance.now();
  app.preview.pause();
  $('#make').disabled = true; $('#make').setAttribute('aria-busy', 'true');
  $('#progress-box').hidden = false; $('#result').hidden = true;
  const bar = $('#progress'), txt = $('#prog-text');
  bar.value = 0; txt.textContent = 'Starting…';
  try {
    const res = await exportVideo(p, {
      size, pro: app.pro, signal: job.signal,
      // A detached <canvas>, not OffscreenCanvas: the WebM fallback needs canvas.captureStream(), which OffscreenCanvas lacks.
      makeCanvas: (w, hh) => Object.assign(document.createElement('canvas'), { width: w, height: hh }),
      onProgress: (done, total) => {
        bar.max = total; bar.value = done;
        const el = (performance.now() - started) / 1000, left = done > 5 ? (el / done) * (total - done) : null;
        txt.textContent = `${Math.round((done / total) * 100)}% · frame ${done} of ${total}${left !== null ? ` · about ${clock(left)} left` : ''}`;
      },
    });
    last = { blob: res.blob, name: fileName(p, res) };
    $('#result-meta').textContent = `${res.type.toUpperCase()} · ${res.w}×${res.h} · ${clock(res.seconds)} · ${bytes(res.blob.size)}`;
    const dl = $('#export-dl');
    if (dl.dataset.url) URL.revokeObjectURL(dl.dataset.url);
    dl.dataset.url = URL.createObjectURL(res.blob);
    dl.href = dl.dataset.url; dl.download = last.name;
    $('#export-share').hidden = !(navigator.canShare && navigator.canShare({ files: [new File([res.blob], last.name, { type: res.blob.type })] }));
    $('#result').hidden = false;
    toast(`Your video is ready: ${last.name}`, { kind: 'ok' });
    if (window.KlMotion && KlMotion.check) KlMotion.check($('#result'));
  } catch (e) {
    if (e && e.name === 'AbortError') toast('Stopped. Nothing was saved; your project is unchanged.');
    else toast(`The video could not be made: ${e && e.message ? e.message : e}. Your work is saved. Try 720p or the latest Chrome.`, { kind: 'error', ms: 10000 });
  } finally {
    job = null;
    $('#make').disabled = false; $('#make').removeAttribute('aria-busy');
    $('#progress-box').hidden = true;
  }
}

async function share() {
  if (!last) return;
  try { await navigator.share({ files: [new File([last.blob], last.name, { type: last.blob.type })], title: 'Chart video' }); }
  catch (e) { if (!e || e.name !== 'AbortError') toast('Sharing did not work here. Use Download instead.', { kind: 'warn' }); }
}
