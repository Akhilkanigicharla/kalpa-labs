// Address-bar search (lib/omnibox.ts): Chrome's descriptions are XML, so every title and passage is escaped and only
// the searched words are wrapped in <match>.
import { describe, expect, it } from "vitest";
import { defaultDescription, describe as describeHit, escapeXml, matchXml, type QuickHit, quickSearch, suggestions, target } from "../lib/omnibox";
import { VaultIndex } from "../lib/search";
import { corpus } from "./corpus";

const hit = (o: Partial<QuickHit> = {}): QuickHit => ({ chatId: "claude:abc", i: 3, title: "Sourdough <timing> & proof", site: "claude", at: Date.UTC(2026, 11, 3), snippet: "Proof it overnight in the fridge", url: "", terms: ["sourdough", "proof"], ...o });

describe("escaping for Chrome's XML descriptions", () => {
  it("escapes &, <, > and quotes, and drops characters XML cannot hold", () => {
    expect(escapeXml(`a & b <c> "d" 'e'`)).toBe("a &amp; b &lt;c&gt; &quot;d&quot; &apos;e&apos;");
    expect(escapeXml("bell\u0007 nul\u0000 ok")).toBe("bell nul ok");
    expect(escapeXml("తెలుగు हिंदी 🍞")).toBe("తెలుగు हिंदी 🍞");
  });
  it("wraps only the searched words in <match>, escaping inside and around them", () => {
    expect(matchXml("Fish & <chips> fish", ["fish"])).toBe("<match>Fish</match> &amp; &lt;chips&gt; <match>fish</match>");
    expect(matchXml("a<match>bb", ["bb"])).toBe("a&lt;match&gt;<match>bb</match>");   // a title cannot inject markup
  });
});

describe("one suggestion per chat", () => {
  it("title with matches, then the site and the date dimmed, then the passage", () => {
    const d = describeHit(hit());
    expect(d).toMatch(/^<match>Sourdough<\/match> &lt;timing&gt; &amp; <match>proof<\/match> <dim>· Claude · /);
    expect(d).toContain("<dim>–</dim> <match>Proof</match> it overnight");
    expect(d).not.toMatch(/<(?!\/?(match|dim)>)/);   // no tag but <match> and <dim>
  });
  it("contents are unique and never equal to what was typed (Chrome would drop the row)", () => {
    const { list, targets } = suggestions([hit(), hit({ chatId: "claude:def" }), hit({ title: "proof", site: "grok" })], "proof — Grok");
    expect(new Set(list.map((s) => s.content)).size).toBe(3);
    expect(list[1]!.content).toBe("Sourdough <timing> & proof — Claude (2)");
    expect(list[2]!.content).not.toBe("proof — Grok");
    expect(targets.get(list[1]!.content)?.chatId).toBe("claude:def");
  });
  it("Enter on a chat opens it at the message with the words kept; anything else searches", () => {
    const { list, targets } = suggestions([hit()], "sourdough");
    expect(target(list[0]!.content, targets, "sourdough fridge")).toBe("/vault.html?q=sourdough%20fridge#chat/claude%3Aabc/3");
    expect(target("cheap trip & more", targets, "x")).toBe("/vault.html?q=cheap%20trip%20%26%20more#search");
    expect(target("  ", targets, "")).toBe("/vault.html#search");
    expect(defaultDescription("a<b")).toBe("Search your saved AI chats for <match>a&lt;b</match>");
  });
});

describe("quick search over the vault", () => {
  const index = new VaultIndex(corpus());
  it("best chats first, one row each, at most five", () => {
    const r = quickSearch(index, "sourdough", 5);
    expect(r.length).toBeGreaterThan(0);
    expect(r.length).toBeLessThanOrEqual(5);
    expect(new Set(r.map((x) => x.chatId)).size).toBe(r.length);
    expect(r[0]!.title.toLowerCase()).toContain("sourdough");
    expect(r[0]!.terms).toContain("sourdough");
  });
  it("filters typed as words work here too, and nothing typed gives nothing", () => {
    expect(quickSearch(index, "refund from claude").every((x) => x.site === "claude")).toBe(true);
    expect(quickSearch(index, "   ")).toEqual([]);
  });
});
