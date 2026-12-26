// @vitest-environment happy-dom
// Saved-page tests for every site reader. The markup follows the selectors gathered on 19 Dec 2026
// (research/site-selectors-2026-12-19.md). They prove our reader logic; live pages can still change, so each release is
// also checked by hand on the real sites (HANDOVER.md).
import { describe, expect, it } from "vitest";
import { toMarkdown } from "../lib/md";
import { extract, SITES, siteFor } from "../lib/sites";

const page = (html: string, title = "") => {
  document.title = title;
  document.body.innerHTML = html;
  return document;
};
const ok = (r: ReturnType<typeof extract>) => { if (!r.ok) throw new Error(`not ok: ${r.reason}`); return r.chat; };

describe("markdown from a message", () => {
  it("keeps code with its language, lists, links, bold and tables, and drops buttons", () => {
    const d = page(`<div id="m"><p>Use <strong>this</strong> and <a href="https://example.com/doc">the docs</a>.</p>
      <ul><li>one</li><li>two</li></ul><pre><code class="language-python">def f(x):\n    return x  # keep indent\n\n\nprint(f(1))</code></pre>
      <button>Copy</button><table><tr><th>a</th><th>b</th></tr><tr><td>1</td><td>2</td></tr></table></div>`);
    const md = toMarkdown(d.getElementById("m")!);
    expect(md).toContain("Use **this** and [the docs](https://example.com/doc).");
    expect(md).toContain("- one\n- two");
    expect(md).toContain("```python\ndef f(x):\n    return x  # keep indent\n\n\nprint(f(1))\n```");
    expect(md).toContain("| a | b |\n| --- | --- |\n| 1 | 2 |");
    expect(md).not.toContain("Copy");
  });
  it("reads a code language from a header label when there is no class", () => {
    const d = page(`<div id="m"><div class="md-code-block"><div class="md-code-block-banner"><span>rust</span></div><pre>fn main() {}</pre></div></div>`);
    expect(toMarkdown(d.getElementById("m")!)).toContain("```rust\nfn main() {}\n```");
  });
});

describe("site readers", () => {
  it("ChatGPT: roles from data-message-author-role, title without the suffix", () => {
    const d = page(`<main><div data-message-author-role="user">How do I sort a list?</div>
      <div data-message-author-role="assistant"><div class="markdown prose"><p>Use <code>sorted()</code>:</p><pre><code class="language-python">sorted(xs)</code></pre></div></div></main>`, "Sorting lists - ChatGPT");
    const c = ok(extract(d, "https://chatgpt.com/c/abc-123?x=1"));
    expect(c.site).toBe("chatgpt");
    expect(c.siteChatId).toBe("abc-123");
    expect(c.title).toBe("Sorting lists");
    expect(c.messages.map((m) => m.role)).toEqual(["user", "assistant"]);
    expect(c.messages[1]!.code).toEqual([{ lang: "python", code: "sorted(xs)" }]);
  });
  it("ChatGPT November 2026 layout: search units give the roles; a hidden earlier chat is left out", () => {
    const d = page(`<div hidden><div data-turn-key="old-1"><div data-content-search-unit-key="old-1:user">An older chat that is only hidden</div></div></div>
      <main><div data-turn-key="t1"><div data-content-search-unit-key="m1:user"><span class="sr-only">You said:</span>How do I reverse a string?</div></div>
      <div data-turn-key="t2"><div data-content-search-unit-key="m2:assistant"><h5 class="sr-only">ChatGPT said:</h5><div data-assistant-markdown><p>Use slicing:</p><pre><code class="language-python">s[::-1]</code></pre></div></div></div></main>`, "Reverse a string - ChatGPT");
    const c = ok(extract(d, "https://chatgpt.com/c/new-layout-1"));
    expect(c.messages.map((m) => m.role)).toEqual(["user", "assistant"]);
    expect(c.messages[0]!.text).toBe("How do I reverse a string?");
    expect(c.messages[1]!.text).not.toContain("ChatGPT said");
    expect(c.messages[1]!.code).toEqual([{ lang: "python", code: "s[::-1]" }]);
    expect(c.messages.some((m) => m.text.includes("older chat"))).toBe(false);
  });
  it("ChatGPT older layout: a hidden earlier chat is left out too", () => {
    const d = page(`<div style="display: none"><div data-message-author-role="user">Hidden old question</div></div>
      <div data-message-author-role="user">Visible question</div><div data-message-author-role="assistant"><div class="markdown"><p>Visible answer</p></div></div>`, "Q - ChatGPT");
    const c = ok(extract(d, "https://chatgpt.com/c/old-layout-2"));
    expect(c.messages.map((m) => m.text)).toEqual(["Visible question", "Visible answer"]);
  });
  it("Claude: the current thinking status block is left out", () => {
    const d = page(`<div data-testid="user-message">Plan my week</div>
      <div data-testid="assistant-message"><div data-cds="TurnStatus">Thought for 12 seconds</div><div class="font-claude-response"><p>Here is a plan.</p></div></div>`, "Week - Claude");
    const c = ok(extract(d, "https://claude.ai/chat/turnstatus-1"));
    expect(c.messages[1]!.text).toBe("Here is a plan.");
  });
  it("Gemini: the thoughts block and hidden labels are left out", () => {
    const d = page(`<user-query><div class="query-text">Tallest mountain?</div></user-query>
      <model-response><message-content><div class="markdown"><model-thoughts>Thinking about mountains</model-thoughts><span class="cdk-visually-hidden">Gemini said</span><p>Mount Everest.</p></div></message-content></model-response>`, "Gemini");
    const c = ok(extract(d, "https://gemini.google.com/app/45bd2711b4130be9"));
    expect(c.messages[1]!.text).toBe("Mount Everest.");
  });
  it("Copilot: data-content turns when the group classes are gone", () => {
    const d = page(`<div data-content="user-message">Translate hello</div><div data-content="ai-message"><p>Hola</p></div>`, "Copilot");
    const c = ok(extract(d, "https://copilot.microsoft.com/chats/abc123"));
    expect(c.messages.map((m) => [m.role, m.text])).toEqual([["user", "Translate hello"], ["assistant", "Hola"]]);
  });
  it("ChatGPT inside a custom GPT and a team workspace address", () => {
    expect(SITES[0]!.chatId(new URL("https://chatgpt.com/g/g-abc/c/xyz"))).toBe("xyz");
    expect(SITES[0]!.chatId(new URL("https://chatgpt.com/"))).toBeNull();
  });
  it("Claude: user and assistant test ids, outermost only", () => {
    const d = page(`<div data-testid="user-message">Write a haiku</div>
      <div data-testid="assistant-message"><div class="font-claude-response"><p>Leaves fall slowly down</p></div></div>`, "Haiku - Claude");
    const c = ok(extract(d, "https://claude.ai/chat/1f2e"));
    expect(c.messages).toHaveLength(2);
    expect(c.messages[1]!.text).toBe("Leaves fall slowly down");
    expect(c.title).toBe("Haiku");
  });
  it("Gemini: user-query and model-response elements", () => {
    const d = page(`<user-query><div class="query-text">capital of India?</div></user-query>
      <model-response><message-content><div class="markdown">New Delhi</div></message-content></model-response>`, "Gemini");
    const c = ok(extract(d, "https://gemini.google.com/app/45bd2711b4130be8"));
    expect(c.messages.map((m) => [m.role, m.text])).toEqual([["user", "capital of India?"], ["assistant", "New Delhi"]]);
    expect(c.title).toBe("capital of India?");   // page title is only "Gemini", so the first prompt names it
  });
  it("DeepSeek: answer without the thinking block", () => {
    const d = page(`<div class="ds-message">2+2?</div>
      <div class="ds-message"><div class="ds-think-content"><div class="ds-markdown">let me think</div></div><div class="ds-markdown"><p>4</p></div></div>`, "Maths - DeepSeek");
    const c = ok(extract(d, "https://chat.deepseek.com/a/chat/s/77aa"));
    expect(c.messages.map((m) => m.text)).toEqual(["2+2?", "4"]);
  });
  it("Grok: data-testid turns", () => {
    const d = page(`<div data-testid="user-message">hello</div><div data-testid="assistant-message"><div class="response-content-markdown">hi there</div></div>`, "Greeting - Grok");
    expect(ok(extract(d, "https://grok.com/c/0123abcd-0000-0000-0000-000000000000")).messages).toHaveLength(2);
  });
  it("Perplexity: query and markdown content", () => {
    const d = page(`<div class="max-w-threadContentWidth"><h1 class="group/query">best tea in Darjeeling</h1>
      <div id="markdown-content-0"><div class="prose"><p>First flush teas…</p></div></div></div>`, "best tea in Darjeeling | Perplexity");
    const c = ok(extract(d, "https://www.perplexity.ai/search/best-tea-abc"));
    expect(c.messages.map((m) => m.role)).toEqual(["user", "assistant"]);
  });
  it("Copilot: group/user-message and group/ai-message", () => {
    const d = page(`<div class="group/user-message"><div data-content="user-message">plan a trip</div></div>
      <div class="group/ai-message"><div class="group/ai-message-item"><p>Day 1: Hyderabad</p></div></div>`, "Microsoft Copilot: Trip");
    const c = ok(extract(d, "https://copilot.microsoft.com/chats/aHBLj7bsmE"));
    expect(c.messages.map((m) => m.text)).toEqual(["plan a trip", "Day 1: Hyderabad"]);
    expect(c.title).toBe("Trip");
  });
  it("refuses other sites, pages that are not a chat, and empty pages", () => {
    expect(extract(page("<p>x</p>"), "https://example.com/c/1")).toEqual({ ok: false, reason: "not-a-site" });
    expect(extract(page("<p>x</p>"), "https://chatgpt.com/")).toEqual({ ok: false, reason: "no-chat" });
    expect(extract(page("<p>nothing</p>"), "https://claude.ai/chat/x")).toEqual({ ok: false, reason: "empty" });
    expect(siteFor("CLAUDE.AI")?.id).toBe("claude");
  });

  it("ChatGPT turn sections without data-turn: role from the hidden heading", () => {
    const d = page(`<main><section data-testid="conversation-turn-1"><h4 class="sr-only">You said:</h4><div class="whitespace-pre-wrap">What is 2+2?</div></section>
      <section data-testid="conversation-turn-2"><h4 class="sr-only">ChatGPT said:</h4><div class="markdown"><p>It is 4.</p></div></section></main>`, "Maths - ChatGPT");
    const c = ok(extract(d, "https://chatgpt.com/c/s1"));
    expect(c.messages.map((m) => [m.role, m.text])).toEqual([["user", "What is 2+2?"], ["assistant", "It is 4."]]);
  });
  it("Claude: thinking block left out, artifact kept as one line, page untouched", () => {
    const d = page(`<div data-testid="user-message">Write a poem</div><div class="font-claude-response"><div class="transition-all">Thinking about rhyme…</div>
      <div><div class="grid-cols-1"><p>Here it is.</p></div></div><div class="pt-3 pb-3"><div class="artifact-block-cell">Rain poem</div></div></div>`, "Poem - Claude");
    const c = ok(extract(d, "https://claude.ai/chat/abc"));
    expect(c.messages[1]!.text).toContain("Here it is.");
    expect(c.messages[1]!.text).toContain("(Artifact: Rain poem)");
    expect(c.messages[1]!.text).not.toContain("Thinking");
    expect(d.querySelector(".transition-all")).not.toBeNull();
  });
  it("hashtags in a chat title become tags; numbers-only ones are dropped", () => {
    const d = page(`<main><div data-message-author-role="user">Plan</div><div data-message-author-role="assistant"><div class="markdown"><p>Ok</p></div></div></main>`, "#work #250731 Q3 plan - ChatGPT");
    const c = ok(extract(d, "https://chatgpt.com/c/t1"));
    expect(c.title).toBe("Q3 plan");
    expect(c.tags).toEqual(["work"]);
  });
});

describe("save everything (artifacts, canvas, images, sources)", () => {
  it("keeps Perplexity sources and web images, not its own links or icons", () => {
    const d = page(`<div class="group/query"><span class="whitespace-pre-line">best sql book</span></div>
      <div id="markdown-content-1"><div class="prose"><p>Try this <a href="https://example.org/sql">SQL Guide</a> and <a href="https://www.perplexity.ai/x">more</a>.
      <a href="https://example.org/sql">dup</a> <a href="javascript:alert(1)">bad</a></p><img src="https://cdn.example.org/cover.png" alt="Book cover">
      <img src="https://ex.org/fav.ico" width="16" height="16"><img src="blob:https://x/1" alt="made"></div></div>`, "SQL - Perplexity");
    const c = ok(extract(d, "https://www.perplexity.ai/search/abc"));
    const parts = c.messages.find((m) => m.role === "assistant")!.parts!;
    expect(parts.filter((p) => p.kind === "citation").map((p) => p.url)).toEqual(["https://example.org/sql"]);
    expect(parts.filter((p) => p.kind === "image").map((p) => p.url ?? p.text?.slice(0, 4))).toEqual(["https://cdn.example.org/cover.png", "Made"]);
  });
  it("keeps a Claude artifact's name, and its code when the panel is open", () => {
    const d = page(`<div data-testid="user-message">make a game</div>
      <div class="font-claude-response"><p>Here you go</p><div class="artifact-block-cell"><div class="leading-tight">Snake game</div><div>Click to open</div></div></div>
      <div data-testid="artifact-view"><h2>Snake game</h2><pre><code class="language-html">&lt;canvas id="c"&gt;&lt;/canvas&gt;</code></pre></div>`, "Game - Claude");
    const c = ok(extract(d, "https://claude.ai/chat/123"));
    const art = c.messages.find((m) => m.role === "assistant")!.parts!.find((p) => p.kind === "artifact")!;
    expect(art.title).toBe("Snake game");
    expect(art.text).toContain('<canvas id="c">');
    expect(art.lang).toBe("html");
  });
  it("drops malformed parts that arrive from a page", async () => {
    const { cleanParts, partsToMarkdown } = await import("../lib/parts");
    expect(cleanParts([{ kind: "image", url: "http://x.com/a.png" }, { kind: "evil", text: "x" }, { kind: "citation", title: "A", url: "https://a.com/" }, null])).toEqual([{ kind: "citation", title: "A", url: "https://a.com/" }]);
    expect(cleanParts("nope")).toBeUndefined();
    expect(partsToMarkdown([{ kind: "artifact", title: "T", text: "x=1", lang: "py" }, { kind: "citation", title: "A", url: "https://a.com/" }])).toBe("**Artifact: T**\n\n```py\nx=1\n```\n\nSources:\n\n1. [A](https://a.com/)");
  });
});
