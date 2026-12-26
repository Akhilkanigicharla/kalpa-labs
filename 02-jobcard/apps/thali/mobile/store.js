// Phone storage for the store app: AsyncStorage (async) behind the web app's makeStore (sync).
// We read the saved diary once at start, then keep a copy in memory and write through on every save.
import AsyncStorage from '@react-native-async-storage/async-storage';
import { makeStore } from '../src/storage.js';

export const KEY = 'kalpa-thali-v1';

export async function openStore(storage = AsyncStorage) {
  const cache = new Map();
  let ok = true;
  try { const raw = await storage.getItem(KEY); if (raw != null) cache.set(KEY, raw); } catch { ok = false; }
  const backend = {
    getItem: (k) => (cache.has(k) ? cache.get(k) : null),
    setItem: (k, v) => { cache.set(k, v); storage.setItem(k, v).catch(() => { ok = false; }); },
    removeItem: (k) => { cache.delete(k); storage.removeItem(k).catch(() => { ok = false; }); },
  };
  const store = makeStore(backend);
  return { store, get persistent() { return ok; } };
}
