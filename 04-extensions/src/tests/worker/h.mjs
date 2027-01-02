// Worker harness (from the 31 Dec 2026 third check): runs the BUILT background.js in Node with fakes and a virtual clock.
// BG=<path to background.js>; default is this folder's build output.
import vm from "node:vm"; import fs from "node:fs"; import { webcrypto } from "node:crypto";
const CODE = fs.readFileSync(process.env.BG || new URL("../../.output/chrome-mv3/background.js", import.meta.url).pathname, "utf8");
const MAN = JSON.parse(fs.readFileSync((process.env.BG ? process.env.BG.replace("background.js","") : new URL("../../.output/chrome-mv3/", import.meta.url).pathname) + "manifest.json", "utf8"));
const script = new vm.Script(CODE);
const cl = (x) => x === undefined ? undefined : JSON.parse(JSON.stringify(x));
const turn = () => new Promise((r) => setImmediate(r));
export class World {
  constructor(t0 = Date.parse("2026-12-31T06:00:00Z")) { this.skew = t0; this.mono = 0; this.idb = new Map(); this.local = {}; this.session = {}; this.wins = []; this.nid = 100; this.alarms = {}; this.log = []; this.failPut = null; this.failLocal = false; this.downloads = []; this.perms = []; }
  get now() { return this.skew + this.mono; }
  win(urls, o = {}) { const id = o.id ?? this.nid++; const w = { id, focused: true, incognito: !!o.incognito, type: "normal", tabs: urls.map((u) => this.mk(u, id)) }; this.wins.push(w); return w; }
  mk(u, windowId, o = {}) { return { id: this.nid++, windowId, url: u, title: "T " + String(u).slice(0, 40), pinned: false, active: false, highlighted: false, groupId: -1, status: "complete", incognito: false, lastAccessed: this.now, ...o }; }
  boot() { // start a service worker
    const w = this; this.ev = {}; this.timers = []; this.tid = 1;
    const E = (n) => { const ls = (w.ev[n] = []); return { addListener: (f) => ls.push(f), removeListener() {}, hasListener: () => false }; };
    const area = (n) => ({ get: async (k) => { const s = w[n]; if (k == null) return cl(s); const ks = typeof k === "string" ? [k] : Array.isArray(k) ? k : Object.keys(k); return Object.fromEntries(ks.filter((x) => x in s).map((x) => [x, cl(s[x])])); },
      set: async (o) => { if (n === "local" && w.failLocal) throw new Error("QuotaExceededError disk full"); Object.assign(w[n], cl(o)); }, remove: async (k) => { for (const x of [].concat(k)) delete w[n][x]; }, onChanged: E(n + ".changed") });
    const chrome = {
      storage: { local: area("local"), session: area("session"), onChanged: E("storage.onChanged") },
      runtime: { id: "x", getManifest: () => MAN, getURL: (p) => "chrome-extension://x" + p, onInstalled: E("installed"), onStartup: E("startup"), onMessage: E("message"), onMessageExternal: E("ext"), setUninstallURL: async (u) => { w.uninstall = u; }, lastError: undefined },
      alarms: { create: async (n, o) => { w.alarms[n] = { name: n, ...o, at: o.when ?? w.now + (o.delayInMinutes ?? o.periodInMinutes) * 6e4 }; }, get: async (n) => w.alarms[n], getAll: async () => Object.values(w.alarms), clear: async (n) => delete w.alarms[n], onAlarm: E("alarm") },
      windows: { getAll: async () => cl(w.wins), getLastFocused: async () => { const x = w.wins.at(-1); if (!x) throw new Error("No last-focused window"); return cl(x); }, create: async ({ url }) => { const x = w.win([url]); return cl(x); }, onRemoved: E("winRemoved"), get: async (id) => cl(w.wins.find((x) => x.id === id)) },
      tabs: { query: async (q = {}) => cl(w.wins.flatMap((x) => x.tabs)), get: async (id) => { const t = w.wins.flatMap((x) => x.tabs).find((t) => t.id === id); if (!t) throw new Error("No tab"); return cl(t); },
        create: async (o) => { const x = o.windowId !== undefined ? w.wins.find((y) => y.id === o.windowId) : w.wins.at(-1); if (!x) throw new Error("No current window"); const t = w.mk(o.url ?? "chrome://newtab/", x.id, { pinned: !!o.pinned }); x.tabs.push(t); w.log.push(["tab.create", o.url]); return cl(t); },
        remove: async (ids) => { for (const id of [].concat(ids)) for (const x of w.wins) x.tabs = x.tabs.filter((t) => t.id !== id); w.log.push(["tab.remove", [].concat(ids)]); }, update: async () => ({}), discard: async (id) => ({ id }), group: async () => 1,
        onCreated: E("tabCreated"), onUpdated: E("tabUpdated"), onMoved: E("m"), onAttached: E("a"), onDetached: E("d"), onRemoved: E("tabRemoved"), onActivated: E("act") },
      tabGroups: { get: async (id) => ({ id, title: "G", color: "blue", collapsed: false }), query: async () => [], update: async () => ({}), onUpdated: E("g") },
      action: { setBadgeText: async (o) => { w.badge = o.text; }, setBadgeBackgroundColor: async () => {}, setTitle: async (o) => { w.title = o.title; } },
      contextMenus: { removeAll: async () => {}, create() {}, onClicked: E("cm") }, commands: { onCommand: E("cmd") }, permissions: { contains: async ({ permissions }) => permissions.every((p) => w.perms.includes(p)), remove: async () => true, onAdded: E("pa"), onRemoved: E("pr") },
      downloads: { download: async (o) => { w.downloads.push(o); return 1; } }, i18n: { getUILanguage: () => "en", getMessage: () => "" }, sidePanel: { setPanelBehavior: async () => {} },
    };
    class VD extends Date { constructor(...a) { a.length ? super(...a) : super(w.now); } static now() { return w.now; } }
    const ctx = { chrome, browser: undefined, console, Date: VD, crypto: webcrypto, TextEncoder, TextDecoder, URL, URLSearchParams, AbortSignal: { timeout: () => undefined }, structuredClone, Blob, Response, CompressionStream, DecompressionStream, atob, btoa, queueMicrotask, performance,
      fetch: async (u, o) => { w.log.push(["fetch", String(u), o?.body]); if (w.fetchFake) return w.fetchFake(String(u), o); throw new Error("offline"); }, navigator: { userAgent: "Chrome/156 Chromium/156", language: "en" },
      setTimeout: (f, ms = 0) => { const id = w.tid++; w.timers.push({ id, at: w.mono + ms, f }); return id; }, clearTimeout: (id) => { w.timers = w.timers.filter((t) => t.id !== id); }, setInterval: () => 0, clearInterval() {}, ...fakeIdb(w) };
    ctx.globalThis = ctx; ctx.self = ctx; vm.createContext(ctx); script.runInContext(ctx); return this;
  }
  async settle(n = 60) { let idle = 0; for (let i = 0; i < 4000 && idle < n; i++) { const b = this.busy; await turn(); this.mono += 1; idle = (this.busy === b && !this.pend) ? idle + 1 : 0; } }
  async adv(ms) { const end = this.mono + ms; for (;;) { const t = this.timers.filter((t) => t.at <= end).sort((a, b) => a.at - b.at)[0]; if (!t) break; this.timers = this.timers.filter((x) => x !== t); this.mono = Math.max(this.mono, t.at); t.f(); await this.settle(20); } this.mono = end; await this.settle(20); }
  fire(n, ...a) { for (const f of this.ev[n] ?? []) f(...a); }
  async msg(m) { const p = new Promise((r) => this.fire("message", m, { id: "x", url: "chrome-extension://x/options.html", origin: "chrome-extension://x" }, r)); const r = await p; await this.settle(20); return r; }
  async alarm(n = "snapshot", then = 4000) { this.fire("alarm", { name: n }); await this.settle(40); await this.adv(then); }
  rows(s = "sessions") { return [...(this.idb.get(s)?.values() ?? [])].map(cl); }
  put(s, store = "sessions") { if (!this.idb.has(store)) this.idb.set(store, new Map()); this.idb.get(store).set(s.id, cl(s)); }
}
function fakeIdb(w) {
  class ET { constructor() { this.l = {}; } addEventListener(t, f) { (this.l[t] ??= new Set()).add(f); } removeEventListener(t, f) { this.l[t]?.delete(f); } emit(t) { const e = { type: t, target: this }; this["on" + t]?.(e); for (const f of [...(this.l[t] ?? [])]) f(e); } }
  class IDBRequest extends ET {} class IDBCursor {} class IDBKeyRange {}
  w.pend = 0; w.busy = 0; let chain = Promise.resolve();
  class IDBTransaction extends ET {
    constructor(db, names, mode) { super(); this.db = db; this.mode = mode; this.objectStoreNames = names; this.q = []; w.pend++; const run = async () => {
        const undo = mode === "readwrite" ? new Map(names.map((n) => [n, new Map(w.idb.get(n))])) : null;
        let idle = 0; while (idle < 3 && !this.ab) { const r = this.q.shift(); if (!r) { idle++; await turn(); continue; } idle = 0; try { r.req.result = r.op(); r.req.readyState = "done"; r.req.emit("success"); } catch (e) { r.req.error = e; r.req.emit("error"); this.error = e; this.ab = true; } await turn(); }
        w.pend--; w.busy++; if (this.ab) { if (undo) for (const [n, m] of undo) w.idb.set(n, m); this.emit(this.error ? "error" : "abort"); } else this.emit("complete"); };
      chain = chain.then(run, run); }
    objectStore(n) { return new IDBObjectStore(this, n); } abort() { this.ab = true; }
  }
  const req = (tx, op) => { const r = new IDBRequest(); r.transaction = tx; tx.q.push({ req: r, op }); return r; };
  class IDBObjectStore { constructor(tx, n) { this.transaction = tx; this.name = n; this.m = () => w.idb.get(n); }
    get(k) { return req(this.transaction, () => cl(this.m().get(k))); } getAll() { return req(this.transaction, () => [...this.m().values()].map(cl)); } count() { return req(this.transaction, () => this.m().size); }
    put(v) { const c = cl(v); return req(this.transaction, () => { if (w.failPut?.(this.name, c)) { const e = new Error("disk full"); e.name = "QuotaExceededError"; throw e; } this.m().set(c.id, c); return c.id; }); } delete(k) { return req(this.transaction, () => { this.m().delete(k); }); } clear() { return req(this.transaction, () => { this.m().clear(); }); }
    index(n) { return new IDBIndex(this, n); } createIndex() {} }
  class IDBIndex { constructor(s, n) { this.objectStore = s; this.n = n; } getAll() { return req(this.objectStore.transaction, () => [...this.objectStore.m().values()].sort((a, b) => a[this.n] - b[this.n]).map(cl)); } }
  class IDBDatabase extends ET { transaction(n, mode = "readonly") { return new IDBTransaction(this, [].concat(n), mode); } get objectStoreNames() { return { contains: (n) => w.idb.has(n) }; } createObjectStore(n) { w.idb.set(n, new Map()); return { createIndex() {} }; } close() {} }
  return { IDBRequest, IDBCursor, IDBKeyRange, IDBTransaction, IDBObjectStore, IDBIndex, IDBDatabase, indexedDB: { open(n, v) { const r = new IDBRequest(); setImmediate(() => { const db = new IDBDatabase(); r.result = db; r.transaction = { addEventListener() {}, db, objectStoreNames: [], mode: "versionchange" }; for (const s of ["sessions", "trash"]) if (!w.idb.has(s)) w.idb.set(s, new Map()); w.busy++; r.emit("success"); }); return r; } } };
}
export const D = 864e5, H = 36e5, M = 6e4;
export const S = (id, createdAt, o = {}) => ({ id, name: id, createdAt, kind: "auto", windows: [{ tabs: (o.urls ?? [`https://${id}.test/`, `https://${id}.test/b`]).map((url) => ({ url, title: url, groupKey: null })), groups: [] }], ...Object.fromEntries(Object.entries(o).filter(([k]) => k !== "urls")) });
