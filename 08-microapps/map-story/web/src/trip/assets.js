// Where the maker gets its map: satellite tiles, road tiles, place files and flags. The page names the two folders in <meta>
// tags, so the big satellite files can live on another host without touching code.
import { decodeFlag } from "./flags.js";

const RETRY = [400, 1500];
async function get(url, { signal, fetchImpl = fetch, timeoutMs = 20000 } = {}) {
  for (let i = 0; ; i++) {
    const ac = new AbortController(),
      timer = setTimeout(() => ac.abort(), timeoutMs),
      stop = () => ac.abort();
    if (signal) signal.addEventListener("abort", stop, { once: true });
    try {
      const r = await fetchImpl(url, { signal: ac.signal, credentials: "omit" });
      if (r.status === 404 || r.status === 403) return null; // not published: open sea, or past the finest zoom
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      return r;
    } catch (e) {
      if ((signal && signal.aborted) || i >= RETRY.length) throw e;
      await new Promise((ok) => setTimeout(ok, RETRY[i] * (0.7 + Math.random() * 0.6)));
    } finally {
      clearTimeout(timer);
      if (signal) signal.removeEventListener("abort", stop);
    }
  }
}
// Files on disk are gzipped; a server may or may not say so, so look at the first bytes.
export async function unzip(buf) {
  const b = new Uint8Array(buf);
  if (b[0] !== 31 || b[1] !== 139) return b;
  return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
}
export function createAssets({ data, sat, fetchImpl } = {}) {
  const o = { fetchImpl };
  return {
    road: async (path) => {
      const r = await get(`${data}/roads/${path}.bin`, o);
      return r && unzip(await r.arrayBuffer());
    },
    json: async (path) => {
      const r = await get(`${data}/${path}`, o);
      return r && JSON.parse(new TextDecoder().decode(await unzip(await r.arrayBuffer())));
    },
    bytes: async (url) => {
      const r = await get(url, { ...o, timeoutMs: 60000 });
      return r && r.arrayBuffer();
    },
    tile: async (z, x, y) => {
      const r = await get(`${sat}/${z}/${x}/${y}.webp`, o);
      return r && createImageBitmap(await r.blob());
    },
    flag: (cc) =>
      decodeFlag(cc, async () => {
        const r = await get(`${data}/flags/${cc.toLowerCase()}.svg`, o);
        return r && r.text();
      }),
  };
}
