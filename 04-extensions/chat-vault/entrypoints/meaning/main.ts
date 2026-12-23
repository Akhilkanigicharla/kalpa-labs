// The meaning-search document (chrome.offscreen, reason WORKERS): one copy of the model for every vault tab, kept in a
// web worker. It downloads the model when the person turns the feature on, learns the chats in the background (a few
// passages at a time, resuming after a restart), and answers the vault's meaning queries. It reads the vault from this
// browser's own IndexedDB and sends nothing anywhere; the only network use is the one-time model download.
import { browser } from "wxt/browser";
import * as vault from "../../lib/db";
import { MeaningIndex } from "../../lib/indexer";
import { deleteModel, downloadModel, modelReady } from "../../lib/model-files";
import { type MeaningRequest, type MeaningStatus, MODEL_TAG, type QueryResult } from "../../lib/semantic";
import * as store from "../../lib/vecstore";

// ---------- the model, in a worker
let worker: Worker | null = null;
let seq = 0;
const waiting = new Map<number, (r: { vecs?: Float32Array[]; error?: string }) => void>();
function w() {
  if (!worker) {
    worker = new Worker(new URL("../../lib/embed-worker.ts", import.meta.url), { type: "module" });
    worker.onmessage = (e) => { const r = waiting.get(e.data.id); waiting.delete(e.data.id); r?.(e.data); };
    worker.onerror = () => { for (const r of waiting.values()) r({ error: "worker-failed" }); waiting.clear(); worker = null; };
  }
  return worker;
}
// The model takes a few hundred MB of memory: let it go after 5 idle minutes (it reloads from the cache in seconds).
let idle = 0;
const rest = () => { clearTimeout(idle); idle = window.setTimeout(() => { if (!waiting.size && !learning) { worker?.terminate(); worker = null; } }, 5 * 60e3); };
async function embed(texts: string[]): Promise<Float32Array[]> {
  rest();
  const id = ++seq;
  const r = await new Promise<{ vecs?: Float32Array[]; error?: string }>((res) => { waiting.set(id, res); w().postMessage({ id, texts }); });
  if (r.error || !r.vecs) throw new Error(r.error ?? "embed-failed");
  return r.vecs;
}
const index = new MeaningIndex(embed, MODEL_TAG);
/** Reads the chats, then lets go of the vault database, so an upgrade of it in a vault tab is never held up by this page. */
async function readChats() {
  try { return await vault.allChats(); } finally { await vault.db().then((d) => d.close()).catch(() => {}); vault._reset(); }
}

// ---------- status, shared with every vault tab
let status: MeaningStatus = { phase: "off", done: 0, total: 0 };
let lastSent = 0;
function set(s: Partial<MeaningStatus>, force = false) {
  status = { ...status, ...s };
  const now = Date.now();
  if (!force && now - lastSent < 250) return;   // progress at most 4 times a second
  lastSent = now;
  void browser.runtime.sendMessage({ type: "meaning:progress", status }).catch(() => {});
}
const withCounts = async (): Promise<MeaningStatus> => ({ ...status, ...(await store.counts()) });

// ---------- download
let dl: AbortController | null = null;
async function download() {
  if (dl || status.phase === "ready" || status.phase === "learning") return;
  dl = new AbortController();
  set({ phase: "downloading", done: 0, total: 0, error: undefined }, true);
  try {
    await downloadModel((done, total) => set({ done, total }), dl.signal).finally(() => { void vault.db().then((d) => d.close()).catch(() => {}); vault._reset(); });
    set({ phase: "ready", done: 0, total: 0 }, true);
    void learn();
  } catch (e) {
    const msg = (e as Error).message;
    set(msg === "cancelled" || (e as Error).name === "AbortError" ? { phase: "off", done: 0, total: 0 } : { phase: "error", error: msg }, true);
  } finally { dl = null; }
}

// ---------- learning, in the background
let learning: Promise<void> | null = null;
let again = false;
let stopLearning = false;
function learn(): Promise<void> {
  if (learning) { again = true; return learning; }
  learning = (async () => {
    if (!(await modelReady())) return;
    do {
      again = false;
      stopLearning = false;
      try {
        await index.learn(await readChats(), (done, total) => { if (total) set({ phase: "learning", done, total }, done === 0 || done === total); }, () => stopLearning);
        set({ phase: "ready", done: 0, total: 0, error: undefined }, true);
      } catch (e) { set({ phase: "error", error: (e as Error).message }, true); again = false; }
    } while (again);
  })().finally(() => { learning = null; });
  return learning;
}

async function query(text: string, k: number): Promise<QueryResult> {
  const t0 = performance.now();
  const r = await index.query(text, k);
  return { ids: r.map((x) => x.id), scores: r.map((x) => x.s), ms: Math.round(performance.now() - t0) };
}

async function off() {
  dl?.abort();
  stopLearning = true;
  await learning?.catch(() => {});
  await store.clearAll();
  await deleteModel();
  index.reset();
  worker?.terminate();
  worker = null;
  set({ phase: "off", done: 0, total: 0, error: undefined }, true);
}

browser.runtime.onMessage.addListener((m: MeaningRequest, sender, reply) => {
  if (sender.id !== browser.runtime.id || typeof m?.type !== "string" || !m.type.startsWith("meaning:") || m.type === ("meaning:progress" as string)) return false;
  const answer = async (): Promise<unknown> => {
    switch (m.type) {
      case "meaning:status": return withCounts();
      case "meaning:download": void download(); return withCounts();
      case "meaning:cancel": dl?.abort(); return { ok: true };
      case "meaning:learn": void learn(); return withCounts();
      case "meaning:query": return query(String(m.text ?? "").slice(0, 2000), Math.min(200, Math.max(1, m.k ?? 100)));
      case "meaning:off": await off(); return { ok: true };
    }
  };
  answer().then(reply, (e) => reply({ error: String((e as Error)?.message ?? e) }));
  return true;
});

void (async () => {
  set({ phase: (await modelReady()) ? "ready" : "off" }, true);
  if (status.phase === "ready") void learn();
})();
