// Each site's official export file, as it is shaped in 2026, read into chats that link back to the chat on the site.
// Files: tests/fixtures/exports (sources and licences in its README).
import { readFileSync } from "node:fs";
import { zipSync, strToU8 } from "fflate";
import { describe, expect, it } from "vitest";
import { importFile } from "../lib/import-files";
import { csvRows } from "../lib/importers";

const fx = (n: string) => new Uint8Array(readFileSync(new URL(`./fixtures/exports/${n}`, import.meta.url)));
const read = (n: string) => importFile(n, fx(n));
const roles = (c: { messages: { role: string }[] }) => c.messages.map((m) => m.role[0]).join("");

describe("official exports, 2026 shapes", () => {
  it("ChatGPT: a real (cleaned) export, every chat with its chatgpt.com/c/ link", () => {
    const r = read("chatgpt-real.json");
    expect(r.format).toBe("ChatGPT");
    expect(r.chats.length).toBeGreaterThan(2);
    for (const c of r.chats) {
      expect(c.url).toBe(`https://chatgpt.com/c/${c.siteChatId}`);
      expect(c.messages[0]!.role).toBe("user");
      expect(c.messages.length).toBeGreaterThan(1);
    }
  });
  it("ChatGPT: split files (conversations-000.json, -001.json) and the manifest, in one zip", () => {
    const zip = zipSync({
      "export/conversations-000.json": fx("chatgpt-dfir.json"), "export/conversations-001.json": fx("chatgpt-dfir-001.json"),
      "export/export_manifest.json": fx("chatgpt-manifest.json"), "export/conversations-002.json": fx("chatgpt-bruhs.json"),
      "export/user.json": strToU8('{"id":"u"}'), "export/chat.html": strToU8("<html></html>"), "export/file-abc.png": new Uint8Array([1, 2]),
    });
    const r = importFile("export.zip", zip);
    expect(r.format).toBe("ChatGPT");
    expect(r.skipped).toBe(0);
    const ids = r.chats.map((c) => c.siteChatId);
    expect(ids).toContain("conv-gpt-0003");   // from the second split file
    expect(ids).toContain("conv-lisbon-a");
    const split = r.chats.find((c) => c.siteChatId === "conv-gpt-0003")!;
    expect(split.messages.map((m) => m.text)).toEqual(["Summarize this ticket", "The ticket asks for a rollback."]);
  });
  it("Claude: messages put back in order by parent_message_uuid, link to claude.ai/chat/", () => {
    const r = read("claude-bruhs.json");
    expect(r.format).toBe("Claude");
    for (const c of r.chats) {
      expect(c.url).toBe(`https://claude.ai/chat/${c.siteChatId}`);
      expect(c.messages[0]!.role).toBe("user");
      expect(roles(c)).not.toMatch(/uu|aa/);
    }
    const dfir = read("claude-dfir.json");
    expect(dfir.chats[0]!.messages[0]!.text).toBe("Find the top IPs in this log");
  });
  it("Claude: the small download list (manifest.json) is recognised and explained, not counted as a failure", () => {
    const r = read("claude-manifest.json");
    expect(r.chats).toHaveLength(0);
    expect(r.skipped).toBe(0);
    expect(r.hints).toEqual(["claude-manifest"]);
  });
  it("DeepSeek: the newest branch, thinking left out, link to chat.deepseek.com", () => {
    const r = read("deepseek-dfir.json");
    expect(r.format).toBe("DeepSeek");
    const c = r.chats[0]!;
    expect(c.url).toBe("https://chat.deepseek.com/a/chat/s/ds-conv-0001");
    expect(c.messages[0]!.text).toBe("Which hosts in this list expose SSH?");
    expect(c.messages.every((m) => m.text)).toBe(true);
  });
  it("Grok: dates in Mongo form, person first on ties, render tags removed, link to grok.com/c/", () => {
    const r = read("grok-bruhs.json");
    expect(r.format).toBe("Grok");
    for (const c of r.chats) {
      expect(c.url).toBe(`https://grok.com/c/${c.siteChatId}`);
      expect(c.messages[0]!.role).toBe("user");
      expect(c.messages.some((m) => /<grok:/.test(m.text))).toBe(false);
      expect(c.createdAt).toBeGreaterThan(Date.UTC(2020, 0));
    }
  });
  it("Gemini JSON with links: grouped by chat, link to gemini.google.com/app/<id>, answers from 'Gemini said'", () => {
    const r = read("gemini-threadvault.json");
    expect(r.format).toBe("Gemini (Google Takeout)");
    const c = r.chats.find((x) => x.siteChatId === "abc123")!;
    expect(c.url).toBe("https://gemini.google.com/app/abc123");
    expect(c.messages.map((m) => m.role).join(",")).toMatch(/^user,assistant,user/);
    expect(c.messages[1]!.text).toMatch(/^FTS5 is SQLite/);
  });
  it("Gemini JSON without links: one chat per sitting, feedback records left out, link to the Gemini app", () => {
    const r = read("gemini-dfir.json");
    expect(r.chats).toHaveLength(1);
    expect(r.chats[0]!.url).toBe("https://gemini.google.com/app");
    expect(r.chats[0]!.messages[0]!.text).toBe("Draft an email to the vendor about the outage\n\n(1 file: outage-report.pdf)");
    expect(r.chats[0]!.messages[1]!.text).toMatch(/Outage & next steps/);
  });
  it("Gemini HTML (Takeout's default format) is read too", () => {
    for (const f of ["gemini-agentsview.html", "gemini-imbue.html"]) {
      const r = read(f);
      expect(r.format).toBe("Gemini (Google Takeout)");
      const all = r.chats.flatMap((c) => c.messages);
      expect(all.some((m) => m.role === "assistant")).toBe(true);
      expect(all.some((m) => /Gave feedback/.test(m.text))).toBe(false);
    }
    const a = read("gemini-agentsview.html").chats.flatMap((c) => c.messages);
    expect(a.find((m) => m.role === "user")?.text).toBeTruthy();
    expect(a.map((m) => m.text)).toContain("How do I list files sorted by size?");
    expect(a.find((m) => m.text === "How do I list files sorted by size?")!.ts).toBe(Date.parse("2026-11-10T05:15:42Z"));
    const b = read("gemini-imbue.html").chats.flatMap((c) => c.messages);
    expect(b.map((m) => m.text)).toContain("Tell me about the Prime Directive. Is it ever waived?\n\n(1 file: Prime Directive summary-1701236400000001.txt)");
  });
  it("Perplexity: citation markers removed, link to the thread's first entry", () => {
    const r = read("perplexity-conversations-20260901_101500-3fa9c2.json");
    expect(r.format).toBe("Perplexity");
    const c = r.chats[0]!;
    expect(c.messages[1]!.text).toBe("About 93 °C at that height.");
    expect(c.url).toBe("https://www.perplexity.ai/search/b71e0000-1111-4222-8333-000000000001");
  });
  it("Copilot CSV: newest-first rows put back in order, line breaks kept, same title days apart = two chats", () => {
    const r = read("copilot-activity-history.csv");
    expect(r.format).toBe("Copilot");
    const door = r.chats.find((c) => c.title === "Fixing a squeaky door")!;
    expect(door.messages.map((m) => [m.role, m.text])).toEqual([
      ["user", "my door squeaks, what do I do?"],
      ["assistant", "**Short answer:** a drop of oil on the hinge pin.\nRepeat if needed."],
      ["user", "how much oil?"],
      ["assistant", "Then wipe off the extra."],
    ]);
    expect(door.url).toBe("https://copilot.microsoft.com/");
    expect(r.chats.filter((c) => c.title === "Packing list")).toHaveLength(2);
    expect(importFile("x.csv", fx("copilot-activity-history.csv")).chats.map((c) => c.siteChatId)).toEqual(r.chats.map((c) => c.siteChatId));
  });
  it("csvRows handles doubled quotes and commas inside quotes", () => {
    expect(csvRows('a,b\n"x, ""y""",z\n')).toEqual([["a", "b"], ['x, "y"', "z"]]);
  });
});
