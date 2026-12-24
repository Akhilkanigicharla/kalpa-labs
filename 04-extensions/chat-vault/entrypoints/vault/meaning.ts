// Meaning search from the vault's side: starts the meaning-search document (entrypoints/meaning) when the feature is on,
// asks it to download, learn and answer queries, and passes its progress to the screen. Free for everyone; off until
// the person turns it on.
import { browser } from "wxt/browser";
import * as db from "../../lib/db";
import { messageChunks, parseChunkId } from "../../lib/chunk";
import type { Chat } from "../../lib/model";
import { downloadModel } from "../../lib/model-files";
import type { MeaningRequest, MeaningStatus, QueryResult } from "../../lib/semantic";

const ON = "meaning.on";
const DOC = "/meaning.html";
let status: MeaningStatus = { phase: "off", done: 0, total: 0 };
const listeners = new Set<(s: MeaningStatus) => void>();
export const currentStatus = () => status;
/** Calls `fn` with every progress update; returns a function that stops it. */
export function onStatus(fn: (s: MeaningStatus) => void) { listeners.add(fn); return () => listeners.delete(fn); }
const publish = (s: MeaningStatus) => { status = s; for (const fn of listeners) fn(s); };
browser.runtime.onMessage.addListener((m: { type?: string; status?: MeaningStatus }) => {
  if (m?.type === "meaning:progress" && m.status) publish(m.status);
  return undefined;
});

let creating: Promise<void> | null = null;
async function ensureDoc() {
  const url = browser.runtime.getURL(DOC);
  const open = await browser.runtime.getContexts?.({ contextTypes: ["OFFSCREEN_DOCUMENT" as never], documentUrls: [url] }).catch(() => []);
  if (open?.length) return;
  creating ??= browser.offscreen.createDocument({
    url, reasons: ["WORKERS" as never],
    justification: "Runs the on-device meaning-search model in a web worker, once for all vault tabs, so it can learn saved chats in the background. Nothing is sent anywhere.",
  }).catch((e: Error) => { if (!/single offscreen|already/i.test(e.message)) throw e; }).finally(() => { creating = null; });
  await creating;
}
async function send<T>(req: MeaningRequest): Promise<T> {
  await ensureDoc();
  for (let tries = 0; ; tries++) {
    try {
      const r = (await browser.runtime.sendMessage(req)) as T & { error?: string };
      if (r && typeof r === "object" && "error" in r && r.error) throw new Error(r.error);
      return r;
    } catch (e) {
      if (tries >= 10 || !/Receiving end|Could not establish/i.test((e as Error).message)) throw e;
      await new Promise((res) => setTimeout(res, 100));   // the document is still starting
    }
  }
}

/** Old (Pro-era) meaning data: a smaller English-only model and its vectors in the vault database. Removed once. */
async function dropOldData() {
  if ((await db.kvGet<boolean>("semantic.on")) === undefined) return;
  const d = await db.db();
  await d.clear("vectors").catch(() => {});
  for (const f of ["config.json", "tokenizer.json", "tokenizer_config.json", "onnx/model_quantized.onnx"]) await d.delete("kv", `semantic.file.${f}`).catch(() => {});
  await d.delete("kv", "semantic.on").catch(() => {});
}

/** True once the person has turned meaning search on (the model may still be downloading). */
export const isOn = async () => (await db.kvGet<boolean>(ON)) === true;

/** Current state from the meaning-search document (starts it if the feature is on). */
export async function refresh(): Promise<MeaningStatus> {
  if (!(await isOn())) { publish({ phase: "off", done: 0, total: 0 }); return status; }
  publish(await send<MeaningStatus>({ type: "meaning:status" }));
  return status;
}

/** Starts the one-time download; resolves when it has finished (or failed, or was cancelled). */
export async function turnOn(progress?: (text: string) => void): Promise<void> {
  await dropOldData();
  await db.kvSet(ON, true);
  const stop = onStatus((s) => progress?.(s.phase === "downloading" && s.total ? `Downloading the meaning model: ${Math.floor((s.done / s.total) * 100)}%` : s.phase === "learning" ? `Learning your chats: ${s.done} of ${s.total} passages` : ""));
  try {
    // The download runs here, in the page the person clicked in: in real Chrome the offscreen document's request to
    // Hugging Face failed ("Failed to fetch") while the same request from this page works. The checked files go to the
    // extension's shared cache, where the meaning document reads them.
    pageDl = new AbortController();
    publish({ phase: "downloading", done: 0, total: 0 });
    try { await downloadModel((done, total) => publish({ phase: "downloading", done, total }), pageDl.signal); }
    catch (e) {
      const cancelled = (e as Error).message === "cancelled" || (e as Error).name === "AbortError";
      publish(cancelled ? { phase: "off", done: 0, total: 0 } : { phase: "error", done: 0, total: 0, error: (e as Error).message });
      throw cancelled ? new Error("cancelled") : e;
    } finally { pageDl = null; }
    const s = await send<MeaningStatus>({ type: "meaning:learn" });
    publish(s.phase === "learning" ? s : { ...s, phase: "ready", error: undefined });
  } catch (e) { if (status.phase !== "ready" && status.phase !== "learning") await db.kvSet(ON, false); throw e; }
  finally { stop(); }
}
let pageDl: AbortController | null = null;
export async function cancelDownload() { pageDl?.abort(); await send({ type: "meaning:cancel" }).catch(() => {}); await db.kvSet(ON, false); }
export async function turnOff() {
  await dropOldData();
  await db.kvSet(ON, false);
  await send({ type: "meaning:off" }).catch(() => {});
  publish({ phase: "off", done: 0, total: 0 });
}

/** Asks the document to learn new and changed chats; resolves when it is done. */
export async function learn(progress?: (done: number, total: number) => void): Promise<void> {
  if (!(await isOn())) return;
  const stop = onStatus((s) => { if (s.phase === "learning") progress?.(s.done, s.total); });
  try {
    publish(await send<MeaningStatus>({ type: "meaning:learn" }));
    if (status.phase !== "learning") return;
    await new Promise<void>((res) => { const un = onStatus((s) => { if (s.phase !== "learning") { un(); res(); } }); });
  } finally { stop(); }
}

/** The passages closest in meaning to the query, or null when meaning search is off or not ready. */
export async function meaningQuery(text: string, k = 100): Promise<{ id: string; s: number }[] | null> {
  if (!text.trim() || !(await isOn()) || (status.phase !== "ready" && status.phase !== "learning")) return null;
  const r = await send<QueryResult>({ type: "meaning:query", text, k });
  return r.ids.map((id, n) => ({ id, s: r.scores[n]! }));
}

/** The text of one passage (for the result line of a meaning match), without the chat title put in front of it. */
export function passageText(chat: (id: string) => Chat | undefined, id: string): string | undefined {
  const { chatId, i, k } = parseChunkId(id);
  const c = chat(chatId);
  const t = c ? messageChunks(c, i)[k]?.text : undefined;
  return t?.slice(t.indexOf("\n") + 1);
}
