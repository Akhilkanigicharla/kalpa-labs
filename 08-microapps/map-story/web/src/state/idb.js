// IndexedDB store for projects ("kalpa-mapstory" / "projects"), with a memory fallback when the browser blocks storage
// (some private windows). Stories never leave the device.
import { memoryStore, summary } from "./autosave.js";

const DB = "kalpa-mapstory", OS = "projects", VERSION = 1;

const req = (r) => new Promise((ok, bad) => { r.onsuccess = () => ok(r.result); r.onerror = () => bad(r.error); });

export async function openStore(idb = globalThis.indexedDB) {
  if (!idb) return memoryStore();
  let db;
  try {
    const open = idb.open(DB, VERSION);
    open.onupgradeneeded = () => { if (!open.result.objectStoreNames.contains(OS)) open.result.createObjectStore(OS, { keyPath: "id" }); };
    db = await Promise.race([req(open), new Promise((_, bad) => setTimeout(() => bad(new Error("storage timeout")), 3000))]);
  } catch {
    return memoryStore();
  }
  const tx = (mode) => db.transaction(OS, mode).objectStore(OS);
  return {
    kind: "indexeddb",
    get: (id) => req(tx("readonly").get(id)).then((v) => v || null),
    put: (rec) => req(tx("readwrite").put(rec)),
    del: (id) => req(tx("readwrite").delete(id)),
    async list() { return (await req(tx("readonly").getAll())).map(summary).sort((a, b) => b.updated - a.updated); },
  };
}

// Ask the browser to keep our storage when space runs low (a no-op where not supported).
export function persist() {
  try { if (navigator.storage && navigator.storage.persist) navigator.storage.persist(); } catch { /* not supported */ }
}
