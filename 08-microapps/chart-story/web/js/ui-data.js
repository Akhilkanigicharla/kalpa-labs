// Data tab: paste (live as they type), CSV/TSV/XLSX file, live public data (World Bank, Our World in Data), a published
// Google Sheet (re-fetchable), the grid editor and the issues list with one-tap fixes.
import Papa from '../vendor/papaparse.min.js';
import * as fflate from '../vendor/fflate.min.js';
import { parseText, fromRows, toCsv, cloneModel, cleanLabel, LIMITS } from './data.js';
import { readXlsx } from './xlsx.js';
import { check, applyFix } from './validate.js';
import { fetchLive, ourCredit, sheetFromUrl, PRESETS, RX } from './live.js';
import { parseNumber, fmt } from './fmt.js';
import { $, $$, h, clear, toast, saveBlob } from './dom.js';
import { debounce } from './store.js';

const SHEET_KEY = 'cs-sheet';
let busy = null;   // AbortController of the load in flight

export function mountData(app) {
  // ---- source picker (segmented buttons) ----
  const srcBtns = $$('[data-src]');
  const showSrc = (name) => {
    srcBtns.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.src === name)));
    $$('.src-pane').forEach((p) => { p.hidden = p.id !== 'src-' + name; });
  };
  srcBtns.forEach((b) => b.addEventListener('click', () => showSrc(b.dataset.src)));
  showSrc('paste');

  // ---- paste: parsed as they type, previewed at once ----
  const paste = $('#paste'), pasteNote = $('#paste-note');
  const fromPaste = debounce(() => {
    const text = paste.value;
    if (!text.trim()) { pasteNote.textContent = 'Paste a table: a header row, then one row per name (or per year).'; return; }
    const m = parseText(text, Papa);
    if (!m.names.length) { pasteNote.textContent = m.notes[0] || 'No table found yet. Separate columns with commas or tabs.'; pasteNote.dataset.state = 'bad'; return; }
    pasteNote.dataset.state = 'ok';
    pasteNote.textContent = `Read ${m.names.length} names × ${m.periods.length} periods.${m.notes.length ? ' ' + m.notes.join(' ') : ''}`;
    useModel(app, m, { coalesce: true });
  }, 300);
  paste.addEventListener('input', fromPaste);
  $('#paste-example').addEventListener('click', () => {
    paste.value = 'Team,2021,2022,2023,2024\nAsha,120,180,260,310\nRavi,200,210,230,240\nMeera,90,160,250,390\nJohn,150,140,170,210';
    fromPaste(); fromPaste.flush();
  });

  // ---- file: CSV, TSV, TXT, XLSX up to 2 MB, read on this device ----
  const file = $('#file'), drop = $('#drop');
  const takeFile = async (f) => {
    if (!f) return;
    if (f.size > LIMITS.bytes) { showError('That file is over 2 MB. Save just the table you need and try again.'); return; }
    if (!/\.(csv|tsv|txt|xlsx)$/i.test(f.name)) { showError('Chart Story reads .csv, .tsv, .txt and .xlsx files. In Excel or Sheets, use "Save as CSV".'); return; }
    loading(true, `Reading ${f.name}…`);
    try {
      let m;
      if (/\.xlsx$/i.test(f.name)) m = fromRows(readXlsx(new Uint8Array(await f.arrayBuffer()), fflate));
      else m = parseText(await f.text(), Papa);
      if (!m.names.length) throw new Error(m.notes[0] || 'No table was found in that file.');
      useModel(app, m);
      toast(`Opened ${f.name}: ${m.names.length} names × ${m.periods.length} periods.`);
      if (m.notes.length) toast(m.notes.join(' '), { kind: 'warn' });
    } catch (e) {
      showError(e && e.message ? e.message : 'That file could not be read.');
    } finally { loading(false); file.value = ''; }
  };
  file.addEventListener('change', () => takeFile(file.files && file.files[0]));
  ['dragenter', 'dragover'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('over'); }));
  ['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('over'); }));
  drop.addEventListener('drop', (e) => takeFile(e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]));

  // ---- live public data through Kalpa's cached proxy ----
  const presets = $('#presets');
  for (const pr of PRESETS) {
    presets.append(h('button', { type: 'button', class: 'chip', 'data-preset': pr.id, onclick: () => loadLive(app, pickQuery(pr), pr) }, pr.label));
  }
  $('#wb-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const ind = $('#wb-ind').value.trim(), c = $('#wb-c').value.toUpperCase().split(/[\s,;]+/).filter(Boolean);
    const from = $('#wb-from').value, to = $('#wb-to').value;
    if (!RX.ind.test(ind)) return fieldError('#wb-ind', 'An indicator code looks like SP.POP.TOTL (find it on the World Bank data site).');
    const bad = c.filter((x) => !RX.iso3.test(x));
    if (!c.length || bad.length || c.length > 30) return fieldError('#wb-c', bad.length ? `Not a 3-letter country code: ${bad.slice(0, 3).join(', ')}` : 'Add 1 to 30 country codes, like IND, USA, CHN.');
    if (!years(from, to)) return fieldError('#wb-to', 'Years run from 1960 to this year, and "from" must come before "to".');
    loadLive(app, { src: 'wb', ind, c: c.join(';'), from, to });
  });
  $('#owid-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const slug = $('#owid-slug').value.trim().toLowerCase().replace(/^https:\/\/ourworldindata\.org\/grapher\//, '').split(/[?#]/)[0];
    const c = $('#owid-c').value.split(',').map((x) => x.trim()).filter(Boolean);
    if (!RX.slug.test(slug)) return fieldError('#owid-slug', 'Paste the chart name from its address, like life-expectancy.');
    const bad = c.filter((x) => !RX.entity.test(x));
    if (!c.length || bad.length || c.length > 30) return fieldError('#owid-c', bad.length ? `Not a country or region name: ${bad[0]}` : 'Add 1 to 30 names, separated by commas.');
    loadLive(app, { src: 'owid', slug, c: c.join('~'), from: $('#owid-from').value, to: $('#owid-to').value });
  });

  // ---- published Google Sheet (live: tap Refresh to read it again) ----
  const sheetUrl = $('#sheet-url');
  try { const s = JSON.parse(localStorage.getItem(SHEET_KEY) || 'null'); if (s && s.url) sheetUrl.value = s.url; } catch { /* ignore */ }
  const loadSheet = (e) => {
    if (e) e.preventDefault();
    const s = sheetFromUrl(sheetUrl.value);
    if (!s) return fieldError('#sheet-url', 'Paste the link from File › Share › Publish to web (CSV), or a sheet link shared with "Anyone with the link".');
    try { localStorage.setItem(SHEET_KEY, JSON.stringify({ url: sheetUrl.value.trim().slice(0, 600) })); } catch { /* ignore */ }
    loadLive(app, { src: 'sheet', ...s });
  };
  $('#sheet-form').addEventListener('submit', loadSheet);
  $('#sheet-refresh').addEventListener('click', () => loadSheet());

  $('#load-retry').addEventListener('click', () => { if (lastLoad) lastLoad(); });
  $('#load-cancel').addEventListener('click', () => { if (busy) busy.abort(); });

  // ---- grid + issues ----
  $('#grid-prev').addEventListener('click', () => { col0 = Math.max(0, col0 - pageSize()); renderGrid(app); });
  $('#grid-next').addEventListener('click', () => { col0 = Math.min(Math.max(0, app.p.data.periods.length - 1), col0 + pageSize()); renderGrid(app); });
  $('#add-name').addEventListener('click', () => {
    const m = cloneModel(app.p.data);
    if (m.names.length >= LIMITS.names) return toast(`Chart Story takes up to ${LIMITS.names} names.`, { kind: 'warn' });
    if (!m.periods.length) { m.periods = ['2024']; }
    m.names.push(`Name ${m.names.length + 1}`); m.values.push(m.periods.map(() => null));
    app.commit({ ...app.p, data: m });
    focusCell(m.names.length - 1, -1);
  });
  $('#add-period').addEventListener('click', () => {
    const m = cloneModel(app.p.data);
    if (m.periods.length >= LIMITS.periods) return toast(`Chart Story takes up to ${LIMITS.periods} periods.`, { kind: 'warn' });
    const last = m.periods[m.periods.length - 1];
    m.periods.push(/^\d{4}$/.test(last || '') ? String(Number(last) + 1) : `Period ${m.periods.length + 1}`);
    m.values = m.values.map((r) => [...r, null]);
    if (!m.names.length) { m.names = ['Name 1']; m.values = [m.periods.map(() => null)]; }
    app.commit({ ...app.p, data: m });
    col0 = Math.max(0, m.periods.length - pageSize()); renderGrid(app);
  });
  $('#csv-out').addEventListener('click', () => saveBlob(new Blob([toCsv(app.p.data)], { type: 'text/csv' }), 'chart-story-data.csv'));
  $('#transpose').addEventListener('click', () => {
    const m = app.p.data;
    if (!m.names.length) return;
    if (m.periods.length > LIMITS.names || m.names.length > LIMITS.periods) return toast('Too many columns to swap. Remove some first.', { kind: 'warn' });
    const t = { names: [...m.periods], periods: [...m.names], values: m.periods.map((_, j) => m.names.map((_, i) => m.values[i][j])), notes: [], valueLabel: m.valueLabel };
    app.commit({ ...app.p, data: t });
    toast('Swapped names and periods.', { action: 'Undo', onAction: app.undo });
  });

  app.on(() => { renderIssues(app); renderGrid(app); });
}

let lastLoad = null;
const pickQuery = (pr) => Object.fromEntries(['src', 'ind', 'slug', 'c', 'from', 'to'].filter((k) => pr[k] !== undefined).map((k) => [k, pr[k]]));
const years = (a, b) => /^\d{4}$/.test(a) && /^\d{4}$/.test(b) && +a >= 1700 && +b <= new Date().getFullYear() + 1 && +a < +b;

async function loadLive(app, q, preset) {
  lastLoad = () => loadLive(app, q, preset);
  if (busy) busy.abort();
  busy = new AbortController();
  const mine = busy;
  loading(true, q.src === 'sheet' ? 'Reading your Google Sheet…' : `Fetching live data from ${q.src === 'wb' ? 'the World Bank' : 'Our World in Data'}…`);
  const r = await fetchLive(q, { signal: mine.signal });
  if (mine !== busy) return;   // a newer load took over
  busy = null;
  loading(false);
  if (!r.ok) { if (!r.aborted) showError(r.message); return; }
  const m = parseText(r.csv, Papa);
  if (!m.names.length) { showError('That source answered, but no table of numbers was found in it.'); return; }
  const next = { ...app.p, data: m, source: r.source || app.p.source };
  if (preset) {
    // A title the buyer typed is kept; an empty one, the example's or another preset's is replaced by this preset's name.
    const t = app.p.title;
    if (!t || t === "The world's biggest economies, 2000-2024" || PRESETS.some((x) => x.label === t)) next.title = preset.label;
    next.style = { ...app.p.style, unit: { ...preset.unit } };
  }
  app.commit(next);
  const when = r.fetched ? new Date(r.fetched) : null;
  $('#live-stamp').textContent = `Live data: ${r.source || 'source'}${when && !isNaN(when) ? `, fetched ${when.toLocaleString()}` : ''}.`;
  toast(`Loaded ${m.names.length} names × ${m.periods.length} periods. The source is credited in the video.`);
}

// The customer's own numbers. The credit, "$" and " bn" that came with the example or a live table belong to those numbers, so
// they go too: a video must never say "Source: World Bank" under a team's scores. What the customer typed stays.
function useModel(app, m, { coalesce = false } = {}) {
  const next = { ...app.p, data: m };
  if (ourCredit(next.source)) {
    next.source = '';
    next.style = { ...next.style, unit: { ...next.style.unit, prefix: '', suffix: '' } };
  }
  app.commit(next, { coalesce });
}

function loading(on, text = '') {
  $('#loading').hidden = !on;
  $('#loading-text').textContent = text;
  $('#load-cancel').hidden = !on;
  if (on) $('#load-error').hidden = true;
  $('#p-data').setAttribute('aria-busy', String(on));
}
function showError(msg) {
  const box = $('#load-error');
  box.hidden = false;
  $('#load-error-text').textContent = msg + ($('#save-state').dataset.state === 'ok' ? ' Your work is saved.' : '');
  $('#load-retry').hidden = !lastLoad;
}
function fieldError(sel, msg) {
  const el = $(sel), id = el.id + '-err';
  let err = document.getElementById(id);
  if (!err) { err = h('p', { id, class: 'field-err', role: 'alert' }); el.after(err); }
  err.textContent = msg;
  el.setAttribute('aria-invalid', 'true'); el.setAttribute('aria-describedby', id);
  el.focus();
  el.addEventListener('input', () => { el.removeAttribute('aria-invalid'); err.textContent = ''; }, { once: true });
}

// ---- issues list: plain words and one-tap fixes ----
function renderIssues(app) {
  const box = $('#issues');
  clear(box);
  const chart = app.p.style.chart;
  const list = check(app.p.data, chart);
  if (!list.length) { box.append(h('p', { class: 'ok-line' }, h('span', { 'aria-hidden': 'true' }, '✓ '), 'Your table looks good.')); return; }
  for (const it of list) {
    box.append(h('div', { class: `issue ${it.level}` },
      h('p', {}, h('strong', {}, it.level === 'error' ? 'Fix this: ' : 'Check: '), it.text),
      it.fixes.length ? h('div', { class: 'row' }, it.fixes.map((f) => h('button', { type: 'button', class: 'btn sm', onclick: () => {
        app.commit({ ...app.p, data: applyFix(app.p.data, f.id) });
        toast(`Done: ${f.label}.`, { action: 'Undo', onAction: app.undo });
      } }, f.label))) : null));
  }
}

// ---- grid editor: names × periods, paged on small screens ----
let col0 = 0;
const pageSize = () => (window.innerWidth < 760 ? 4 : 8);

function focusCell(i, j) {
  requestAnimationFrame(() => {
    const el = document.querySelector(j < 0 ? `#grid [data-name="${i}"]` : `#grid [data-r="${i}"][data-c="${j}"]`);
    if (el) { el.focus(); el.select && el.select(); }
  });
}

function renderGrid(app) {
  const m = app.p.data, grid = $('#grid');
  const active = document.activeElement;
  if (active && active.tagName === 'INPUT' && grid.contains(active)) return;   // don't redraw under the cursor while typing
  clear(grid);
  $('#grid-count').textContent = m.names.length ? `${m.names.length} names × ${m.periods.length} periods` : 'No data yet';
  $('#grid-empty').hidden = m.names.length > 0;
  grid.hidden = !m.names.length;
  if (!m.names.length) { $('#grid-pager').hidden = true; return; }
  const n = pageSize();
  col0 = Math.min(col0, Math.max(0, m.periods.length - 1));
  const cols = m.periods.slice(col0, col0 + n).map((p, k) => [p, col0 + k]);
  $('#grid-pager').hidden = m.periods.length <= n;
  $('#grid-prev').disabled = col0 === 0;
  $('#grid-next').disabled = col0 + n >= m.periods.length;
  $('#grid-range').textContent = `Periods ${col0 + 1}–${Math.min(m.periods.length, col0 + n)} of ${m.periods.length}`;

  const head = h('tr', {}, h('th', { scope: 'col', class: 'nm' }, 'Name'),
    cols.map(([p, j]) => h('th', { scope: 'col' }, h('input', { class: 'cell head', value: p, 'aria-label': `Period ${j + 1} label`, maxlength: 24,
      onchange: (e) => { const d = cloneModel(app.p.data); d.periods[j] = cleanLabel(e.target.value, 24) || p; app.commit({ ...app.p, data: d }); } }))),
    h('th', { scope: 'col', class: 'act' }, h('span', { class: 'sr' }, 'Remove')));
  const body = m.names.map((name, i) => h('tr', {},
    h('th', { scope: 'row', class: 'nm' }, h('input', { class: 'cell name', value: name, 'data-name': i, 'aria-label': `Name in row ${i + 1}`, maxlength: LIMITS.label,
      onchange: (e) => { const d = cloneModel(app.p.data); d.names[i] = cleanLabel(e.target.value) || name; app.commit({ ...app.p, data: d }); } })),
    cols.map(([p, j]) => {
      const v = m.values[i][j];
      return h('td', {}, h('input', { class: 'cell num', value: v === null ? '' : String(v), inputmode: 'decimal', 'data-r': i, 'data-c': j,
        'aria-label': `${name}, ${p}`, maxlength: 32, autocomplete: 'off',
        oninput: (e) => cellInput(app, e.target, i, j, false), onchange: (e) => cellInput(app, e.target, i, j, true), onkeydown: (e) => cellKeys(e, i, j, m) }));
    }),
    h('td', { class: 'act' }, h('button', { type: 'button', class: 'icon', 'aria-label': `Remove ${name}`, onclick: () => {
      const d = cloneModel(app.p.data); d.names.splice(i, 1); d.values.splice(i, 1);
      app.commit({ ...app.p, data: d });
      toast(`Removed ${name}.`, { action: 'Undo', onAction: app.undo });
    } }, '×'))));
  grid.append(h('caption', { class: 'sr' }, 'Your data: names down the side, periods across the top'), h('thead', {}, head), h('tbody', {}, body));
}

function cellInput(app, el, i, j, final) {
  const raw = el.value.trim();
  const v = raw === '' ? null : parseNumber(raw);
  const errId = 'grid-err';
  if (raw !== '' && v === null) {
    el.setAttribute('aria-invalid', 'true'); el.setAttribute('aria-describedby', errId);
    $('#' + errId).textContent = `“${raw.slice(0, 20)}” is not a number. Type digits like 12,34,567, 1.2M, 45% or 3 crore.`;
    return;
  }
  el.removeAttribute('aria-invalid'); $('#' + errId).textContent = '';
  const d = cloneModel(app.p.data);
  if (d.values[i][j] === v) return;
  d.values[i][j] = v;
  app.commit({ ...app.p, data: d }, { coalesce: !final, silent: !final });
  if (final && v !== null) el.title = fmt(v, app.p.style.unit);
}

// Enter moves down, arrows move between cells when the caret is at the edge (spreadsheet habit).
function cellKeys(e, i, j, m) {
  const move = { Enter: [1, 0], ArrowDown: [1, 0], ArrowUp: [-1, 0] }[e.key];
  const el = e.target;
  let d = move;
  if (!d && e.key === 'ArrowRight' && el.selectionStart === el.value.length) d = [0, 1];
  if (!d && e.key === 'ArrowLeft' && el.selectionStart === 0) d = [0, -1];
  if (!d) return;
  const ni = i + d[0], nj = j + d[1];
  const next = document.querySelector(`#grid [data-r="${ni}"][data-c="${nj}"]`);
  if (next && ni >= 0 && ni < m.names.length) { e.preventDefault(); el.dispatchEvent(new Event('change')); next.focus(); next.select(); }
}
