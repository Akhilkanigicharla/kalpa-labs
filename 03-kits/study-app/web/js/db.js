// IndexedDB on the phone: 'kv' (settings, plans, days, cached exam files) and 'reviews' (append-only review log).
// If the browser blocks storage (some private modes), the app keeps working in memory and says so on screen.
const NAME = 'kalpa-study', VERSION = 1;

function req(r) { return new Promise((ok, no) => { r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); }); }

export async function open() {
  try {
    if (!('indexedDB' in globalThis)) throw new Error('no indexedDB');
    const r = indexedDB.open(NAME, VERSION);
    r.onupgradeneeded = () => {
      const db = r.result;
      if (!db.objectStoreNames.contains('kv')) db.createObjectStore('kv');
      if (!db.objectStoreNames.contains('reviews')) db.createObjectStore('reviews', { autoIncrement: true }).createIndex('topic', 'topic');
    };
    const db = await Promise.race([req(r), new Promise((_, no) => setTimeout(() => no(new Error('indexedDB timeout')), 4000))]);
    return idb(db);
  } catch (e) {
    return memory(String(e && e.message || e));
  }
}

function idb(db) {
  const tx = (store, mode) => db.transaction(store, mode).objectStore(store);
  const done = (t) => new Promise((ok, no) => { t.oncomplete = () => ok(); t.onerror = () => no(t.error); t.onabort = () => no(t.error); });
  return {
    kind: 'idb',
    get: (k) => req(tx('kv', 'readonly').get(k)),
    put: (k, v) => req(tx('kv', 'readwrite').put(v, k)),
    async putMany(obj) {
      const t = db.transaction('kv', 'readwrite');
      for (const [k, v] of Object.entries(obj)) t.objectStore('kv').put(v, k);
      return done(t);
    },
    addReview: (row) => req(tx('reviews', 'readwrite').add(row)),
    async reviews(limit = 200000) {
      const out = [];
      return new Promise((ok, no) => {
        const c = tx('reviews', 'readonly').openCursor();
        c.onsuccess = () => { const cur = c.result; if (!cur || out.length >= limit) return ok(out); out.push(cur.value); cur.continue(); };
        c.onerror = () => no(c.error);
      });
    },
    countReviews: () => req(tx('reviews', 'readonly').count()),
    async replaceAll(kv, reviews) {
      const t = db.transaction(['kv', 'reviews'], 'readwrite');
      const k = t.objectStore('kv'), r = t.objectStore('reviews');
      const keep = await req(k.getAllKeys());
      for (const key of keep) if (!String(key).startsWith('kit:')) k.delete(key);   // cached exam files stay
      r.clear();
      for (const [key, v] of Object.entries(kv)) k.put(v, key);
      for (const row of reviews) r.add(row);
      return done(t);
    },
  };
}

function memory(why) {
  const kv = new Map(), rv = [];
  return {
    kind: 'memory', why,
    get: async (k) => kv.get(k),
    put: async (k, v) => { kv.set(k, v); },
    putMany: async (o) => { for (const [k, v] of Object.entries(o)) kv.set(k, v); },
    addReview: async (row) => { rv.push(row); return rv.length; },
    reviews: async (limit = 200000) => rv.slice(0, limit),
    countReviews: async () => rv.length,
    replaceAll: async (o, reviews) => { for (const k of [...kv.keys()]) if (!k.startsWith('kit:')) kv.delete(k); for (const [k, v] of Object.entries(o)) kv.set(k, v); rv.length = 0; rv.push(...reviews); },
  };
}
