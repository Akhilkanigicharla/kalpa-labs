// v2.3 (17 Dec 2026): notes and tags on saved sessions, welcome page. Worst-case input is tested, not assumed.
import { describe, expect, it } from "vitest";
import { parseBackup, restorePlan, toBackup } from "../lib/backup";
import { toMarkdown } from "../lib/export";
import { checkMsg } from "../lib/messages";
import type { Session } from "../lib/model";
import { allTags, cleanNote, cleanTags, NOTE_MAX, sessionMatches, TAG_LEN, TAG_MAX, withNote } from "../lib/notes";

const S = (o: Partial<Session> = {}): Session => ({ id: "s1", name: "Launch research", createdAt: 1_700_000_000_000, kind: "manual",
  windows: [{ tabs: [{ url: "https://a.test/", title: "A" }], groups: [] }], ...o });

describe("notes", () => {
  it("keeps line breaks, drops control characters, caps at 500", () => {
    expect(cleanNote("  hello\r\nworld\u0000\u2028 ")).toBe("hello\nworld");
    expect(cleanNote("a\n\n\n\n\nb")).toBe("a\n\nb");
    expect(cleanNote("x".repeat(900))).toHaveLength(NOTE_MAX);
    for (const bad of [null, undefined, 5, {}, ["a"]]) expect(cleanNote(bad)).toBe("");
    expect(cleanNote("<script>alert(1)</script> తెలుగు 🚀")).toBe("<script>alert(1)</script> తెలుగు 🚀");   // stored as text; the page only ever sets textContent
  });
});

describe("tags", () => {
  it("comma list: # dropped, spaces squeezed, duplicates once (any case), at most 8 of at most 30 characters", () => {
    expect(cleanTags(" #Work, research ,work,  Q4   launch ,#,,")).toEqual(["Work", "research", "Q4 launch"]);
    expect(cleanTags("a,b,c,d,e,f,g,h,i,j")).toHaveLength(TAG_MAX);
    expect(cleanTags("y".repeat(80))[0]).toHaveLength(TAG_LEN);
    expect(cleanTags(["x", 3, null, "X", "__proto__"])).toEqual(["x", "__proto__"]);
    expect(cleanTags({ length: 3 })).toEqual([]);
    expect(cleanTags("పని, काम, 🚀")).toEqual(["పని", "काम", "🚀"]);
  });
  it("withNote sets, replaces and removes; nothing empty is stored", () => {
    const a = withNote(S(), "For the Q4 deck", "work, q4");
    expect(a.note).toBe("For the Q4 deck"); expect(a.tags).toEqual(["work", "q4"]);
    const b = withNote(a, "  ", "");
    expect("note" in b).toBe(false); expect("tags" in b).toBe(false);
    expect(b.windows).toEqual(S().windows);
  });
});

describe("search and tag chips", () => {
  const rows = [{ name: "Launch research", note: "Pricing pages of rivals", tags: ["work", "q4"] }, { name: "Recipes", tags: ["home"] }, { name: "Trip", note: "Goa hotels" }];
  it("every word must match name, note or a tag; #tag matches tags only", () => {
    expect(rows.filter((r) => sessionMatches(r, "pricing")).map((r) => r.name)).toEqual(["Launch research"]);
    expect(rows.filter((r) => sessionMatches(r, "#wo")).map((r) => r.name)).toEqual(["Launch research"]);
    expect(rows.filter((r) => sessionMatches(r, "#home")).map((r) => r.name)).toEqual(["Recipes"]);
    expect(rows.filter((r) => sessionMatches(r, "goa hotels")).map((r) => r.name)).toEqual(["Trip"]);
    expect(rows.filter((r) => sessionMatches(r, "goa launch"))).toEqual([]);
    expect(rows.filter((r) => sessionMatches(r, "  "))).toHaveLength(3);
    expect(sessionMatches({ name: "Notes about #hash" }, "#")).toBe(true);   // a lone # is a word, not a tag search
  });
  it("chips: most used first, then A to Z, one per tag in any case", () => {
    expect(allTags([{ tags: ["Work", "b"] }, { tags: ["work"] }, { tags: ["a"] }, {}])).toEqual([{ tag: "Work", count: 2 }, { tag: "a", count: 1 }, { tag: "b", count: 1 }]);
  });
});

describe("notes travel with the session", () => {
  it("backup file round trip keeps note and tags, cleaned", () => {
    const s = withNote(S(), "Line 1\nLine 2", "work, q4");
    const back = parseBackup(JSON.stringify(toBackup([s]))).sessions[0]!;
    expect(back.note).toBe("Line 1\nLine 2"); expect(back.tags).toEqual(["work", "q4"]);
    const hostile = JSON.parse(JSON.stringify(toBackup([S()]))); hostile.sessions[0].note = { x: 1 }; hostile.sessions[0].tags = "a,a,#b";
    const h = parseBackup(JSON.stringify(hostile)).sessions[0]!;
    expect("note" in h).toBe(false); expect(h.tags).toEqual(["a", "b"]);
  });
  it("a backup whose note differs is kept as a copy, not silently merged away", () => {
    const stored = withNote(S({ updatedAt: 2_000 }), "new note", "");
    const old = withNote(S({ updatedAt: 1_000 }), "old note", "");
    expect(restorePlan(stored, old)).toHaveLength(1);
    expect(restorePlan(stored, { ...stored })).toEqual([]);
  });
  it("Markdown export shows tags and the note, escaped", () => {
    const md = toMarkdown([withNote(S(), "Check *prices* <b>", "work")]);
    expect(md).toContain("\\#work"); expect(md).toContain("> Check \\*prices\\* \\<b\\>");
  });
  it("the note-set message is accepted with size caps", () => {
    expect(checkMsg({ type: "note-set", id: "s1", text: "n", name: "a, b" })).toEqual({ type: "note-set", id: "s1", text: "n", name: "a, b" });
    expect(checkMsg({ type: "note-set", id: "s1", name: "x".repeat(600) })).toBeNull();
  });
});
