import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it } from "vitest";
import * as db from "../lib/db";
import { canCreate, canMove, countWithin, flatten, pathLabel, subtreeIds } from "../lib/folders";
import type { Folder } from "../lib/model";

const F = (id: string, parentId: string | null = null): Folder => ({ id, name: id.toUpperCase(), createdAt: 0, parentId });
const tree = [F("work"), F("clients", "work"), F("acme", "clients"), F("home")];

describe("folder tree", () => {
  it("knows paths, subtrees and counts", () => {
    expect(pathLabel(tree, "acme")).toBe("WORK › CLIENTS › ACME");
    expect([...subtreeIds(tree, "work")].sort()).toEqual(["acme", "clients", "work"]);
    expect(countWithin([{ folderId: "acme" }, { folderId: "work" }, { folderId: "home" }], tree, "work")).toBe(2);
    expect(flatten(tree).map((r) => [r.folder.id, r.depth])).toEqual([["home", 1], ["work", 1], ["clients", 2], ["acme", 3]]);
    expect(flatten(tree, () => false).map((r) => r.folder.id)).toEqual(["home", "work"]);
  });
  it("never lets a folder go inside itself and keeps plan limits", () => {
    expect(canMove(tree, "work", "acme", true)).toEqual({ ok: false, why: "cycle" });
    expect(canMove(tree, "home", "acme", true).ok).toBe(true);
    expect(canCreate(tree, "clients", false)).toEqual({ ok: false, why: "depth" });   // free: 2 levels
    expect(canCreate(tree, "acme", true).ok).toBe(true);
    expect(canCreate([...tree, F("x")], null, false)).toEqual({ ok: false, why: "count" });   // free: 5 folders
  });
});

describe("folder storage", () => {
  beforeEach(async () => {
    try { (await Promise.race([db.db(), new Promise<null>((r) => setTimeout(() => r(null), 50))]))?.close(); } catch {}
    db._reset();
    await new Promise((r) => { const q = indexedDB.deleteDatabase(db.DB_NAME); q.onsuccess = q.onerror = q.onblocked = r; });
  });
  it("removing a folder moves its chats and folders up, and Undo puts them back", async () => {
    const w = await db.addFolder("Work");
    const c = await db.addFolder("Clients", w.id);
    const a = await db.addFolder("Acme", c.id);
    await db.saveChat({ site: "claude", siteChatId: "1", title: "T", url: "", messages: [] }, "page");
    await db.updateChat("claude:1", { folderId: c.id });
    const r = (await db.removeFolder(c.id))!;
    expect((await db.getChat("claude:1"))!.folderId).toBe(w.id);
    expect((await db.allFolders()).find((f) => f.id === a.id)!.parentId).toBe(w.id);
    await db.restoreFolder(r);
    expect((await db.getChat("claude:1"))!.folderId).toBe(c.id);
    expect((await db.allFolders()).find((f) => f.id === a.id)!.parentId).toBe(c.id);
  });
  it("refuses to move a folder into its own child", async () => {
    const w = await db.addFolder("Work");
    const c = await db.addFolder("Clients", w.id);
    await expect(db.moveFolder(w.id, c.id)).rejects.toThrow("cycle");
  });
  it("keeps smart folders", async () => {
    const s = await db.saveSearch({ name: "SQL", query: "sql from deepseek" });
    expect((await db.allSearches()).map((x) => x.query)).toEqual(["sql from deepseek"]);
    await db.removeSearch(s.id);
    expect(await db.allSearches()).toEqual([]);
  });
});

import { proposeGroups } from "../lib/organise";
import { isFiller } from "../lib/stopwords";
import { type Chat, makeMsg } from "../lib/model";
const ch = (id: string, title: string, text: string, folderId: string | null = null): Chat => ({ id, site: "chatgpt", siteChatId: id, title, url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page", folderId, tags: [], pinned: false, messages: [makeMsg("user", text), makeMsg("assistant", text)] });
describe("auto-organise", () => {
  const chats = [
    ch("1", "Postgres index slow", "postgres query index explain analyze slow table"),
    ch("2", "Postgres vacuum", "postgres vacuum autovacuum table bloat index"),
    ch("3", "Postgres replication", "postgres replication replica wal slot"),
    ch("4", "Banana bread recipe", "banana bread flour sugar oven bake"),
    ch("5", "Chocolate cake recipe", "chocolate cake flour sugar oven bake"),
    ch("5b", "Lemon muffins", "lemon muffins flour sugar oven bake"),
    ch("6", "Trip to Lisbon", "lisbon flights hotel tram"),
  ];
  it("groups by topic and names groups from their words", () => {
    const g = proposeGroups(chats, []);
    const sets = g.map((x) => [...x.chatIds].sort().join(","));
    expect(sets).toContain("1,2,3");
    expect(sets).toContain("4,5,5b");
    expect(g.flatMap((x) => x.chatIds)).not.toContain("6");
    expect(g.find((x) => x.chatIds.includes("1"))!.name.toLowerCase()).toContain("postgres");
  });
  it("never makes a group of fewer than 3 chats or one held together by filler words", () => {
    const two = proposeGroups([chats[3]!, chats[4]!, chats[5]!], []);
    expect(two).toEqual([]);
    const filler = ["a", "b", "c", "d"].map((id) => ch(id, `Conversation ${id}`, "the assistant said this works well, thanks for the sample answer, here is the user reply"));
    expect(proposeGroups(filler, [])).toEqual([]);
  });
  it("names groups only with topic words", () => {
    for (const g of proposeGroups(chats, [])) for (const t of g.terms) expect(isFiller(t)).toBe(false);
  });
  it("suggests an existing folder when it fits and leaves filed chats alone", () => {
    const filed = [...chats, ch("7", "Postgres partitions", "postgres partition table index", "db"), ch("8", "Postgres roles", "postgres roles grant table", "db")];
    const g = proposeGroups(filed, [{ id: "db", name: "Databases", createdAt: 0 }]);
    const pg = g.find((x) => x.chatIds.includes("1"))!;
    expect(pg.folderId).toBe("db");
    expect(g.flatMap((x) => x.chatIds)).not.toContain("7");
  });
});
