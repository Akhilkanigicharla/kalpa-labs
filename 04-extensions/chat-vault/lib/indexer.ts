// Learns the vault for meaning search, a few passages at a time, and answers meaning queries. Runs in the meaning-search
// document; works with any embedder (the real model there, a stand-in in tests). Every batch is saved as soon as it is
// made, and a chat is marked learned only when all its passages are saved, so a closed browser resumes where it stopped.
import { type Chunk, parseChunkId, plan } from "./chunk";
import type { Chat } from "./model";
import { type Matrix, quantize, topK, toMatrix } from "./quant";
import * as store from "./vecstore";

export type Embedder = (texts: string[]) => Promise<Float32Array[]>;
const pause = () => new Promise<void>((r) => setTimeout(r, 0));

export class MeaningIndex {
  private rows: Map<string, { id: string; q: Int8Array; s: number }> | null = null;
  private matrix: Matrix | null = null;
  constructor(private embed: Embedder, private model: string, private batch = 8) {}

  private async ensure() {
    if (this.rows) return this.rows;
    const all = await (await store.vdb()).getAll("passages");
    this.rows = new Map(all.map((r) => [r.id, { id: r.id, q: r.q, s: r.s }]));
    return this.rows;
  }
  get size() { return this.rows?.size ?? 0; }

  /** Learns what is new or changed and forgets what was deleted or locked. Returns how many passages were made. */
  async learn(chats: Chat[], progress: (done: number, total: number) => void = () => {}, stop: () => boolean = () => false): Promise<number> {
    const rows = await this.ensure();
    const p = plan(chats, await store.learnedMap(), this.model);
    if (p.gone.length || p.drop.length) {
      await store.dropPassages(p.gone, p.drop);
      const goneSet = new Set(p.gone), dropSet = new Set(p.drop.map((d) => `${d.chatId}|${d.i}`));
      for (const id of [...rows.keys()]) { const x = parseChunkId(id); if (goneSet.has(x.chatId) || dropSet.has(`${x.chatId}|${x.i}`)) rows.delete(id); }
      this.matrix = null;
    }
    const byChat = new Map<string, Chunk[]>();
    for (const c of p.add) (byChat.get(c.chatId) ?? byChat.set(c.chatId, []).get(c.chatId)!).push(c);
    // chats with nothing new to embed (e.g. only a message removed) are marked learned at once
    await store.putLearned(p.state.filter((s) => !byChat.has(s.chatId)));
    const state = new Map(p.state.map((s) => [s.chatId, s]));
    const total = p.add.length;
    let done = 0;
    progress(0, total);
    for (const [chatId, chunks] of byChat) {
      for (let i = 0; i < chunks.length; i += this.batch) {
        if (stop()) return done;
        const part = chunks.slice(i, i + this.batch);
        const vecs = await this.embed(part.map((c) => c.text));
        const out = part.map((c, j) => ({ id: c.id, chatId: c.chatId, i: c.i, ...quantize(vecs[j]!) }));
        await store.putPassages(out);
        for (const r of out) rows.set(r.id, { id: r.id, q: r.q, s: r.s });
        this.matrix = null;
        done += part.length;
        progress(done, total);
        await pause();   // let a search's query jump in between batches
      }
      await store.putLearned([state.get(chatId)!]);
    }
    return done;
  }

  /** The `k` passages closest in meaning to the query, best first, with their cosine scores. */
  async query(text: string, k = 100): Promise<{ id: string; s: number }[]> {
    const rows = await this.ensure();
    if (!rows.size || !text.trim()) return [];
    const [q] = await this.embed([text]);
    this.matrix ??= toMatrix([...rows.values()], q!.length);
    return topK(this.matrix, q!, k, 0.2);
  }

  reset() { this.rows = null; this.matrix = null; }
}
