import { describe, expect, it } from "vitest";
import { type Chat, makeMsg } from "../lib/model";
import { embedAll, nearest, rrf, todo, vecId } from "../lib/semantic";

const chat = (id: string, sealed?: string): Chat => ({ id, site: "claude", siteChatId: id, title: "T", url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page", folderId: null, tags: [], pinned: false, messages: [makeMsg("user", "q"), makeMsg("assistant", "a")], ...(sealed ? { sealed } : {}) });
describe("meaning search", () => {
  it("knows what still needs a vector and skips locked chats", () => {
    const c = chat("1");
    expect(todo([c, chat("2", "x")], new Set([vecId("1", c.messages[0]!.key)])).map((x) => x.i)).toEqual([1]);
  });
  it("blends word and meaning ranks", () => {
    const r = rrf([["a", "b", "c"], ["c", "a"]]);
    expect(r[0]!.id).toBe("a");
    expect(r.map((x) => x.id)).toEqual(["a", "c", "b"]);
  });
  it("ranks by similarity", () => {
    const v = (...n: number[]) => new Float32Array(n);
    expect(nearest(v(1, 0), [{ id: "x", v: v(0, 1) }, { id: "y", v: v(0.9, 0.1) }]).map((x) => x.id)).toEqual(["y"]);
  });
  it("embeds in batches, saves as it goes, and can stop", async () => {
    const items = Array.from({ length: 40 }, (_, i) => ({ id: `${i}`, chatId: "c", text: `t${i}` }));
    const saved: string[] = [];
    let calls = 0;
    const n = await embedAll(items, async (t) => { calls++; return t.map(() => new Float32Array(3)); }, async (rows) => { saved.push(...rows.map((r) => r.id)); }, { batch: 16, stop: () => calls >= 2 });
    expect(n).toBe(32); expect(saved).toHaveLength(32);
  });
});
