import { describe, expect, it } from "vitest";
import { type Chat, makeMsg } from "../lib/model";
import { buildNote, changedChats, folderPath, MARK_END, MARK_START, mergeNote, type NoteFS, syncNotes, uniqueName } from "../lib/obsidian";

const chat = (id: string, title: string, extra: Partial<Chat> = {}): Chat => ({ id, site: "claude", siteChatId: id, title, url: "https://claude.ai/chat/1", createdAt: 0, updatedAt: 1, savedAt: 1, source: "page", folderId: null, tags: ["sql"], pinned: false, messages: [makeMsg("user", "hi"), makeMsg("assistant", "hello")], ...extra });
const folders = [{ id: "w", name: "Work", createdAt: 0 }, { id: "c", name: "Clients/Acme", createdAt: 0, parentId: "w" }];

describe("Obsidian notes", () => {
  it("writes front matter and a managed block", () => {
    const n = buildNote(chat("1", "Hi"), folders);
    expect(n.startsWith("---\n")).toBe(true);
    expect(n).toContain("site: ");
    expect(n).toContain(MARK_START); expect(n).toContain(MARK_END);
  });
  it("keeps the person's own notes and front matter keys", () => {
    const first = buildNote(chat("1", "Hi"), folders);
    const edited = first.replace("---\n", "---\nmine: keep\n") + "\nMy own notes here\n";
    const r = mergeNote(edited, chat("1", "Hi", { messages: [makeMsg("user", "hi"), makeMsg("assistant", "new answer")] }), folders);
    expect(r.ok).toBe(true);
    if (r.ok) { expect(r.text).toContain("mine: keep"); expect(r.text).toContain("My own notes here"); expect(r.text).toContain("new answer"); }
  });
  it("never overwrites a note whose markers were removed", () => {
    expect(mergeNote("---\ntitle: x\n---\njust my text", chat("1", "Hi"), folders)).toEqual({ ok: false, reason: "markers-missing" });
  });
  it("maps folders to safe paths and names files uniquely", async () => {
    expect(folderPath("c", folders)).toEqual(["Work", expect.not.stringContaining("/")]);
    const taken = new Set(["hi.md", "hi 2.md"]);
    expect(await uniqueName("Hi", (n) => taken.has(n.toLowerCase()))).toBe("Hi 3.md");
  });
  it("only writes changed chats and skips samples and locked chats", () => {
    const list = [chat("1", "A"), chat("2", "B", { source: "demo" }), chat("3", "C", { sealed: "x" })];
    expect(changedChats(list, folders, {}).map((c) => c.id)).toEqual(["1"]);
  });
  it("syncs through a folder and updates in place the second time", async () => {
    const files = new Map<string, string>();
    const fs: NoteFS = {
      read: async (p: string[]) => files.get(p.join("/")) ?? null,
      write: async (p: string[], t: string) => { files.set(p.join("/"), t); },
      remove: async (p: string[]) => { files.delete(p.join("/")); },
    };
    const mem = { map: {}, state: {} };
    const r1 = await syncNotes([chat("1", "Hi", { folderId: "w" })], folders, fs, mem, "AI Chats");
    expect(r1.created).toBe(1);
    const r2 = await syncNotes([chat("1", "Hi", { folderId: "w", updatedAt: 5, messages: [makeMsg("user", "hi"), makeMsg("assistant", "changed")] })], folders, fs, mem, "AI Chats");
    expect(r2.written).toBe(1);
    expect([...files.values()].join()).toContain("changed");
  });
});

import { autoTitle, extractiveSummary, needsTitle, summarise } from "../lib/summary";
describe("titles and summaries", () => {
  const c = (q: string, a = "Fine."): Chat => chat("x", "New chat", { messages: [makeMsg("user", q), makeMsg("assistant", a)] });
  it("makes a short title from the first question", () => {
    expect(needsTitle(c("x"))).toBe(true);
    expect(autoTitle(c("Hi! Can you please explain how Postgres indexes work? I keep getting slow queries."))).toBe("Explain how Postgres indexes work");
    expect(autoTitle(c("I want to plan a 5 day trip to Lisbon in May with kids and a small budget and lots of museums please"))).toMatch(/^Plan a 5 day trip to Lisbon.{0,40}…$/);
    expect(autoTitle(c(""))).toBe("Untitled chat");
  });
  it("picks telling sentences", () => {
    const s = extractiveSummary(c("How do I make Postgres queries faster on a big orders table?", "Add an index on the orders customer_id column to make lookups faster. Run EXPLAIN ANALYZE to see whether the index is used. Vacuum regularly so the planner has fresh statistics. The weather is nice today in many places."));
    expect(s).toContain("index");
    expect(s.split(/(?<=[.!?])\s/).length).toBeLessThanOrEqual(3);
  });
  it("uses Chrome's Summarizer when it is there, and falls back when it fails", async () => {
    const good = { availability: async () => "available" as const, create: async () => ({ summarize: async () => "Short summary." }) };
    expect(await summarise(c("How do I make Postgres faster today?", "Add an index on the column you filter by most often."), undefined, good)).toEqual({ text: "Short summary.", how: "chrome" });
    const bad = { availability: async () => "available" as const, create: async () => { throw new Error("no"); } };
    expect((await summarise(c("How do I make Postgres faster today?", "Add an index on the column you filter by most often."), undefined, bad)).how).toBe("built-in");
  });
});

import { authUrl, multipart, tokenFrom, toPrune } from "../lib/drive";
describe("Google Drive backup", () => {
  it("asks only for the hidden app folder and checks the answer is ours", () => {
    const u = new URL(authUrl("cid", "https://abc.chromiumapp.org/", "s1"));
    expect(u.searchParams.get("scope")).toBe("https://www.googleapis.com/auth/drive.appdata");
    expect(tokenFrom("https://abc.chromiumapp.org/#access_token=T&state=s1", "s1")).toBe("T");
    expect(() => tokenFrom("https://abc.chromiumapp.org/#access_token=T&state=evil", "s1")).toThrow("bad-state");
  });
  it("builds a multipart upload into the app folder", () => {
    const m = multipart("b.json", '{"x":1}', "BB");
    expect(m.type).toBe("multipart/related; boundary=BB");
    expect(m.body).toContain('"parents":["appDataFolder"]');
    expect(m.body.endsWith("--BB--")).toBe(true);
  });
  it("keeps the newest three backups", () => {
    const f = (n: number) => ({ id: String(n), name: `chat-vault-backup-${n}`, createdTime: `2026-12-0${n}T00:00:00Z` });
    expect(toPrune([f(1), f(4), f(2), f(5), f(3)]).map((x) => x.id)).toEqual(["2", "1"]);
  });
});
