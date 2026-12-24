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
    expect(showPlace("organise", { ...n, groups: 2 })).toBe(true);
  });
  it("links found only in history (no messages) don't count as chats", () => {
    expect(countVault([chat("h", [])], 0, 0).chats).toBe(0);
  });
  it("the place open now always shows", () => {
    expect(showPlace("cards", countVault([], 0, 0), "cards")).toBe(true);
  });
});

import { demoChats, inLastMonth } from "../lib/demo";
import { VaultIndex, parseQuery } from "../lib/search";
import { saveable } from "./demo-helper";
describe("sample chats", () => {
  it("the search box's own example finds a result, whatever today's date", () => {
    for (const day of ["2026-01-01T09:00:00", "2026-03-31T23:00:00", "2026-12-23T12:00:00"]) {
      const now = new Date(day).getTime();
      const idx = new VaultIndex(demoChats(now).map(saveable));
      const p = parseQuery("sql from deepseek last month", now);
      expect(idx.search(p.text, p.filters).length).toBeGreaterThan(0);
      expect(new Date(inLastMonth(now)).getMonth()).toBe((new Date(now).getMonth() + 11) % 12);
    }
  });
  it("are world-neutral", () => {
    const text = JSON.stringify(demoChats());
    for (const w of ["Hyderabad", "UPI", "NEFT", "India", "₹", "lakh"]) expect(text).not.toContain(w);
  });
});
