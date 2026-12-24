// Downloads the meaning-search model once: each file from the pinned commit, checked against its SHA-256, then kept in
// this extension's Cache API. A file already kept is never downloaded again; a file that fails the check is thrown away.
// Only model files are requested; no chat, query or identifier is sent (the trust log records each request).
import { netFetch } from "./net";
import { CACHE_NAME, fileUrl, LOCAL_HOST, localUrl, MODEL_BYTES, MODEL_FILES, MODEL_REVISION, type ModelFile } from "./semantic";

export const hex = (b: ArrayBuffer) => [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
export async function sha256(bytes: Uint8Array): Promise<string> { return hex(await crypto.subtle.digest("SHA-256", bytes as BufferSource)); }

/** True once every file is kept and checked. */
export async function modelReady(): Promise<boolean> {
  const cache = await caches.open(CACHE_NAME);
  for (const f of MODEL_FILES) if (!(await cache.match(localUrl(f.path)))) return false;
  return true;
}

/** Reads a response body with progress; refuses anything larger than expected. */
async function readAll(r: Response, f: ModelFile, onBytes: (n: number) => void, signal: AbortSignal): Promise<Uint8Array> {
  const out = new Uint8Array(f.size);
  let at = 0;
  const reader = r.body?.getReader();
  if (!reader) { const b = new Uint8Array(await r.arrayBuffer()); if (b.length !== f.size) throw new Error("size-mismatch"); onBytes(b.length); return b; }
  for (;;) {
    if (signal.aborted) { await reader.cancel().catch(() => {}); throw new Error("cancelled"); }
    const { done, value } = await reader.read();
    if (done) break;
    if (at + value.length > f.size) { await reader.cancel().catch(() => {}); throw new Error("size-mismatch"); }
    out.set(value, at);
    at += value.length;
    onBytes(value.length);
  }
  if (at !== f.size) throw new Error("size-mismatch");
  return out;
}

/** Fetches whatever is missing. `progress(done, total)` counts bytes across all files, already-kept files included. */
export async function downloadModel(progress: (done: number, total: number) => void, signal: AbortSignal, fetcher: typeof netFetch = netFetch) {
  const cache = await caches.open(CACHE_NAME);
  let done = 0;
  for (const f of MODEL_FILES) {
    if (await cache.match(localUrl(f.path))) { done += f.size; progress(done, MODEL_BYTES); continue; }
    if (signal.aborted) throw new Error("cancelled");
    const r = await fetcher(fileUrl(f.path), { purpose: "Download the meaning-search model once (no chats are sent)", signal, credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" })
      .catch((e: Error) => { if (e.name === "AbortError") throw e; throw new Error(`${e.message} (${f.path})`); });
    if (!r.ok) throw new Error(`download-${r.status}`);
    const bytes = await readAll(r, f, (n) => { done += n; progress(done, MODEL_BYTES); }, signal);
    if ((await sha256(bytes)) !== f.sha256) throw new Error(`checksum-${f.path}`);
    await cache.put(localUrl(f.path), new Response(bytes as BodyInit, { headers: { "content-type": "application/octet-stream", "content-length": String(f.size) } }));
  }
}

export async function deleteModel() { await caches.delete(CACHE_NAME); }

/** For transformers.js (env.customCache): serves only the kept, checked files; anything else is a miss. */
export const modelCache = {
  async match(req: string | Request) {
    let url = typeof req === "string" ? req : req.url;
    // The library asks some files under "main" (e.g. config.json) even when given a revision; only the pinned,
    // checked files are kept, so any revision of the made-up host maps to them.
    if (url.startsWith(LOCAL_HOST)) url = url.replace(/\/resolve\/[^/]+\//, `/resolve/${MODEL_REVISION}/`);
    return (await caches.open(CACHE_NAME)).match(url);
  },
  async put() {},
};
