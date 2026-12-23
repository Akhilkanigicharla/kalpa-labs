import { describe, expect, it } from "vitest";
import { makeMsg, mergeMessages } from "../lib/model";
import { wordDiff } from "../lib/diff";

describe("versions of a regenerated answer", () => {
  const q = makeMsg("user", "Name a fruit");
  it("keeps the old answer as an earlier version instead of a stray message", () => {
    const a1 = { ...makeMsg("assistant", "Apple"), starred: true };
    const m = mergeMessages([q, a1], [q, makeMsg("assistant", "Banana")], 5);
    expect(m.map((x) => x.text)).toEqual(["Name a fruit", "Banana"]);
    expect(m[1]!.versions).toEqual([{ text: "Apple", at: 5 }]);
    expect(m[1]!.starred).toBe(true);
  });
  it("collects versions over several regenerations, oldest first, without doubles", () => {
    let m = mergeMessages([q, makeMsg("assistant", "Apple")], [q, makeMsg("assistant", "Banana")], 1);
    m = mergeMessages(m, [q, makeMsg("assistant", "Cherry")], 2);
    m = mergeMessages(m, [q, makeMsg("assistant", "Cherry")], 3);
    expect(m[1]!.text).toBe("Cherry");
    expect(m[1]!.versions!.map((v) => v.text)).toEqual(["Apple", "Banana"]);
  });
  it("leaves a normal longer chat alone", () => {
    const a = makeMsg("assistant", "Apple");
    const m = mergeMessages([q, a], [q, a, makeMsg("user", "another"), makeMsg("assistant", "Pear")]);
    expect(m.map((x) => x.text)).toEqual(["Name a fruit", "Apple", "another", "Pear"]);
    expect(m.some((x) => x.versions)).toBe(false);
  });
  it("shows what changed word by word", () => {
    expect(wordDiff("the quick brown fox", "the slow brown fox")).toEqual([{ t: "the ", k: "same" }, { t: "quick ", k: "del" }, { t: "slow ", k: "add" }, { t: "brown fox", k: "same" }]);
  });
});

import { relatedChats } from "../lib/related";
import type { Chat } from "../lib/model";
describe("related chats", () => {
  const ch = (id: string, t: string): Chat => ({ id, site: "claude", siteChatId: id, title: t, url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page", folderId: null, tags: [], pinned: false, messages: [makeMsg("user", t), makeMsg("assistant", t)] });
  const list = [ch("1", "postgres index slow query"), ch("2", "postgres vacuum index bloat"), ch("3", "banana bread recipe oven"), ch("4", "lisbon trip tram")];
  it("finds chats on the same topic and says which words they share", () => {
    const r = relatedChats(list[0]!, list);
    expect(r.map((x) => x.chat.id)).toEqual(["2"]);
    expect(r[0]!.shared).toContain("postgres");
  });
  it("never gives filler words as the reason", () => {
    const talk = [ch("a", "the assistant said this works, thanks for the sample"), ch("b", "the user said this works, thanks for the reply"), ...list];
    expect(relatedChats(talk[0]!, talk)).toEqual([]);
    for (const x of relatedChats(list[0]!, list)) expect(x.shared.some((w) => ["the", "works", "assistant", "user"].includes(w))).toBe(false);
  });
});
