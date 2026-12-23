// Meaning search building blocks: passages, int8 vectors, rank fusion, the pinned model files and the background learner.
import "fake-indexeddb/auto";
import { readFileSync } from "node:fs";
import { beforeEach, describe, expect, it } from "vitest";
import { chunkText, messageChunks, parseChunkId, plan } from "../lib/chunk";
import { MeaningIndex } from "../lib/indexer";
import { type Chat, makeMsg } from "../lib/model";
import { downloadModel, sha256 } from "../lib/model-files";
import { dequantize, quantize, topK, toMatrix } from "../lib/quant";
import { MODEL_FILES, rrf } from "../lib/semantic";
import * as store from "../lib/vecstore";

const chat = (id: string, texts: string[], extra: Partial<Chat> = {}): Chat => ({ id, site: "claude", siteChatId: id, title: `T${id}`, url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page", folderId: null, tags: [], pinned: false, messages: texts.map((t, i) => makeMsg(i % 2 ? "assistant" : "user", t)), ...extra });
const words = (n: number) => Array.from({ length: n }, (_, i) => `word${i}`).join(" ");
const rand = (dim: number, seed: number) => { let x = seed; const v = new Float32Array(dim); for (let i = 0; i < dim; i++) { x = (x * 1103515245 + 12345) % 2 ** 31; v[i] = x / 2 ** 30 - 1; } const n = Math.hypot(...v); return v.map((a) => a / n); };
const cos = (a: Float32Array, b: Float32Array) => a.reduce((s, x, i) => s + x * b[i]!, 0);

describe("passages", () => {
  it("keeps a short message whole and cuts a long one into ~500-character passages that overlap and never split a word", () => {
    expect(chunkText("  **Hello** world  ")).toEqual(["Hello world"]);
    const text = words(400);   // ~3,300 characters
    const parts = chunkText(text);
    expect(parts.length).toBeGreaterThan(6);
    for (const p of parts) { expect(p.length).toBeLessThanOrEqual(500); expect(p).toMatch(/^word\d+( word\d+)*$/); }
    for (let n = 1; n < parts.length; n++) {   // each passage starts inside the one before it: ~75 characters of overlap
      const prev = parts[n - 1]!, cur = parts[n]!;
      const first = cur.split(" ")[0]!;
      expect(prev.split(" ")).toContain(first);
      expect(prev.length - prev.lastIndexOf(first)).toBeGreaterThan(40);
    }
    expect(new Set(parts.join(" ").split(" "))).toEqual(new Set(text.split(" ")));   // nothing lost
  });
  it("puts the chat title in front of each passage and gives each an id that reads back", () => {
    const c = chat("claude:x|y", ["How long should sourdough proof?", "Four to six hours."]);
    const [p] = messageChunks(c, 1);
    expect(p!.text).toBe("Tclaude:x|y\nFour to six hours.");
    expect(parseChunkId(p!.id)).toEqual({ chatId: "claude:x|y", i: 1, k: 0 });
  });
  it("re-learns only new or changed messages, forgets deleted and locked chats", () => {
    const a = chat("a", ["q1", "a1"]), b = chat("b", ["q2", "a2"]);
    const first = plan([a, b], new Map(), "m");
    expect(first.add.map((x) => x.id)).toEqual(["a|0|0", "a|1|0", "b|0|0", "b|1|0"]);
    const learned = new Map(first.state.map((s) => [s.chatId, s]));
    const a2 = chat("a", ["q1", "a1 changed", "q3"]);
    const next = plan([a2, { ...b, sealed: "x", messages: [] }], learned, "m");
    expect(next.add.map((x) => x.id)).toEqual(["a|1|0", "a|2|0"]);
    expect(next.drop).toEqual([{ chatId: "a", i: 1 }]);
    expect(next.gone).toEqual(["b"]);
    expect(plan([a2], new Map([["a", { chatId: "a", keys: a2.messages.map((m) => m.key), model: "old" }]]), "m").add).toHaveLength(3);   // new model: all again
  });
});

describe("int8 vectors", () => {
  it("round-trips with cosine kept within 0.01", () => {
    for (let s = 1; s < 20; s++) {
      const v = rand(384, s), w = rand(384, s + 100);
      const back = dequantize(quantize(v));
      expect(Math.abs(cos(back, w) - cos(v, w))).toBeLessThan(0.01);
      expect(cos(back, v)).toBeGreaterThan(0.999);
    }
  });
  it("brute-force top-k agrees with exact float ranking", () => {
    const rows = Array.from({ length: 500 }, (_, n) => ({ id: `r${n}`, ...quantize(rand(384, n + 1)) }));
    const q = rand(384, 7777);
    const exact = rows.map((r, n) => ({ id: r.id, s: cos(rand(384, n + 1), q) })).sort((a, b) => b.s - a.s).slice(0, 10).map((x) => x.id);
    const got = topK(toMatrix(rows), q, 10, -1).map((x) => x.id);
    expect(got.slice(0, 5)).toEqual(exact.slice(0, 5));
    expect(new Set(got).size).toBe(10);
  });
});

describe("rank fusion", () => {
  it("adds 1/(60+rank) from each list", () => {
    const r = rrf([["a", "b", "c"], ["c", "a"]]);
    expect(r.map((x) => x.id)).toEqual(["a", "c", "b"]);
    expect(r[0]!.score).toBeCloseTo(1 / 61 + 1 / 62, 10);
  });
});

describe("model files", () => {
  it("pins SHA-256 values that match the real files", async () => {
    expect(await sha256(new TextEncoder().encode("abc"))).toBe("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");
    for (const name of ["config.json", "tokenizer_config.json"]) {
      const bytes = new Uint8Array(readFileSync(new URL(`./fixtures/model/${name}`, import.meta.url)));
      const f = MODEL_FILES.find((x) => x.path === name)!;
      expect(bytes.length).toBe(f.size);
      expect(await sha256(bytes)).toBe(f.sha256);
    }
  });
  it("keeps only checked files and refuses a file that is not the published one", async () => {
    const kept = new Map<string, Response>();
    (globalThis as { caches?: unknown }).caches = { open: async () => ({ match: async (u: string) => kept.get(u), put: async (u: string, r: Response) => { kept.set(u, r); } }), delete: async () => true };
    const good = (n: string) => new Response(readFileSync(new URL(`./fixtures/model/${n}`, import.meta.url)));
    const fetcher = async (url: string) => (url.endsWith("/config.json") ? good("config.json") : url.endsWith("tokenizer_config.json") ? new Response(new Uint8Array(12860)) : new Response("x"));
    await expect(downloadModel(() => {}, new AbortController().signal, fetcher as never)).rejects.toThrow("checksum-tokenizer_config.json");
    expect(kept.size).toBe(1);   // config.json passed its check; the wrong file was not kept
    let calls = 0;
    await expect(downloadModel(() => {}, new AbortController().signal, (async (u: string) => { calls++; return fetcher(u); }) as never)).rejects.toThrow();
    expect(calls).toBe(1);   // config.json is never downloaded again
  });
});

describe("background learning", () => {
  beforeEach(async () => {
    store._resetVdb();
    await new Promise((r) => { const q = indexedDB.deleteDatabase(store.MEANING_DB); q.onsuccess = q.onerror = q.onblocked = r; });
  });
  const fake = (log: string[]) => async (texts: string[]) => texts.map((t) => { log.push(t); return rand(384, [...t].reduce((s, ch) => s + ch.charCodeAt(0), 0)); });
  it("learns in batches, resumes after a stop, and only re-learns what changed", async () => {
    const log: string[] = [];
    const chats = Array.from({ length: 5 }, (_, n) => chat(`c${n}`, [`question ${n}`, `answer ${n}`]));
    const ix = new MeaningIndex(fake(log), "m", 2);
    let batches = 0;
    expect(await ix.learn(chats, () => {}, () => ++batches > 3)).toBe(6);   // stopped part-way (browser closed)
    const again = new MeaningIndex(fake(log), "m", 2);
    expect(await again.learn(chats)).toBe(4);   // a new start picks up the rest, nothing twice
    expect((await store.counts()).passages).toBe(10);
    chats[1] = chat("c1", ["question 1", "a different answer"]);
    log.length = 0;
    expect(await again.learn(chats.slice(0, 4))).toBe(1);   // one changed message; c4 deleted
    expect(log).toEqual(["Tc1\na different answer"]);
    expect((await store.counts())).toEqual({ passages: 8, chats: 4 });
    const hits = await again.query("Tc2\nanswer 2");
    expect(hits[0]!.id).toBe("c2|1|0");
  });
});
