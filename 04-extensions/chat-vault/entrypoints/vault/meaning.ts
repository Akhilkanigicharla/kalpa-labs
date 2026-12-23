// Meaning search in the vault (feature 10): turning it on, learning the chats in the background, and blending
// meaning matches into search results.
import * as db from "../../lib/db";
import { netFetch } from "../../lib/net";
import type { Hit } from "../../lib/search";
import { embedAll, MODEL_FILES, modelUrl, nearest, rrf, todo, vecId } from "../../lib/semantic";
import { chats, isPro } from "./state";

export const isOn = async () => (await db.kvGet<boolean>("semantic.on")) === true && isPro();
let worker: Worker | null = null;
let seq = 0;
const waiting = new Map<number, (r: { vecs?: Float32Array[]; error?: string }) => void>();
function w() {
  if (!worker) {
    worker = new Worker(new URL("../../lib/embed-worker.ts", import.meta.url), { type: "module" });
    worker.onmessage = (e) => { const r = waiting.get(e.data.id); waiting.delete(e.data.id); r?.(e.data); };
  }
  return worker;
}
export async function embed(texts: string[]): Promise<Float32Array[]> {
  const id = ++seq;
  const r = await new Promise<{ vecs?: Float32Array[]; error?: string }>((res) => { waiting.set(id, res); w().postMessage({ id, texts }); });
  if (r.error || !r.vecs) throw new Error(r.error ?? "embed-failed");
  return r.vecs;
}

/** Downloads the model once (about 23 MB, from Hugging Face), after asking Chrome for that one site. */
export async function turnOn(progress: (t: string) => void) {
  const ok = await browser.permissions.request({ origins: ["https://huggingface.co/*", "https://*.hf.co/*"] });
  if (!ok) throw new Error("not-allowed");
  for (const [n, f] of MODEL_FILES.entries()) {
    progress(`Downloading the meaning model (${n + 1} of ${MODEL_FILES.length})…`);
    const r = await netFetch(modelUrl(f), { purpose: "Download the meaning-search model once (no chats are sent)" });
    if (!r.ok) throw new Error(`download-${r.status}`);
    await db.kvSet(`semantic.file.${f}`, await r.blob());
  }
  await db.kvSet("semantic.on", true);
}
export async function turnOff() {
  await db.kvSet("semantic.on", false);
  const d = await db.db();
  await d.clear("vectors");
  for (const f of MODEL_FILES) await d.delete("kv", `semantic.file.${f}`);
  vecCache = null;
}

let vecCache: { id: string; v: Float32Array }[] | null = null;
let learning = false;
/** Learns the chats not learned yet, in the background. */
export async function learn(progress?: (done: number, total: number) => void) {
  if (learning || !(await isOn())) return;
  learning = true;
  try {
    const d = await db.db();
    const have = new Set((await d.getAllKeys("vectors")) as string[]);
    const items = todo(chats, have);
    if (!items.length) return;
    await embedAll(items, embed, async (rows) => { const tx = d.transaction("vectors", "readwrite"); for (const r of rows) await tx.store.put(r); await tx.done; }, { progress: (n) => progress?.(n, items.length) });
    vecCache = null;
  } finally { learning = false; }
}

/** BM25 hits blended with meaning matches (reciprocal rank fusion). */
export async function meaningHits(query: string, words: Hit[], allowed: (c: (typeof chats)[number]) => boolean): Promise<Hit[]> {
  if (!query.trim()) return words;
  vecCache ??= (await (await db.db()).getAll("vectors")).map((r) => ({ id: r.id, v: r.v }));
  const [q] = await embed([query]);
  const near = nearest(q!, vecCache, 150);
  const byId = new Map(words.map((h) => [vecId(h.chat.id, h.chat.messages[h.i]?.key ?? ""), h]));
  const fused = rrf([words.map((h) => vecId(h.chat.id, h.chat.messages[h.i]?.key ?? "")), near.map((x) => x.id)]);
  const out: Hit[] = [];
  for (const { id, score } of fused) {
    const known = byId.get(id);
    if (known) { out.push({ ...known, score }); continue; }
    const [chatId, key] = id.split("|");
    const c = chats.find((x) => x.id === chatId);
    if (!c || !allowed(c)) continue;
    const i = c.messages.findIndex((m) => m.key === key);
    if (i < 0) continue;
    const m = c.messages[i]!;
    const prompt = m.role === "user" ? m.text : (c.messages[i - 1]?.role === "user" ? c.messages[i - 1]!.text : "");
    const answer = m.role === "assistant" ? m.text : (c.messages[i + 1]?.text ?? "");
    out.push({ chat: c, i, score, prompt, answer, terms: [] });
  }
  return out;
}
