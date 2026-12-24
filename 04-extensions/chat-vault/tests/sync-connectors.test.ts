// @vitest-environment happy-dom
// Each connector maps its site's answers (synthetic, in the documented shapes) to the vault's chat, keeps the branch the
// person last saw, links back to the chat, and pages the list to its end.
import { describe, expect, it } from "vitest";
import { chatgpt, mapChatGPTChat, mapChatGPTList } from "../lib/sync/chatgpt";
import { claude, mapClaudeChat, mapClaudeList } from "../lib/sync/claude";
import { gemini, geminiId, mapGeminiChat, mapGeminiList, pageTokens, rpcBody } from "../lib/sync/gemini";
import { Control, SignInNeeded, SiteChallenge } from "../lib/sync/rate";
import { type Connector, makeCtx } from "../lib/sync/types";
import { fakeClock } from "./fixtures/sync/clock";
import { batch, chatgptConv, chatgptList, claudeConv, claudeList, claudeOrgs, GEMINI_PAGE, geminiChat, geminiList } from "./fixtures/sync/sites";

const T = 1_766_000_000;
const json = (v: unknown) => new Response(JSON.stringify(v), { status: 200, headers: { "content-type": "application/json" } });
/** A context whose fetch answers from `route`; records every request. */
function ctxFor(origin: string, route: (path: string, init: RequestInit) => Response, doc: Document | null = null) {
  const calls: { path: string; init: RequestInit }[] = [];
  const ctx = makeCtx({ origin, clock: fakeClock().clock, control: new Control(), gapMs: 2500, doc,
    fetch: async (u, i) => { const p = new URL(u); calls.push({ path: p.pathname + p.search, init: i }); return route(p.pathname + p.search, i); } });
  return { ctx, calls };
}
const listAll = async (c: Connector, ctx: ReturnType<typeof ctxFor>["ctx"]) => { const out = []; for await (const page of c.list(ctx)) out.push(...page); return out; };

describe("ChatGPT", () => {
  it("maps the list and the conversation's shown branch", () => {
    const l = mapChatGPTList(chatgptList([{ id: "a1", at: T }], 1));
    expect(l.items[0]).toEqual({ id: "a1", title: "Chat a1", updatedAt: T * 1000, createdAt: (T - 100) * 1000 });
    const c = mapChatGPTChat("a1", chatgptConv("a1", T))!;
    expect(c.siteChatId).toBe("a1");
    expect(c.url).toBe("https://chatgpt.com/c/a1");
    expect(c.messages.map((m) => [m.role, m.text])).toEqual([["user", "Question in a1"], ["assistant", "The answer shown"]]);
  });
  it("reads the session token once, sends it only to chatgpt.com, and pages to the total", async () => {
    const ids = Array.from({ length: 60 }, (_, i) => ({ id: `c${i}`, at: T - i }));
    const { ctx, calls } = ctxFor("https://chatgpt.com", (p) => {
      if (p === "/api/auth/session") return json({ accessToken: "tok-123", user: { name: "x" } });
      const off = Number(new URLSearchParams(p.split("?")[1]).get("offset"));
      return json(chatgptList(ids.slice(off, off + 50), ids.length));
    });
    const all = await listAll(chatgpt, ctx);
    expect(all).toHaveLength(60);
    expect(calls.map((c) => c.path)).toEqual(["/api/auth/session", "/backend-api/conversations?offset=0&limit=50&order=updated", "/backend-api/conversations?offset=50&limit=50&order=updated"]);
    expect((calls[1]!.init.headers as Record<string, string>).authorization).toBe("Bearer tok-123");
    expect(ctx.memo.get("token")).toBe("tok-123");   // in this run's memory only
  });
  it("asks the person to sign in when the session has no token", async () => {
    const { ctx } = ctxFor("https://chatgpt.com", () => json({}));
    await expect(listAll(chatgpt, ctx)).rejects.toBeInstanceOf(SignInNeeded);
  });
  it("stops paging when the site ignores the offset", async () => {
    const { ctx, calls } = ctxFor("https://chatgpt.com", (p) => p.startsWith("/api") ? json({ accessToken: "t" }) : json(chatgptList(Array.from({ length: 50 }, (_, i) => ({ id: `x${i}`, at: T })), 500)));
    expect(await listAll(chatgpt, ctx)).toHaveLength(50);
    expect(calls).toHaveLength(3);
  });
});

describe("Claude", () => {
  it("maps the list and the branch ending at the current leaf, without thinking", () => {
    expect(mapClaudeList(claudeList([{ id: "u1", at: T }]))[0]).toEqual({ id: "u1", title: "Chat u1", updatedAt: T * 1000, createdAt: (T - 100) * 1000 });
    const c = mapClaudeChat(claudeConv("u1", T))!;
    expect(c.url).toBe("https://claude.ai/chat/u1");
    expect(c.messages.map((m) => [m.role, m.text])).toEqual([["user", "Hello from u1"], ["assistant", "Kept answer"], ["user", "Thanks"]]);
  });
  it("uses the chat workspace, pages with limit and offset, and lists newest first", async () => {
    const ids = Array.from({ length: 130 }, (_, i) => ({ id: `u${i}`, at: T - 1000 + i }));
    const { ctx, calls } = ctxFor("https://claude.ai", (p) => {
      if (p === "/api/organizations") return json(claudeOrgs);
      const off = Number(new URLSearchParams(p.split("?")[1]).get("offset"));
      return json(claudeList(ids.slice(off, off + 100)));
    });
    const all = await listAll(claude, ctx);
    expect(all).toHaveLength(130);
    expect(all[0]!.id).toBe("u129");
    expect(calls.map((c) => c.path)).toEqual(["/api/organizations", "/api/organizations/org-1/chat_conversations?limit=100&offset=0", "/api/organizations/org-1/chat_conversations?limit=100&offset=100"]);
    expect(calls.every((c) => c.init.credentials === "include")).toBe(true);
  });
  it("reads one chat at its tree address", async () => {
    const { ctx, calls } = ctxFor("https://claude.ai", (p) => p === "/api/organizations" ? json(claudeOrgs) : json(claudeConv("u1", T)));
    expect((await claude.read(ctx, { id: "u1", title: "", updatedAt: 0 }))?.messages).toHaveLength(3);
    expect(calls[1]!.path).toBe("/api/organizations/org-1/chat_conversations/u1?tree=True&rendering_mode=messages&render_all_tools=true");
  });
});

describe("Gemini", () => {
  it("reads the page's own values and the batchexecute answer", () => {
    expect(pageTokens(GEMINI_PAGE)).toEqual({ at: "AT-token-123", bl: "boq_assistant-bard-web-server_2026", sid: "-4242" });
    expect(rpcBody(batch("MaZiqc", [1, 2]), "MaZiqc")).toEqual([1, 2]);
    expect(() => rpcBody("<html>", "MaZiqc")).toThrow(SiteChallenge);
    expect(rpcBody(`)]}'\n\n40\n[["wrb.fr","hNvQHb",null,null,null,[5]]]\n`, "hNvQHb")).toBeNull();   // a deleted chat
    expect(() => rpcBody(`)]}'\n\n40\n[["wrb.fr","MaZiqc",null,null,null,[3]]]\n`, "MaZiqc")).toThrow(SiteChallenge);
    expect(geminiId("c_ABCdef0123456789")).toBe("abcdef0123456789");
    expect(geminiId("not an id")).toBe("");
  });
  it("maps the list and the chat, oldest turn first, with the kept answer and no image stand-ins", () => {
    const l = mapGeminiList(geminiList([{ id: "abcdef0123456789", at: T }], "next"));
    expect(l).toEqual({ items: [{ id: "abcdef0123456789", title: "Chat abcdef0123456789", updatedAt: T * 1000 + 500 }], next: "next" });
    const c = mapGeminiChat("abcdef0123456789", "Chat", geminiChat("abcdef0123456789", T), T * 1000)!;
    expect(c.url).toBe("https://gemini.google.com/app/abcdef0123456789");
    expect(c.messages.map((m) => m.text)).toEqual(["First question in abcdef0123456789", "First answer", "Second question", "Second answer"]);
  });
  it("lists pinned then other chats, following each page's token, with the page's values in the form", async () => {
    const doc = new DOMParser().parseFromString(GEMINI_PAGE, "text/html");
    const bodies: string[] = [];
    const { ctx, calls } = ctxFor("https://gemini.google.com", (_p, init) => {
      const f = new URLSearchParams(String(init.body));
      bodies.push(f.get("at") ?? "");
      const payload = JSON.parse(JSON.parse(f.get("f.req")!)[0][0][1]);
      const pinned = payload[2][0], token = payload[1];
      const inner = pinned ? geminiList([{ id: "aaaa0000aaaa0000", at: T }], null)
        : token ? geminiList([{ id: "cccc0000cccc0000", at: T - 20 }], null) : geminiList([{ id: "bbbb0000bbbb0000", at: T - 10 }], "page2");
      return new Response(batch("MaZiqc", inner), { status: 200, headers: { "content-type": "application/json; charset=utf-8" } });
    }, doc as unknown as Document);
    const all = await listAll(gemini, ctx);
    expect(all.map((i) => i.id)).toEqual(["aaaa0000aaaa0000", "bbbb0000bbbb0000", "cccc0000cccc0000"]);
    expect(new Set(bodies)).toEqual(new Set(["AT-token-123"]));
    expect(calls[0]!.path).toContain("/_/BardChatUi/data/batchexecute?rpcids=MaZiqc&source-path=%2Fapp&bl=boq_assistant-bard-web-server_2026");
    expect(calls[0]!.path).toContain("f.sid=-4242");
  });
  it("asks the person to sign in when the page has no session values", async () => {
    const doc = new DOMParser().parseFromString("<html></html>", "text/html");
    const { ctx, calls } = ctxFor("https://gemini.google.com", () => json({}), doc as unknown as Document);
    await expect(listAll(gemini, ctx)).rejects.toBeInstanceOf(SignInNeeded);
    expect(calls).toHaveLength(0);
  });
});
