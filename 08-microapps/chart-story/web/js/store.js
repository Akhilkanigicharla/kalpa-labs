// Undo/redo (100 steps) and autosave to IndexedDB, so nothing typed is lost (UX patterns 6 and 19).
export class History {
  constructor(limit = 100) { this.limit = limit; this.past = []; this.future = []; this.now = null; }
  // Record a new state (a JSON string). Same as now = no new step.
  push(state) {
    if (state === this.now) return false;
    if (this.now !== null) { this.past.push(this.now); if (this.past.length > this.limit) this.past.shift(); }
    this.now = state; this.future = [];
    return true;
  }
  undo() { if (!this.past.length) return null; this.future.push(this.now); this.now = this.past.pop(); return this.now; }
  redo() { if (!this.future.length) return null; this.past.push(this.now); this.now = this.future.pop(); return this.now; }
  get canUndo() { return this.past.length > 0; }
  get canRedo() { return this.future.length > 0; }
}

const DB = 'chart-story', STORE = 'projects', KEY = 'current';

function open(idb) {
  return new Promise((res, rej) => {
    const r = idb.open(DB, 1);
    r.onupgradeneeded = () => r.result.createObjectStore(STORE);
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
}

function tx(db, mode, fn) {
  return new Promise((res, rej) => {
    const t = db.transaction(STORE, mode), req = fn(t.objectStore(STORE));
    t.oncomplete = () => res(req && req.result);
    t.onerror = () => rej(t.error);
    t.onabort = () => rej(t.error);
  });
}

// save/load/clear the one working project. Fails quietly to {ok:false} (private mode, storage full) so the app keeps working.
export function autosaver(idb = globalThis.indexedDB) {
  let dbp = null;
  const db = () => (dbp ||= idb ? open(idb) : Promise.reject(new Error('no IndexedDB')));
  return {
    async save(json) {
      try { await tx(await db(), 'readwrite', (s) => s.put({ json, at: Date.now() }, KEY)); return { ok: true }; }
      catch (e) { return { ok: false, why: e && e.name === 'QuotaExceededError' ? 'full' : 'blocked' }; }
    },
    async load() {
      try { const r = await tx(await db(), 'readonly', (s) => s.get(KEY)); return r && typeof r.json === 'string' ? r : null; }
      catch { return null; }
    },
    async clear() {
      try { await tx(await db(), 'readwrite', (s) => s.delete(KEY)); return true; } catch { return false; }
    },
  };
}

// Run fn at most once per `ms` after the last call (typing in the grid, title, captions).
export function debounce(fn, ms) {
  let t = null;
  const d = (...a) => { clearTimeout(t); t = setTimeout(() => { t = null; fn(...a); }, ms); };
  d.flush = (...a) => { if (t) { clearTimeout(t); t = null; fn(...a); } };
  d.cancel = () => { clearTimeout(t); t = null; };
  return d;
}
