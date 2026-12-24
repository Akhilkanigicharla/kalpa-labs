import "fake-indexeddb/auto";
import { unzipSync, strFromU8, strToU8, zipSync } from "fflate";
import { beforeEach, describe, expect, it } from "vitest";
import { lock, unlock } from "../lib/crypto";
import * as db from "../lib/db";
import { chatToHtml, chatToMarkdown, mdToHtml, safeName, vaultZip } from "../lib/export";
import { detect, importFile, toMs } from "../lib/importers";
import { type Chat, makeMsg, mergeMessages } from "../lib/model";
import { needsCheck, proState, validUnlockShape } from "../lib/pro";
import { dropChip, parseQuery, snippet, VaultIndex } from "../lib/search";
import { suggestTags } from "../lib/tags";

const NOW = Date.UTC(2026, 11, 19, 10, 0);   // Sat 19 Dec 2026
const chat = (id: string, title: string, msgs: [string, string][], extra: Partial<Chat> = {}): Chat => ({
  id: `chatgpt:${id}`, site: "chatgpt", siteChatId: id, title, url: `https://chatgpt.com/c/${id}`, createdAt: NOW - 864e5, updatedAt: NOW - 864e5, savedAt: NOW,
  source: "page", folderId: null, tags: [], pinned: false, messages: msgs.flatMap(([q, a]) => [makeMsg("user", q), makeMsg("assistant", a)]), ...extra,
});

describe("messages", () => {
  it("same text gives the same key, so a second save never doubles a message", () => {
    expect(makeMsg("user", "hi  there\n").key).toBe(makeMsg("user", "hi there").key);
    expect(makeMsg("user", "x").key).not.toBe(makeMsg("assistant", "x").key);
  });
  it("merge keeps stars, adds new turns, and keeps older turns a partial page no longer shows", () => {
    const a = makeMsg("user", "one"), b = { ...makeMsg("assistant", "two"), starred: true }, c = makeMsg("user", "three"), d = makeMsg("assistant", "four");
    expect(mergeMessages([a, b], [makeMsg("user", "one"), makeMsg("assistant", "two"), c, d]).map((m) => [m.text, !!m.starred])).toEqual([["one", false], ["two", true], ["three", false], ["four", false]]);
    expect(mergeMessages([a, b, c], [c, d]).map((m) => m.text)).toEqual(["one", "two", "three", "four"]);
    expect(mergeMessages([a, b], [c, d]).map((m) => m.text)).toEqual(["one", "two", "three", "four"]);
  });
});

describe("importers (official export files)", () => {
  it("ChatGPT: follows current_node through the tree and skips thinking parts", () => {
    const data = [{ conversation_id: "c1", title: "Tea", create_time: 1765000000, update_time: 1765000100, current_node: "n3", mapping: {
      root: { id: "root", children: ["n1"] },
      n1: { id: "n1", parent: "root", children: ["n2", "nX"], message: { author: { role: "user" }, content: { content_type: "text", parts: ["best tea?"] }, create_time: 1765000000 } },
      nX: { id: "nX", parent: "n1", children: [], message: { author: { role: "assistant" }, content: { content_type: "text", parts: ["old branch"] } } },
      n2: { id: "n2", parent: "n1", children: ["n3"], message: { author: { role: "assistant" }, content: { content_type: "thoughts", thoughts: [] } } },
      n3: { id: "n3", parent: "n2", children: [], message: { author: { role: "assistant" }, content: { content_type: "text", parts: ["Darjeeling"] }, create_time: 1765000050 } },
    } }];
    const r = detect(data)!;
    expect(r.format).toBe("ChatGPT");
    expect(r.chats[0]!.messages.map((m) => m.text)).toEqual(["best tea?", "Darjeeling"]);
    expect(r.chats[0]!.url).toBe("https://chatgpt.com/c/c1");
    expect(r.chats[0]!.createdAt).toBe(1765000000000);
  });
  it("Claude: text parts and artifacts, thinking left out", () => {
    const r = detect([{ uuid: "u1", name: "Poem", created_at: "2026-12-01T10:00:00Z", chat_messages: [
      { sender: "human", text: "a poem", created_at: "2026-12-01T10:00:00Z" },
      { sender: "assistant", text: "", content: [{ type: "thinking", thinking: "hmm" }, { type: "text", text: "Here:" }, { type: "tool_use", name: "artifacts", input: { title: "Poem", language: "markdown", content: "roses" } }] },
    ] }])!;
    expect(r.format).toBe("Claude");
    expect(r.chats[0]!.messages[1]!.text).toBe("Here:\n\n**Poem**\n\n```markdown\nroses\n```");
  });
  it("Gemini Takeout: groups prompts by chat address, html answers to text", () => {
    const r = detect([
      { header: "Gemini Apps", title: "Prompted what is UPI", time: "2026-12-02T10:00:00Z", safeHtmlItem: [{ html: "<p>Unified &amp; instant</p>" }], details: [{ url: "https://gemini.google.com/app/45bd2711b4130be8" }] },
      { header: "Gemini Apps", title: "Prompted and NEFT?", time: "2026-12-02T10:01:00Z", safeHtmlItem: [{ html: "<p>Batch</p>" }], details: [{ url: "https://gemini.google.com/app/45bd2711b4130be8" }] },
      { header: "Gemini Apps", title: "Created a Gem", time: "2026-12-02T10:02:00Z" },
    ])!;
    expect(r.chats).toHaveLength(1);
    expect(r.chats[0]!.messages.map((m) => m.text)).toEqual(["what is UPI", "Unified & instant", "and NEFT?", "Batch"]);
  });
  it("DeepSeek, Grok and Perplexity", () => {
    expect(detect([{ id: "d1", title: "t", inserted_at: "2026-12-01T00:00:00Z", mapping: { root: { id: "root", parent: null, children: ["1"], message: null }, 1: { id: "1", parent: "root", children: [], message: { fragments: [{ type: "REQUEST", content: "q" }, { type: "THINK", content: "x" }, { type: "RESPONSE", content: "a" }] } } } }])!.chats[0]!.messages.map((m) => m.text)).toEqual(["q", "a"]);
    expect(detect({ conversations: [{ conversation: { id: "g1", title: "G" }, responses: [{ response: { sender: "human", message: "hey", create_time: { $date: "2026-12-01T00:00:00Z" } } }, { response: { sender: "assistant", message: "yo", create_time: { $date: "2026-12-01T00:00:01Z" } } }] }] })!.format).toBe("Grok");
    expect(detect({ conversations: [{ context_uuid: "p1", context_title: "P", entries: [{ query: "q", answer: "a" }] }] })!.chats[0]!.messages).toHaveLength(2);
  });
  it("zip files: every json inside is read, other files ignored, bad json skipped", () => {
    const zip = zipSync({ "conversations.json": strToU8(JSON.stringify([{ uuid: "u", name: "n", chat_messages: [{ sender: "human", text: "hi" }] }])), "photo.png": new Uint8Array([1, 2]), "broken.json": strToU8("{oops") });
    const r = importFile("export.zip", zip);
    expect(r.chats).toHaveLength(1);
    expect(r.skipped).toBe(1);
    expect(importFile("x.json", strToU8("[1,2]")).chats).toHaveLength(0);
  });
  it("times in seconds, ms, ISO and {$date}", () => {
    expect(toMs(1765000000)).toBe(1765000000000);
    expect(toMs(1765000000000)).toBe(1765000000000);
    expect(toMs("2026-12-01T00:00:00Z")).toBe(Date.UTC(2026, 11, 1));
    expect(toMs({ $date: "2026-12-01T00:00:00Z" })).toBe(Date.UTC(2026, 11, 1));
    expect(toMs("nonsense")).toBe(0);
  });
});

describe("search", () => {
  it("reads sites, code, dates and stars out of plain words, as removable chips", () => {
    const p = parseQuery("python error from claude last week with code", NOW);
    expect(p.text).toBe("python error");
    expect(p.filters.sites).toEqual(["claude"]);
    expect(p.filters.code).toBe(true);
    expect(p.chips.map((c) => c.label)).toEqual(["Claude", "Has code", "Last week"]);
    expect(p.filters.from).toBeLessThan(p.filters.to!);
    expect(dropChip("python error from claude last week with code", p.chips[0]!)).toBe("python error last week with code");
    // a bare site name stays a search word; "in march" is a date, not a site
    expect(parseQuery("claude api pricing", NOW).filters.sites).toEqual([]);
    const m = parseQuery("budget in march", NOW);
    expect(m.text).toBe("budget");
    expect(m.chips[0]!.label).toBe("March 2026");
    expect(parseQuery("notes in december", Date.UTC(2026, 2, 5)).chips[0]!.label).toBe("December 2025");
  });
  it("finds a message by its words, with typos, and shows the prompt with the answer", () => {
    const idx = new VaultIndex([
      chat("a", "Sorting", [["how to sort a list in python", "Use sorted(xs) or xs.sort()"]]),
      chat("b", "Trip plan", [["plan Hyderabad trip", "Visit Charminar and Golconda"]], { site: "claude", id: "claude:b" }),
    ]);
    const h = idx.search("golconda");
    expect(h).toHaveLength(1);
    expect(h[0]!.prompt).toBe("plan Hyderabad trip");
    expect(h[0]!.answer).toContain("Charminar");
    expect(idx.search("charmnar")[0]?.chat.siteChatId).toBe("b");   // typo
    expect(idx.search("sort", parseQuery("from claude", NOW).filters)).toHaveLength(0);
    expect(idx.search("", parseQuery("from claude", NOW).filters)).toHaveLength(1);
    idx.remove("claude:b");
    expect(idx.search("golconda")).toHaveLength(0);
  });
  it("snippets show plain words, not Markdown marks", () => {
    expect(snippet("**Day 1**\n- Morning: `sorted()` and **lunch**\n## Notes", [])).toBe("Day 1 Morning: sorted() and lunch Notes");
  });
  it("snippets centre on the match", () => {
    const s = snippet(`${"a ".repeat(200)}needle here ${"b ".repeat(200)}`, ["needle"], 60);
    expect(s).toContain("needle");
    expect(s.startsWith("…")).toBe(true);
  });
  it("2,000 chats index and search fast enough", () => {
    const chats = Array.from({ length: 2000 }, (_, i) => chat(`c${i}`, `Chat ${i}`, Array.from({ length: 6 }, (_, j) => [`question ${i} ${j} about topic${i % 50}`, `answer ${i} ${j} with detail${j} ${"lorem ipsum ".repeat(20)}`] as [string, string])));
    const t0 = performance.now();
    const idx = new VaultIndex(chats);
    const t1 = performance.now();
    const hits = idx.search("topic7 detail3");
    const t2 = performance.now();
    expect(hits.length).toBeGreaterThan(0);
    console.log(`index 2,000 chats / 24,000 messages: ${Math.round(t1 - t0)} ms, search: ${Math.round(t2 - t1)} ms`);
    expect(t2 - t1).toBeLessThan(500);
  });
});

describe("exports", () => {
  const c = chat("x", 'Title: "quotes" / slash', [["show code", "```js\nconsole.log(1)\n```"]], { tags: ["js"] });
  it("markdown has valid front-matter and both turns", () => {
    const md = chatToMarkdown(c);
    expect(md).toMatch(/^---\ntitle: "Title: \\"quotes\\" \/ slash"\nsite: ChatGPT\n/);
    expect(md).toContain('tags: ["js"]');
    expect(md).toContain("## You\n\nshow code");
    expect(md).toContain("```js\nconsole.log(1)\n```");
  });
  it("the printable page escapes everything and allows only http(s) links", () => {
    expect(mdToHtml("<script>x</script> [a](javascript:alert(1)) [b](https://ok.com)")).not.toContain("<script>");
    expect(mdToHtml("[a](javascript:alert(1))")).not.toContain("href=\"javascript");
    expect(mdToHtml("[b](https://ok.com)")).toContain('<a href="https://ok.com"');
    expect(chatToHtml(c)).toContain("<pre><code data-lang=\"js\">console.log(1)</code></pre>");
  });
  it("file names are safe on every system and the zip keeps folders", () => {
    expect(safeName('a/b:c*?"<>|')).toBe("a b c");
    expect(safeName("CON")).toBe("chat CON");
    const z = unzipSync(vaultZip([c, { ...c, id: "chatgpt:y", folderId: "f1" }], [{ id: "f1", name: "Work", createdAt: 0 }]));
    const names = Object.keys(z);
    expect(names.some((n) => n.startsWith("SearchMyAIChats/No folder/"))).toBe(true);
    expect(names.some((n) => n.startsWith("SearchMyAIChats/Work/"))).toBe(true);
    expect(strFromU8(z["SearchMyAIChats/README.md"]!)).toContain("2 chats");
  });
});

describe("locked backups", () => {
  it("round trip, wrong passphrase, changed file, short passphrase", async () => {
    const f = await lock("secret chats", "correct horse battery", 100_000);
    expect(f.data).not.toContain("secret");
    expect(await unlock(f, "correct horse battery")).toBe("secret chats");
    await expect(unlock(f, "wrong passphrase!!")).rejects.toThrow("wrong-pass");
    await expect(unlock({ ...f, data: `${f.data[0] === "A" ? "B" : "A"}${f.data.slice(1)}` }, "correct horse battery")).rejects.toThrow("wrong-pass");
    await expect(lock("x", "short")).rejects.toThrow("weak-pass");
  });
});

describe("smart tags", () => {
  it("suggests the chat's own topic words, not common ones", () => {
    const t = suggestTags([
      chat("1", "Kubernetes ingress", [["kubernetes ingress nginx setup", "Configure the kubernetes ingress controller with nginx annotations"]]),
      chat("2", "Biryani recipe", [["hyderabadi biryani recipe", "Marinate mutton for biryani overnight; dum cook the biryani"]]),
    ]);
    expect(t.get("chatgpt:1")).toContain("kubernetes");
    expect(t.get("chatgpt:2")).toContain("biryani");
    expect(t.get("chatgpt:2")).not.toContain("the");
  });
});

describe("pro state (no network)", () => {
  const unlock_ = { item: "chatvault", pid: "pay_ABCDEF123", exp: NOW + 10 * 864e5, sig: "a".repeat(64) };
  it("only a well-formed, confirmed, unexpired unlock is Pro; 7 days offline grace", () => {
    expect(validUnlockShape(unlock_)).toBe(true);
    expect(validUnlockShape({ ...unlock_, item: "photo" })).toBe(false);
    expect(proState(null).pro).toBe(false);
    expect(proState({ unlock: unlock_, checkedAt: NOW, ok: true }, NOW).pro).toBe(true);
    expect(proState({ unlock: unlock_, checkedAt: NOW, ok: false }, NOW).pro).toBe(false);
    expect(proState({ unlock: unlock_, checkedAt: NOW - 8 * 864e5, ok: true }, NOW).reason).toBe("check-due");
    expect(proState({ unlock: unlock_, checkedAt: NOW, ok: true }, unlock_.exp + 1).reason).toBe("ended");
    expect(needsCheck({ unlock: unlock_, checkedAt: NOW - 2 * 864e5, ok: true }, NOW)).toBe(true);
    // $9.99 once abroad: the server signs exp 0, and Pro never ends (still checked against the server like any unlock)
    const life = { ...unlock_, exp: 0 };
    expect(validUnlockShape(life)).toBe(true);
    const st = proState({ unlock: life, checkedAt: NOW, ok: true }, NOW + 50 * 365 * 864e5 - 1);
    expect(proState({ unlock: life, checkedAt: NOW, ok: true }, NOW)).toEqual({ pro: true, endsAt: null, reason: "active" });
    expect(st.reason).toBe("check-due");
    expect(validUnlockShape({ ...unlock_, exp: -1 })).toBe(false);
  });
});

describe("vault database", () => {
  beforeEach(async () => { db._reset(); indexedDB.deleteDatabase(db.DB_NAME); });
  it("saving twice merges, keeps folder and stars; trash and undo; restore merges", async () => {
    const inc = { site: "claude" as const, siteChatId: "z", title: "T", url: "https://claude.ai/chat/z", messages: [makeMsg("user", "q"), makeMsg("assistant", "a")] };
    const first = await db.saveChat(inc, "page", NOW);
    expect(first.created).toBe(true);
    const f = await db.addFolder("Work");
    await db.updateChat("claude:z", { folderId: f.id });
    await db.starMessage("claude:z", inc.messages[1]!.key, true);
    const second = await db.saveChat({ ...inc, messages: [...inc.messages, makeMsg("user", "q2")] }, "page", NOW + 1);
    expect(second.created).toBe(false);
    expect(second.added).toBe(1);
    expect(second.chat.folderId).toBe(f.id);
    expect(second.chat.messages[1]!.starred).toBe(true);
    expect(await db.trashChats(["claude:z"])).toBe(1);
    expect(await db.allChats()).toHaveLength(0);
    expect(await db.undoTrash(["claude:z"])).toBe(1);
    const dump = await db.dump();
    await db.removeFolder(f.id);
    expect((await db.getChat("claude:z"))!.folderId).toBeNull();
    const r = await db.restoreDump(dump);
    expect(r.chats).toBe(1);
    await expect(db.restoreDump({ kind: "nope" } as never)).rejects.toThrow("not-a-backup");
  });
});
