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
