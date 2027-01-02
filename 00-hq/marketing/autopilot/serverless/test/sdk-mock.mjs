// In-memory stand-in for the platform SDK, for offline tests only (never deployed: it is outside tgcloud/).
export class BotApiError extends Error {
  constructor(code, description) { super(description); this.code = code; this.description = description; }
}
export class EndpointError extends Error {
  constructor(description, parameters = {}) { super(description); this.description = description; this.parameters = parameters; }
}
export const calls = [];
export const store = new Map();
export const failNext = { method: null, code: 400 };
let mid = 500;
export const api = new Proxy({}, {
  get: (_, method) => async (params) => {
    calls.push([method, params]);
    if (failNext.method === method) { failNext.method = null; throw new BotApiError(failNext.code, 'Bad Request'); }
    return method === 'sendMessage' ? { message_id: ++mid, chat: { id: params.chat_id } } : true;
  },
});
const ok = (k) => { if (typeof k !== 'string' || !/^[A-Za-z0-9_\-.:/]{1,128}$/.test(k)) throw new Error(`bad key ${k}`); };
const clone = (v) => JSON.parse(JSON.stringify(v));
export const kv = {
  async get(k) { ok(k); return store.has(k) ? clone(store.get(k)) : null; },
  async set(k, v) { ok(k); store.set(k, clone(v)); return true; },
  async add(k, v) { ok(k); if (store.has(k)) return false; store.set(k, clone(v)); return true; },
  async delete(k) { ok(k); return store.delete(k); },
  async entries({ prefix = '', limit = 100, cursor } = {}) {
    const keys = [...store.keys()].filter((k) => k.startsWith(prefix)).sort();
    const start = cursor ? Number(cursor) : 0;
    const page = keys.slice(start, start + limit);
    return { entries: page.map((k) => [k, clone(store.get(k))]), cursor: start + limit < keys.length ? String(start + limit) : null };
  },
};
export function reset() { calls.length = 0; store.clear(); failNext.method = null; }
