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
      read: async (p) => files.get(p.join("/")) ?? null,
      write: async (p, t) => { files.set(p.join("/"), t); },
      exists: async (p) => files.has(p.join("/")),
      remove: async (p) => { files.delete(p.join("/")); },
    } as unknown as NoteFS;
    const mem = { map: {}, state: {} };
    const r1 = await syncNotes([chat("1", "Hi", { folderId: "w" })], folders, fs, mem, "AI Chats");
    expect(r1.created).toBe(1);
    const r2 = await syncNotes([chat("1", "Hi", { folderId: "w", updatedAt: 5, messages: [makeMsg("user", "hi"), makeMsg("assistant", "changed")] })], folders, fs, mem, "AI Chats");
    expect(r2.written).toBe(1);
    expect([...files.values()].join()).toContain("changed");
  });
});
