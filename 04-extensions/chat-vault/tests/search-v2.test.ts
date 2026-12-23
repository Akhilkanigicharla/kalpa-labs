// Search v2: no silent fallback to loose matches, one clean passage per result, and keyword + meaning results merged.
import { describe, expect, it } from "vitest";
import { fuse, recency } from "../lib/hybrid";
import { snippet } from "../lib/snippet";
import { VaultIndex } from "../lib/search";
import { corpus } from "./corpus";

const index = new VaultIndex(corpus());
const titles = (r: ReturnType<typeof fuse>) => r.groups.map((g) => g.chat.title);

describe("closest matches are labelled, never shown as exact", () => {
  it("every word found: exact", () => {
    const f = index.find("sourdough proof");
    expect(f.exact).toBe(true);
    expect(f.hits[0]!.chat.title).toBe("Sourdough timing");
    expect(fuse(index, f, null).mode).toBe("exact");
  });
  it("words may be split between a question and its answer, and the title", () => {
    expect(index.find("sourdough fridge").hits[0]?.chat.title).toBe("Sourdough timing");   // title + the fridge question
    expect(index.find("tomatoes deeply").exact).toBe(true);   // question + answer of one pair
  });
  it("no chat has every word: closest, and the plain search returns nothing", () => {
    expect(index.search("cheap trip to portugal")).toEqual([]);
    const f = index.find("cheap trip to portugal");
    expect(f.exact).toBe(false);
    expect(f.hits.length).toBeGreaterThan(0);
    const r = fuse(index, f, null);
    expect(r.mode).toBe("closest");
    expect(r.meaning).toBe(false);
  });
  it("nothing at all: none", () => {
    expect(fuse(index, index.find("zzqx"), null).mode).toBe("none");
  });
});

describe("snippets", () => {
  it("show a repeated heading once", () => {
    const bake = index.chat("claude:conv-sourdough-g")!;
    const s = snippet(bake.messages[1]!.text, ["starter"], 180, bake.title);
    expect(s).not.toMatch(/Bake plan Bake plan/);
    expect(s).toMatch(/Bake plan 1\. Feed the starter/);
  });
  it("pick the passage with the most searched words", () => {
    const text = `Intro about apples. ${"Filler words here. ".repeat(20)}Pears and plums go well together. ${"More filler. ".repeat(20)}Only plums at the end.`;
    const s = snippet(text, ["pears", "plums"], 80);
    expect(s).toContain("Pears and plums");
  });
});

describe("keyword + meaning fusion", () => {
  const sour = "chatgpt:conv-sourdough-b";
  it("merges meaning matches in, labelled by why they were found, grouped by chat", () => {
    const kw = index.find("bread recipe");
    const r = fuse(index, kw, [{ id: `${sour}|1|0`, s: 0.71 }, { id: "claude:conv-sourdough-g|1|0", s: 0.69 }, { id: "grok:grok-chain-0002|1|0", s: 0.6 }], undefined, { passage: () => "Four to six hours at room temperature." });
    expect(r.meaning).toBe(true);
    expect(titles(r).slice(0, 3)).toContain("Sourdough timing");
    expect(titles(r).slice(0, 4)).toEqual(expect.arrayContaining(["Sourdough timing", "Sourdough for the weekend", "Bread starter"]));
    const g = r.groups.find((x) => x.chat.id === sour)!;
    expect(g.why).toBe("meaning");
    expect(g.hits[0]!.i).toBe(1);   // opens at the matching message
    expect(g.hits[0]!.passage).toContain("Four to six hours");
  });
  it("a place found both ways ranks above one found one way", () => {
    const kw = index.find("refund");
    const both = kw.hits[0]!;
    const r = fuse(index, kw, [{ id: "chatgpt:conv-lisbon-a|0|0", s: 0.8 }, { id: `${both.chat.id}|${both.i}|0`, s: 0.79 }]);
    expect(r.groups[0]!.chat.id).toBe(both.chat.id);
    expect(r.groups[0]!.why).toBe("both");
  });
  it("keeps the site and date filters on meaning matches, and drops weak meaning matches", () => {
    const r = fuse(index, { hits: [], exact: true }, [{ id: `${sour}|1|0`, s: 0.7 }, { id: "claude:conv-sourdough-g|1|0", s: 0.69 }, { id: "gemini:t34a109a1|1|0", s: 0.3 }],
      { sites: ["claude"], code: false, starred: false, role: null, from: null, to: null, folderId: null, tag: null });
    expect(r.groups.map((g) => g.chat.id)).toEqual(["claude:conv-sourdough-g"]);
    expect(r.mode).toBe("closest");
  });
  it("gives recent chats a small boost only", () => {
    const now = Date.UTC(2026, 11, 23);
    expect(recency(now, now)).toBeCloseTo(1.03);
    expect(recency(now - 90 * 864e5, now)).toBeCloseTo(1.015);
    expect(recency(now - 3650 * 864e5, now)).toBeLessThan(1.001);
  });
});
