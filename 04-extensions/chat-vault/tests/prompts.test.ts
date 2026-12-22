import { describe, expect, it } from "vitest";
import { makePending, pendingFor } from "../lib/insert";
import { type Chat, makeMsg } from "../lib/model";
import { fill, missing, parseBlanks, planImport } from "../lib/promptkit";
import { minePrompts, templateOf } from "../lib/promptmine";

describe("prompt kit", () => {
  it("reads blanks, defaults and choices", () => {
    expect(parseBlanks("Write a {{tone|formal|casual}} email to {{name}} about {{topic: pricing}}. {{Name}} again \\{{not}}")).toEqual([
      { name: "tone", options: ["formal", "casual"] }, { name: "name" }, { name: "topic", default: "pricing" }]);
  });
  it("fills and says what is missing", () => {
    const t = "Hi {{name}}, about {{topic: pricing}}";
    expect(missing(t, {})).toEqual(["name"]);
    expect(fill(t, { name: "Dana" })).toBe("Hi Dana, about pricing");
  });
  it("imports without doubles and within the free limit", () => {
    const plan = planImport(JSON.stringify(["a prompt", "b prompt", "a prompt", ""]), [], 1);
    expect(plan.add.map((p) => p.text)).toEqual(["a prompt"]);
    expect(plan.overLimit).toBe(1); expect(plan.same).toBe(1); expect(plan.bad).toBe(1);
  });
});

describe("prompt mining", () => {
  const chat = (id: string, qs: string[]): Chat => ({ id, site: "chatgpt", siteChatId: id, title: id, url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page", folderId: null, tags: [], pinned: false, messages: qs.flatMap((q) => [makeMsg("user", q), makeMsg("assistant", "ok")]) });
  it("finds a question asked again and again and turns the changing part into a blank", () => {
    const chats = [
      chat("1", ["Explain this code line by line and suggest improvements: foo()", "what's the weather"]),
      chat("2", ["Explain this code line by line and suggest improvements: bar()"]),
      chat("3", ["Explain this code line by line and suggest improvements: baz()"]),
    ];
    const m = minePrompts(chats);
    expect(m).toHaveLength(1);
    expect(m[0]!.uses).toBe(3);
    expect(m[0]!.text).toBe("Explain this code line by line and suggest improvements: {{topic}}");
    expect(minePrompts(chats, [m[0]!.text])).toHaveLength(0);
  });
  it("keeps identical copies as they are", () => { expect(templateOf(["Summarise this", "summarise this"])).toBe("Summarise this"); });
});

describe("insert into an AI site", () => {
  it("delivers once, only to the right site, only while fresh", () => {
    const p = makePending("claude", "hello", 1000);
    expect(pendingFor(p, "claude", 2000)).toBe("hello");
    expect(pendingFor(p, "chatgpt", 2000)).toBeNull();
    expect(pendingFor(p, "claude", 1000 + 3 * 60_000)).toBeNull();
    expect(pendingFor(undefined, "claude")).toBeNull();
  });
});

import { buildHandoff, LIMIT } from "../lib/handoff";
describe("carry a chat to another AI", () => {
  const long = (n: number): Chat => ({ id: "c", site: "claude", siteChatId: "c", title: "Plan a trip", url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page", folderId: null, tags: [], pinned: false, summary: "Lisbon in May",
    messages: Array.from({ length: n }, (_, i) => makeMsg(i % 2 ? "assistant" : "user", `${i % 2 ? "answer" : "question"} ${i} ${"word ".repeat(i % 2 ? 900 : 20)}`)) });
  it("fits the target's box, keeps the first question and the latest turns", () => {
    const h = buildHandoff(long(40), "copilot");
    expect(h.text.length).toBeLessThanOrEqual(LIMIT.copilot);
    expect(h.text).toContain('about "Plan a trip"');
    expect(h.text).toContain("Short summary: Lisbon in May");
    expect(h.text).toContain("question 0");
    expect(h.text).toContain("answer 39");
    expect(h.trimmed).toBe(true);
  });
  it("sends a short chat whole", () => {
    const h = buildHandoff(long(4), "chatgpt");
    expect(h.used).toBe(4); expect(h.trimmed).toBe(false);
    expect(h.text.endsWith("My next question:")).toBe(true);
  });
  it("can carry only the last messages", () => { expect(buildHandoff(long(20), "claude", "last", 6).used).toBe(6); });
});
