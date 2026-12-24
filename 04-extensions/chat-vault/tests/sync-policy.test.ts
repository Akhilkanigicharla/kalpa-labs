// Account sync policy: ChatGPT, Claude and Gemini on in the bundled list, DeepSeek/Grok later, Perplexity/Copilot never;
// the remote list is strict data that can only turn sites off or slow them; a failed fetch keeps the last good list.
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { SITE_IDS } from "../lib/model";
import { CONNECTORS } from "../lib/sync/index";
import { BUNDLED, DEFAULT_GAP_MS, gapMs, MAX_POLICY_BYTES, mergePolicy, type PolicyCache, POLICY_STALE, POLICY_TTL, parsePolicy, policyFrom, refreshPolicy, siteAllowed } from "../lib/sync-policy";

const good = JSON.stringify({ version: 3, sites: { chatgpt: { allowed: false, note: "Paused while we check." }, claude: { allowed: true, minIntervalMs: 6000 }, gemini: { allowed: true } } });

describe("bundled policy", () => {
  it("allows ChatGPT, Claude and Gemini only, at about 2.5 s (Claude 4 s) between requests", () => {
    const p = policyFrom(undefined);
    expect(SITE_IDS.filter((s) => siteAllowed(p, s))).toEqual(["chatgpt", "claude", "gemini"]);
    expect([gapMs(p, "chatgpt"), gapMs(p, "claude"), gapMs(p, "gemini")]).toEqual([2500, 4000, 2500]);
  });
  it("keeps DeepSeek and Grok for later and Perplexity and Copilot off for good, with no connector for the last two", () => {
    expect([BUNDLED.sites.deepseek.availability, BUNDLED.sites.grok.availability]).toEqual(["later", "later"]);
    expect([BUNDLED.sites.perplexity.availability, BUNDLED.sites.copilot.availability]).toEqual(["never", "never"]);
    expect(CONNECTORS.perplexity).toBeUndefined();
    expect(CONNECTORS.copilot).toBeUndefined();
  });
});

describe("parsePolicy (strict data, never code)", () => {
  it("reads a well-formed list", () => {
    const p = parsePolicy(good)!;
    expect(p.version).toBe(3);
    expect(p.sites.chatgpt).toEqual({ allowed: false, note: "Paused while we check." });
    expect(p.sites.claude).toEqual({ allowed: true, minIntervalMs: 6000 });
  });
  it.each([
    ["not JSON", "allowed = true"],
    ["an array", "[]"],
    ["an unknown top-level key", JSON.stringify({ version: 1, sites: {}, script: "x" })],
    ["an unknown site", JSON.stringify({ version: 1, sites: { bard: { allowed: false } } })],
    ["a URL field", JSON.stringify({ version: 1, sites: { claude: { allowed: false, url: "https://x" } } })],
    ["a selector field", JSON.stringify({ version: 1, sites: { claude: { allowed: true, selector: ".x" } } })],
    ["allowed as text", JSON.stringify({ version: 1, sites: { claude: { allowed: "false" } } })],
    ["markup in a note", JSON.stringify({ version: 1, sites: { claude: { allowed: false, note: "<b>x</b>" } } })],
    ["a link in a note", JSON.stringify({ version: 1, sites: { claude: { allowed: false, note: "see https://evil.example" } } })],
    ["a long note", JSON.stringify({ version: 1, sites: { claude: { allowed: false, note: "x".repeat(201) } } })],
    ["a negative gap", JSON.stringify({ version: 1, sites: { claude: { allowed: true, minIntervalMs: -1 } } })],
    ["a fractional gap", JSON.stringify({ version: 1, sites: { claude: { allowed: true, minIntervalMs: 2.5 } } })],
    ["no version", JSON.stringify({ sites: {} })],
    ["version 0", JSON.stringify({ version: 0, sites: {} })],
    ["a list over 16 KB", JSON.stringify({ version: 1, sites: { claude: { allowed: false, note: "x".repeat(150) } } }) + " ".repeat(MAX_POLICY_BYTES)],
  ])("rejects %s", (_why, text) => { expect(parsePolicy(text)).toBeNull(); });
});

describe("mergePolicy (remote can only turn a site off or slow it)", () => {
  it("a remote 'allowed: true' never turns on a site the bundled list keeps off", () => {
    const m = mergePolicy(BUNDLED, parsePolicy(JSON.stringify({ version: 9, sites: Object.fromEntries(SITE_IDS.map((s) => [s, { allowed: true, minIntervalMs: 0 }])) })));
    expect(SITE_IDS.filter((s) => siteAllowed(m, s))).toEqual(["chatgpt", "claude", "gemini"]);
    expect(gapMs(m, "chatgpt")).toBe(2500);   // a 0 gap from the remote can't speed it up
  });
  it("turns a site off with its note; a site the remote list doesn't name is off too", () => {
    const m = mergePolicy(BUNDLED, parsePolicy(good));
    expect(siteAllowed(m, "chatgpt")).toBe(false);
    expect(m.sites.chatgpt.note).toBe("Paused while we check.");
    expect(siteAllowed(m, "claude")).toBe(true);
    expect(siteAllowed(m, "gemini")).toBe(true);
    const short = mergePolicy(BUNDLED, parsePolicy(JSON.stringify({ version: 2, sites: { claude: { allowed: true } } })));
    expect(SITE_IDS.filter((s) => siteAllowed(short, s))).toEqual(["claude"]);
  });
  it("can slow a site down, never speed it up", () => {
    expect(gapMs(mergePolicy(BUNDLED, parsePolicy(good)), "claude")).toBe(6000);
    expect(DEFAULT_GAP_MS).toBe(2500);
  });
});

describe("refreshPolicy and the stored list (at most every 12 h, fail closed)", () => {
  const harness = (resp: () => Promise<{ ok: boolean; status: number; text: () => Promise<string> }>, start?: PolicyCache) => {
    let cache = start, calls = 0, t = 10 * POLICY_STALE;
    const deps = { now: () => t, get: async () => { calls++; return resp(); }, load: async () => cache, save: async (c: PolicyCache) => { cache = c; } };
    return { deps, calls: () => calls, cache: () => cache, advance: (ms: number) => { t += ms; }, now: () => t };
  };
  it("fetches once, then not again for 12 hours", async () => {
    const x = harness(async () => ({ ok: true, status: 200, text: async () => good }));
    await refreshPolicy(x.deps);
    await refreshPolicy(x.deps);
    x.advance(POLICY_TTL - 1);
    await refreshPolicy(x.deps);
    expect(x.calls()).toBe(1);
    x.advance(2);
    await refreshPolicy(x.deps);
    expect(x.calls()).toBe(2);
  });
  it("keeps the last good list when the fetch fails or the list is bad", async () => {
    for (const resp of [async () => { throw new Error("offline"); }, async () => ({ ok: false, status: 503, text: async () => "" }), async () => ({ ok: true, status: 200, text: async () => "{bad" })]) {
      const last = parsePolicy(good)!;
      const start: PolicyCache = { fetchedAt: 0, goodAt: 10 * POLICY_STALE - 1000, remote: last };
      const y = harness(resp as never, start);
      const r = await refreshPolicy(y.deps);
      expect(r.cache.remote).toEqual(last);
      expect(r.cache.lastError).toBeTruthy();
      expect(siteAllowed(r.policy, "chatgpt")).toBe(false);
      expect(siteAllowed(r.policy, "claude")).toBe(true);
    }
  });
  it("with no list ever fetched, the bundled list stands", async () => {
    const x = harness(async () => { throw new Error("offline"); });
    const r = await refreshPolicy(x.deps);
    expect(siteAllowed(r.policy, "chatgpt")).toBe(true);
  });
  it("never replaces a newer list with an older one", async () => {
    const newer = { ...parsePolicy(good)!, version: 7 };
    const x = harness(async () => ({ ok: true, status: 200, text: async () => JSON.stringify({ version: 2, sites: { chatgpt: { allowed: true } } }) }), { fetchedAt: 0, remote: newer });
    const r = await refreshPolicy(x.deps);
    expect(r.cache.remote?.version).toBe(7);
    expect(siteAllowed(r.policy, "chatgpt")).toBe(false);
  });
  it("a list not refreshed for 7 days pauses every site", () => {
    const remote = parsePolicy(good)!;
    expect(siteAllowed(policyFrom({ fetchedAt: 0, goodAt: 1000, remote }, 1000 + POLICY_STALE - 1), "claude")).toBe(true);
    expect(SITE_IDS.filter((s) => siteAllowed(policyFrom({ fetchedAt: 0, goodAt: 1000, remote }, 1000 + POLICY_STALE + 1), s))).toEqual([]);
  });
  it("a stored list that no longer reads cleanly keeps every site off", () => {
    const p = policyFrom({ fetchedAt: 1, goodAt: Date.now(), remote: { version: 1, sites: { chatgpt: { allowed: "yes" } } } as never });
    expect(SITE_IDS.filter((s) => siteAllowed(p, s))).toEqual([]);
  });
});

describe("the kill-switch file our website serves (00-hq/site/chat-vault/sync-policy.json)", () => {
  const site = new URL("../../../00-hq/site/", import.meta.url);
  it("reads cleanly with the extension's own strict reader and turns nothing on that the bundle keeps off", () => {
    const text = readFileSync(new URL("chat-vault/sync-policy.json", site), "utf8");
    const p = parsePolicy(text);
    expect(p).not.toBeNull();
    const m = mergePolicy(BUNDLED, p);
    expect(SITE_IDS.filter((s) => siteAllowed(m, s))).toEqual(["chatgpt", "claude", "gemini"]);
  });
  it("is served with CORS open (the extension page holds no permission for our site) and a short cache", () => {
    const toml = readFileSync(new URL("netlify.toml", site), "utf8");
    const block = toml.slice(toml.indexOf('for = "/chat-vault/sync-policy.json"'));
    expect(block.slice(0, 300)).toContain('Access-Control-Allow-Origin = "*"');
    expect(block.slice(0, 300)).toContain("max-age=300");
  });
});
