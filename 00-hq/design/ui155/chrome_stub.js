/* Opens an extension page in a plain browser: an empty, working stand-in for the Chrome calls our two extensions make. */
(() => {
  const store = {}, ev = { addListener() {}, removeListener() {}, hasListener: () => false };
  const area = { get: async (k) => { if (k == null) return { ...store }; const o = {}; for (const x of Array.isArray(k) ? k : typeof k === "string" ? [k] : Object.keys(k)) if (x in store) o[x] = store[x]; else if (k && typeof k === "object" && !Array.isArray(k)) o[x] = k[x]; return o; },
    set: async (o) => Object.assign(store, o), remove: async (k) => [].concat(k).forEach((x) => delete store[x]), clear: async () => Object.keys(store).forEach((k) => delete store[k]), getBytesInUse: async () => 0, onChanged: ev };
  const any = () => new Proxy(function () {}, { get: (_, k) => (k === "then" ? undefined : /^on[A-Z]/.test(String(k)) ? ev : any()), apply: async () => [] });
  const base = { storage: { local: area, sync: area, session: area, onChanged: ev }, runtime: { id: "preview", getURL: (p) => "/" + String(p).replace(/^\//, ""), getManifest: () => ({ version: "0.0.0", name: "Preview" }), sendMessage: async () => undefined, onMessage: ev, onConnect: ev, connect: () => ({ onMessage: ev, onDisconnect: ev, postMessage() {}, disconnect() {} }), getPlatformInfo: async () => ({ os: "win" }) },
    i18n: { getMessage: (k) => "", getUILanguage: () => "en" }, tabs: { query: async () => [], onUpdated: ev, onRemoved: ev, onCreated: ev, onActivated: ev, create: async () => ({}), getCurrent: async () => ({ id: 1, windowId: 1 }) }, windows: { getCurrent: async () => ({ id: 1, tabs: [] }), getAll: async () => [] } };
  window.chrome = new Proxy(base, { get: (t, k) => (k in t ? t[k] : any()) }); window.browser = window.chrome;
})();
