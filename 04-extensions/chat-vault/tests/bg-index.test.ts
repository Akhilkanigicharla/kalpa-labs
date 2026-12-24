// The background's cached index (lib/bg-index.ts): built once, then kept true to the vault without reading it all on
// every keystroke: save notes refresh single chats, a vault-side change re-checks fingerprints, and a change nobody
// announced is still caught by the count / newest-time check.
import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it } from "vitest";
import { _forget, changed, getIndex, stale } from "../lib/bg-index";
import * as db from "../lib/db";
import { makeMsg } from "../lib/model";
import { quickSearch } from "../lib/omnibox";

const chat = (id: string, title: string, words: string, at = 1000) => ({ site: "claude" as const, siteChatId: id, title, url: `https://claude.ai/chat/${id}`, createdAt: at, updatedAt: at, messages: [makeMsg("user", words), makeMsg("assistant", `About ${words}.`)] });
const titles = async (q: string) => quickSearch(await getIndex(), q).map((x) => x.title);

beforeEach(async () => {
  try { (await Promise.race([db.db(), new Promise<null>((r) => setTimeout(() => r(null), 50))]))?.close(); } catch {}
  db._reset();
  _forget();
  await new Promise((r) => { const q = indexedDB.deleteDatabase(db.DB_NAME); q.onsuccess = q.onerror = q.onblocked = r; });
});

describe("the background's index", () => {
  it("is built once and reused", async () => {
    await db.saveChat(chat("a", "Sourdough timing", "sourdough proof"), "page");
    const first = await getIndex();
    expect(await getIndex()).toBe(first);
    expect(await titles("sourdough")).toEqual(["Sourdough timing"]);
  });
  it("a save note refreshes just that chat", async () => {
    await db.saveChat(chat("a", "Sourdough timing", "sourdough proof"), "page");
    await getIndex();
    await db.saveChat(chat("b", "Lisbon on a budget", "cheap lisbon trip", 2000), "page");
    await changed(["claude:b"]);
    expect(await titles("lisbon")).toEqual(["Lisbon on a budget"]);
  });
  it("a rename in the vault (no note, same count and time) shows after the vault says something changed", async () => {
    await db.saveChat(chat("a", "Sourdough timing", "sourdough proof"), "page");
    await getIndex();
    await db.updateChat("claude:a", { title: "Bread plan" });
    stale();
    expect(await titles("sourdough")).toEqual(["Bread plan"]);
  });
  it("a delete nobody announced is caught by the count check", async () => {
    await db.saveChat(chat("a", "Sourdough timing", "sourdough proof"), "page");
    await db.saveChat(chat("b", "Lisbon on a budget", "cheap lisbon trip", 2000), "page");
    await getIndex();
    await db.trashChats(["claude:b"]);
    await new Promise((r) => setTimeout(r, 1100));   // the cheap check runs at most once a second
    expect(await titles("lisbon")).toEqual([]);
  });
});
