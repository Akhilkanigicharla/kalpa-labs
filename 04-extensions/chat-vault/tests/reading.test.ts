// @vitest-environment happy-dom
import { describe, expect, it } from "vitest";
import { markIn, unmark } from "../lib/highlight";
import { type Chat, makeMsg } from "../lib/model";
import { around, groupHits, VaultIndex } from "../lib/search";
import { seenWords, withSeen } from "../lib/seen";

const chat = (id: string, texts: string[]): Chat => ({ id, site: "claude", siteChatId: id, title: `Chat ${id}`, url: "", createdAt: 1, updatedAt: 1, savedAt: 1, source: "page", folderId: null, tags: [], pinned: false,
  messages: texts.map((t, i) => makeMsg(i % 2 ? "assistant" : "user", t)) });

describe("exact-message jump", () => {
  const a = chat("a", ["hello there", "general reply", "how do I index postgres", "use CREATE INDEX on the column", "thanks", "welcome", "and vacuum postgres?", "run VACUUM ANALYZE"]);
  const b = chat("b", ["postgres backup", "use pg_dump"]);
  const idx = new VaultIndex([a, b]);
  it("groups hits by chat, best first, counting every match", () => {
    const g = groupHits(idx.search("postgres", { sites: [], code: false, starred: false, role: null, from: null, to: null, folderId: null, tag: null }, 50), 3);
    expect(g.map((x) => x.chat.id).sort()).toEqual(["a", "b"]);
    const ga = g.find((x) => x.chat.id === "a")!;
    expect(ga.total).toBeGreaterThanOrEqual(2);
    expect(ga.hits.length).toBeLessThanOrEqual(3);
  });
  it("finds every match inside one chat in reading order", () => {
    const m = idx.matchesIn("a", "postgres");
    expect(m.map((x) => x.i)).toEqual([...m.map((x) => x.i)].sort((x, y) => x - y));
    expect(m.length).toBeGreaterThanOrEqual(2);
    expect(idx.matchesIn("missing", "postgres")).toEqual([]);
  });
  it("shows two messages either side of the matching question and answer", () => {
    const ctx = around(a, 3, 2);
    expect(ctx.map((x) => x.i)).toEqual([0, 1, 2, 3, 4, 5]);
    expect(ctx.filter((x) => x.hit).map((x) => x.i)).toEqual([2, 3]);
  });
  it("marks words in place and can take the marks away", () => {
    const el = document.createElement("div");
    el.innerHTML = "<p>Use <b>Postgres</b> indexes; postgres is fast</p>";
    const before = el.textContent;
    expect(markIn(el, ["postgres"])).toBe(2);
    expect(el.querySelectorAll("mark.hl").length).toBe(2);
    unmark(el);
    expect(el.querySelectorAll("mark").length).toBe(0);
    expect(el.textContent).toBe(before);
  });
});

describe("chats I've opened", () => {
  it("remembers newest and forgets the oldest past the limit", () => {
    let m = {};
    for (let i = 0; i < 5; i++) m = withSeen(m, `c${i}`, i, 3);
    expect(Object.keys(m).sort()).toEqual(["c2", "c3", "c4"]);
  });
  it("says when in plain words", () => {
    const now = new Date(2026, 11, 22, 12).getTime();
    expect(seenWords(now - 1000, now)).toBe("today");
    expect(seenWords(now - 864e5, now)).toBe("yesterday");
    expect(seenWords(now - 3 * 864e5, now)).toBe("3 days ago");
  });
});
