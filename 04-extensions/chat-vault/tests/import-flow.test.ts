// Importing again never doubles a chat; the import guide remembers each AI's progress; "Continue where I left off"
// offers the chat's own link only where the export gave one.
import "fake-indexeddb/auto";
import { readFileSync } from "node:fs";
import { beforeEach, describe, expect, it } from "vitest";
import * as db from "../lib/db";
import { GUIDES } from "../lib/export-guides";
import type { Imported } from "../lib/import-base";
import { importFile } from "../lib/import-files";
import { foldBatch, saveBatch, summaryLine, totalsLine } from "../lib/import-save";
import { emptyWizard, loadWizard, markImported, pick, reminder, saveWizard, setStatus, siteOfFormat } from "../lib/import-wizard";
import { type Chat, makeMsg, SITE_IDS } from "../lib/model";
import { exactLink, recentChats, when } from "../lib/recent";

const fx = (n: string) => new Uint8Array(readFileSync(new URL(`./fixtures/exports/${n}`, import.meta.url)));
const chat = (id: string, texts: string[], extra: Partial<Imported> = {}): Imported => ({
  site: "chatgpt", siteChatId: id, title: id, url: `https://chatgpt.com/c/${id}`, createdAt: 1, updatedAt: 2,
  messages: texts.map((t, i) => makeMsg(i % 2 ? "assistant" : "user", t, 1000 + i)), ...extra,
});

beforeEach(async () => {
  try { (await Promise.race([db.db(), new Promise<null>((r) => setTimeout(() => r(null), 50))]))?.close(); } catch {}
  db._reset();
  await new Promise((r) => { const q = indexedDB.deleteDatabase(db.DB_NAME); q.onsuccess = q.onerror = q.onblocked = r; });
});

describe("importing again", () => {
  it("the same export twice: nothing new, nothing doubled", async () => {
    const r = importFile("conversations.json", fx("chatgpt-real.json"));
    const first = await saveBatch(r.chats);
    expect(first).toMatchObject({ added: r.chats.length, updated: 0, duplicates: 0 });
    const again = await saveBatch(importFile("conversations.json", fx("chatgpt-real.json")).chats);
    expect(again).toMatchObject({ added: 0, updated: 0, same: r.chats.length, duplicates: 0 });
    expect((await db.allChats()).length).toBe(r.chats.length);
  });
  it("a newer export: new chats added, longer chats updated, report says so", async () => {
    await saveBatch([chat("a", ["hi", "hello"]), chat("b", ["q", "a"])]);
    const t = await saveBatch([chat("a", ["hi", "hello", "more?", "sure"], { updatedAt: 9 }), chat("b", ["q", "a"]), chat("c", ["new", "one"])]);
    expect(t).toEqual({ added: 1, updated: 1, same: 1, locked: 0, duplicates: 0 });
    expect(totalsLine(t)).toBe("1 new · 1 updated · 1 already up to date · 0 duplicates");
    expect(summaryLine(3, t)).toBe("3 files · 3 chats · 1 new · 1 updated · 1 already up to date · 0 duplicates");
    expect(summaryLine(1, { added: 1240, updated: 0, same: 0, locked: 0, duplicates: 0 })).toBe("1 file · 1,240 chats · 1,240 new · 0 duplicates");
    expect((await db.getChat("chatgpt:a"))!.messages).toHaveLength(4);
  });
  it("the same chat in two dropped files at once is folded into one", () => {
    const out = foldBatch([chat("a", ["hi", "hello"]), chat("a", ["hi", "hello", "again", "yes"], { updatedAt: 5 })]);
    expect(out).toHaveLength(1);
    expect(out[0]!.messages.map((m) => m.text)).toEqual(["hi", "hello", "again", "yes"]);
  });
  it("a chat first found in history (link only) gets its words: updated, not a second chat", async () => {
    await db.saveLinks([{ site: "chatgpt", siteChatId: "a", url: "https://chatgpt.com/c/a", title: "A", generic: false, at: 5 }]);
    const t = await saveBatch([chat("a", ["hi", "hello"])]);
    expect(t).toMatchObject({ added: 0, updated: 1, duplicates: 0 });
    expect((await db.allChats()).length).toBe(1);
  });
});

describe("import guide", () => {
  it("remembers picked AIs and each one's status across visits", async () => {
    let s = pick(pick(emptyWizard(), "gemini", true), "chatgpt", true);
    expect(s.picked).toEqual(["chatgpt", "gemini"]);
    s = setStatus(s, "chatgpt", "requested", Date.UTC(2026, 11, 20, 9));
    await saveWizard(s);
    const back = await loadWizard();
    expect(back.picked).toEqual(["chatgpt", "gemini"]);
    expect(back.sites.chatgpt).toEqual({ status: "requested", requestedAt: Date.UTC(2026, 11, 20, 9) });
    expect(setStatus(back, "chatgpt", "todo").sites.chatgpt).toEqual({ status: "todo" });
  });
  it("an import marks each AI found as imported with its count", () => {
    const s = markImported(emptyWizard(), [chat("a", ["x", "y"]), chat("b", ["x", "y"]), chat("g", ["x", "y"], { site: "gemini" })], Date.UTC(2026, 11, 23));
    expect(s.picked).toEqual(["chatgpt", "gemini"]);
    expect(s.sites.chatgpt).toMatchObject({ status: "imported", chats: 2 });
    expect(reminder("chatgpt", s.sites.chatgpt)).toMatch(/^Imported 2 chats on .*never doubles them\.$/);
  });
  it("reminders name the wait and the link's life, and nudge when it's late", () => {
    const now = Date.UTC(2026, 11, 23, 12);
    const r = reminder("chatgpt", { status: "requested", requestedAt: now - 2 * 86400e3 }, now);
    expect(r).toMatch(/Requested 2 days ago/);
    expect(r).toMatch(/up to 7 days/);
    expect(r).toMatch(/within 24 hours/);
    expect(reminder("chatgpt", { status: "requested", requestedAt: now - 8 * 86400e3 }, now)).toMatch(/Check spam/);
    expect(reminder("gemini", { status: "requested", requestedAt: now - 3600e3 }, now)).toMatch(/within 7 days/);
    expect(reminder("copilot", undefined, now)).toMatch(/straight away/);
  });
  it("every AI has a guide with steps, its own settings page and a source; formats map back to sites", () => {
    expect(GUIDES.map((g) => g.site).sort()).toEqual([...SITE_IDS].sort());
    for (const g of GUIDES) {
      expect(g.steps.length).toBeGreaterThan(2);
      expect(g.open).toMatch(/^https:\/\//);
      expect(g.sources.length).toBeGreaterThan(0);
    }
    expect(siteOfFormat("Gemini (Google Takeout)")).toBe("gemini");
    expect(siteOfFormat("ChatGPT")).toBe("chatgpt");
  });
});

describe("continue where I left off", () => {
  it("newest 10 across AIs, with the chat's own link where there is one and a plain note where there isn't", () => {
    const now = Date.UTC(2026, 11, 23);
    const list: Chat[] = Array.from({ length: 12 }, (_, i) => ({ ...chat(`c${i}`, ["question", `answer ${i}`]), id: `chatgpt:c${i}`, updatedAt: now - i * 60e3, savedAt: now, source: "import" as const, folderId: null, tags: [], pinned: false }));
    list.push({ ...list[0]!, id: "copilot:t1", site: "copilot", siteChatId: "t1", url: "https://copilot.microsoft.com/", updatedAt: now + 1 });
    list.push({ ...list[0]!, id: "gemini:t2", site: "gemini", siteChatId: "t2", url: "https://gemini.google.com/app", updatedAt: now + 2, messages: [] });
    list.push({ ...list[0]!, id: "claude:sealed", site: "claude", sealed: "x", updatedAt: now + 3 });
    const r = recentChats(list, 10);
    expect(r).toHaveLength(10);
    expect(r.map((x) => x.chat.id).slice(0, 3)).toEqual(["gemini:t2", "copilot:t1", "chatgpt:c0"]);
    expect(r[1]!.exact).toBe(false);
    expect(r[1]!.open).toBe("https://copilot.microsoft.com/");
    expect(r[1]!.note).toBe("Opens Copilot's home page (this AI's export has no chat links).");
    expect(r[0]!.preview).toMatch(/Only the title and link/);
    expect(r[2]!).toMatchObject({ exact: true, open: "https://chatgpt.com/c/c0", lastAnswer: "answer 0", who: "AI" });
    expect(exactLink({ site: "gemini", url: "https://gemini.google.com/app/3f2a9c41d7b0e815" })).toBe(true);
    expect(when(now - 5 * 60e3, now)).toBe("5 min ago");
  });
});
