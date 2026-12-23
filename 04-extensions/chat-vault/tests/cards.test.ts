import { describe, expect, it } from "vitest";
import { backOf, dueCards, makeCard, review, toAnkiCsv } from "../lib/cards";
import { type Chat, makeMsg } from "../lib/model";

const chat: Chat = { id: "c", site: "claude", siteChatId: "c", title: "T", url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page", folderId: null, tags: [], pinned: false,
  messages: [makeMsg("user", "What does EXPLAIN ANALYZE do?"), makeMsg("assistant", "Sure! It runs the query and shows the real plan with timings.\n\n```sql\nEXPLAIN ANALYZE SELECT 1;\n```\n\nMore text.")] };

describe("flashcards", () => {
  it("puts the question on the front and the useful answer on the back", () => {
    const k = makeCard(chat, 1, 100)!;
    expect(k.front).toBe("What does EXPLAIN ANALYZE do?");
    expect(k.back.startsWith("It runs the query")).toBe(true);
    expect(k.back).toContain("EXPLAIN ANALYZE SELECT 1;");
    expect(makeCard(chat, 0)).toBeNull();
    expect(backOf("x".repeat(2000)).length).toBeLessThan(700);
  });
  it("schedules with SM-2", () => {
    let k = makeCard(chat, 1, 0)!;
    k = review(k, 3, 0); expect(k.interval).toBe(1);
    k = review(k, 3, 0); expect(k.interval).toBe(6);
    k = review(k, 3, 0); expect(k.interval).toBe(15);
    const again = review(k, 1, 0); expect(again.interval).toBe(0); expect(again.reps).toBe(0); expect(again.ease).toBeLessThan(k.ease);
    expect(dueCards([k, again], 11 * 60_000).map((x) => x.interval)).toEqual([0]);
  });
  it("exports for Anki with quotes and line breaks handled", () => {
    const csv = toAnkiCsv([{ ...makeCard(chat, 1)!, front: 'He said "hi"', back: "a\nb" }]);
    expect(csv).toBe('\uFEFF"He said ""hi""";"a<br>b"\n');
  });
});
