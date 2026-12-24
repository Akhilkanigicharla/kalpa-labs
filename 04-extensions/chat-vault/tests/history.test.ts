// "Find chats I've opened": history entries into chat links (lib/history.ts), and links into the vault (lib/db.ts).
import "fake-indexeddb/auto";
import { describe, expect, it } from "vitest";
import { chatFromVisit, findInHistory, mergeFound } from "../lib/history";

const v = (url: string, title: string, lastVisitTime = Date.UTC(2026, 11, 4)) => ({ url, title, lastVisitTime });

describe("history links", () => {
  it("each site's chat address gives its id, a clean title and the link back", () => {
    const cases: [string, string, string, string, string][] = [
      ["https://chatgpt.com/c/6836550b-8a9c-8009-ab41-abc4f9df9531", "Reverse a string - ChatGPT", "chatgpt", "6836550b-8a9c-8009-ab41-abc4f9df9531", "Reverse a string"],
      ["https://chatgpt.com/g/g-abc-tutor/c/6836550b-1111", "ChatGPT - Algebra help", "chatgpt", "6836550b-1111", "Algebra help"],
      ["https://chat.openai.com/c/old-1", "Old chat", "chatgpt", "old-1", "Old chat"],
      ["https://claude.ai/chat/0b3f2c1e-aaaa-4bbb-8ccc-0123456789ab", "Haiku about rain - Claude", "claude", "0b3f2c1e-aaaa-4bbb-8ccc-0123456789ab", "Haiku about rain"],
      ["https://chat.deepseek.com/a/chat/s/ab12cd34", "SQL joins - DeepSeek", "deepseek", "ab12cd34", "SQL joins"],
      ["https://grok.com/c/0f6e4c3a-1b2c-4d5e-8f90-123456789abc", "Mars trip - Grok", "grok", "0f6e4c3a-1b2c-4d5e-8f90-123456789abc", "Mars trip"],
      ["https://www.perplexity.ai/search/how-to-boil-an-egg-Ab3dE9xQRz", "how to boil an egg", "perplexity", "how-to-boil-an-egg-Ab3dE9xQRz", "how to boil an egg"],
    ];
    for (const [url, title, site, id, clean] of cases) {
      const f = chatFromVisit(v(url, title))!;
      expect(f, url).toBeTruthy();
      expect([f.site, f.siteChatId, f.title, f.generic]).toEqual([site, id, clean, false]);
      expect(f.url).toBe(url);
    }
  });
  it("tabs with no chat name get the site and the date; Perplexity uses the words in its address", () => {
    const g = chatFromVisit(v("https://gemini.google.com/app/45bd2711b4130be8", "Gemini"))!;
    expect(g.site).toBe("gemini");
    expect(g.generic).toBe(true);
    expect(g.title).toMatch(/^Gemini chat, /);
    const c = chatFromVisit(v("https://copilot.microsoft.com/chats/AbCdEf123", "Microsoft Copilot: Your AI companion"))!;
    expect([c.site, c.generic]).toEqual(["copilot", true]);
    const p = chatFromVisit(v("https://perplexity.ai/search/best-hiking-boots-for-rain-Xy7pQ2kLmN", "Perplexity"))!;
    expect([p.site, p.title, p.generic]).toEqual(["perplexity", "Best hiking boots for rain", false]);
  });
  it("pages that aren't a chat are left out", () => {
    for (const url of ["https://chatgpt.com/", "https://chatgpt.com/#settings/DataControls", "https://claude.ai/new", "https://gemini.google.com/app", "https://example.com/c/abc", "http://chatgpt.com/c/abc", "not a url"]) {
      expect(chatFromVisit(v(url, "x")), url).toBeNull();
    }
  });
  it("many visits to one chat make one link, with the real title kept over a generic one", () => {
    const a = chatFromVisit(v("https://gemini.google.com/app/45bd2711b4130be8", "Trip plan - Gemini", 1))!;
    const b = chatFromVisit(v("https://gemini.google.com/app/45bd2711b4130be8", "Gemini", 5))!;
    const [m] = mergeFound([a, b]);
    expect(m!.title).toBe("Trip plan");
    expect(m!.at).toBe(5);
  });
  it("findInHistory asks for every site's history and returns each chat once", async () => {
    const asked: string[] = [];
    const items = [v("https://chatgpt.com/c/x1", "One - ChatGPT"), v("https://chatgpt.com/", "ChatGPT"), v("https://claude.ai/chat/y1", "Two - Claude")];
    const found = await findInHistory({ search: async (q) => { asked.push(q.text); expect(q.startTime).toBe(0); return items.filter((i) => i.url.includes(q.text)); } });
    expect(asked).toContain("chatgpt.com");
    expect(asked).toContain("perplexity.ai");
    expect(found.map((f) => f.siteChatId).sort()).toEqual(["x1", "y1"]);
  });
  it("in the vault: a link never overwrites a saved chat, gets a better title later, and can all be removed", async () => {
    const db = await import("../lib/db");
    const { makeMsg } = await import("../lib/model");
    await db.saveChat({ site: "claude", siteChatId: "kept", title: "Saved one", url: "https://claude.ai/chat/kept", messages: [makeMsg("user", "hi")] }, "page");
    const r = await db.saveLinks([
      { site: "claude", siteChatId: "kept", url: "https://claude.ai/chat/kept", title: "Other", generic: false, at: 1 },
      { site: "gemini", siteChatId: "g1", url: "https://gemini.google.com/app/g1", title: "Gemini chat, 4 Dec 2026", generic: true, at: 1 },
    ]);
    expect(r.added).toBe(1);
    expect((await db.getChat("claude:kept"))!.title).toBe("Saved one");
    await db.saveLinks([{ site: "gemini", siteChatId: "g1", url: "https://gemini.google.com/app/g1", title: "Trip plan", generic: false, at: 2 }]);
    expect((await db.getChat("gemini:g1"))!.title).toBe("Trip plan");
    await db.saveLinks([{ site: "gemini", siteChatId: "g1", url: "https://gemini.google.com/app/g1", title: "Gemini chat, 5 Dec 2026", generic: true, at: 3 }]);
    expect((await db.getChat("gemini:g1"))!.title).toBe("Trip plan");
    expect(await db.removeLinks()).toBe(1);
    expect(await db.getChat("gemini:g1")).toBeUndefined();
    expect((await db.getChat("claude:kept"))!.messages).toHaveLength(1);
  });
});
