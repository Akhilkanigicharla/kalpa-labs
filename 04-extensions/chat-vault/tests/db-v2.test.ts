// The v2 storage upgrade must keep every chat a person already saved.
import "fake-indexeddb/auto";
import { openDB } from "idb";
import { beforeEach, describe, expect, it } from "vitest";
import * as db from "../lib/db";

beforeEach(async () => {
  try { (await Promise.race([db.db(), new Promise<null>((r) => setTimeout(() => r(null), 50))]))?.close(); } catch {}
  db._reset();
  await new Promise((r) => { const q = indexedDB.deleteDatabase(db.DB_NAME); q.onsuccess = q.onerror = q.onblocked = r; });
});

describe("storage v2", () => {
  it("upgrades a v1 vault without losing chats", async () => {
    const v1 = await openDB(db.DB_NAME, 1, { upgrade(d) {
      const c = d.createObjectStore("chats", { keyPath: "id" }); c.createIndex("updatedAt", "updatedAt"); c.createIndex("site", "site");
      d.createObjectStore("folders", { keyPath: "id" }); d.createObjectStore("prompts", { keyPath: "id" }); d.createObjectStore("trash", { keyPath: "id" });
    } });
    await v1.put("chats", { id: "claude:1", site: "claude", siteChatId: "1", title: "Old", url: "", createdAt: 1, updatedAt: 1, savedAt: 1, source: "page", folderId: null, tags: [], pinned: false, messages: [] });
    v1.close();
    const d = await db.db();
    expect(d.version).toBe(2);
    expect([...d.objectStoreNames].sort()).toEqual(["cards", "chats", "folders", "kv", "prompts", "searches", "trash", "vectors"]);
    expect((await db.allChats()).map((c) => c.title)).toEqual(["Old"]);
  });
  it("keeps small feature values", async () => {
    await db.kvSet("x", { a: 1 });
    expect(await db.kvGet("x")).toEqual({ a: 1 });
    expect(await db.kvGet("missing")).toBeUndefined();
  });
});
