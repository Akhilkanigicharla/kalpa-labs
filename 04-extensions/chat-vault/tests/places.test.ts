import { describe, expect, it } from "vitest";
import { type Chat, makeMsg } from "../lib/model";
import { countVault, showPlace } from "../lib/places";

const chat = (id: string, texts: string[], starred = false): Chat => ({
  id, site: "chatgpt", siteChatId: id, title: id, url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page",
  folderId: null, tags: [], pinned: false, messages: texts.map((t, i) => ({ ...makeMsg(i % 2 ? "assistant" : "user", t), starred: starred && i % 2 === 1 })),
});

describe("side-bar places", () => {
  it("day 0 shows only Search, Chats, Import, Settings and Privacy", () => {
    const n = countVault([], 0, 0);
    const all = ["search", "chats", "starred", "snippets", "prompts", "import", "trust", "organise", "cards", "sync", "settings"];
    expect(all.filter((p) => showPlace(p, n))).toEqual(["search", "chats", "import", "trust", "settings"]);
  });
  it("a place appears once it has something in it", () => {
    const n = countVault([chat("a", ["q", "Use this:\n\n```js\nx()\n```"], true)], 0, 0);
    expect(n).toMatchObject({ chats: 1, starred: 1, code: 1 });
    expect(showPlace("starred", n)).toBe(true);
    expect(showPlace("snippets", n)).toBe(true);
    expect(showPlace("cards", n)).toBe(false);
    expect(showPlace("cards", countVault([], 0, 2))).toBe(true);
    expect(showPlace("sync", n)).toBe(true);
    expect(showPlace("organise", n)).toBe(false);
  });
  it("links found only in history (no messages) don't count as chats", () => {
    expect(countVault([chat("h", [])], 0, 0).chats).toBe(0);
  });
  it("the place open now always shows", () => {
    expect(showPlace("cards", countVault([], 0, 0), "cards")).toBe(true);
  });
});
