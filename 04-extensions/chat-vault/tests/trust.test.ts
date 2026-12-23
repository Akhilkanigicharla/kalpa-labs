import { describe, expect, it } from "vitest";
import { ibanValid, luhn, maskChat, maskPII, maskSummary } from "../lib/pii";
import { accessOf, diffAccess, explain } from "../lib/trust";
import { makeMsg, type Chat } from "../lib/model";

describe("maskPII", () => {
  it("hides real personal details", () => {
    const r = maskPII("Mail me at jane.doe@example.co.uk or call +44 20 7946 0958. Card 4111 1111 1111 1111. Key sk-ant-api03-abcdefghijklmnopqrstuv. Server 192.168.1.20. IBAN GB82 WEST 1234 5698 7654 32");
    expect(r.text).not.toMatch(/jane\.doe|7946|4111|sk-ant|192\.168|GB82/);
    expect(r.counts.email).toBe(1); expect(r.counts.card).toBe(1); expect(r.counts.key).toBe(1); expect(r.counts.ip).toBe(1); expect(r.counts.iban).toBe(1); expect(r.counts.phone).toBe(1);
  });
  it("leaves ordinary text alone", () => {
    const s = "On 2026-12-22 we paid $1299.99 for version 1.2.3, years 2019-2024, a 1234567890123456 non-Luhn id, and ran 10 tests at 14:30.";
    expect(maskPII(s).total).toBe(0);
    expect(maskPII(s).text).toBe(s);
  });
  it("checks digits", () => {
    expect(luhn("4111111111111111")).toBe(true); expect(luhn("4111111111111112")).toBe(false);
    expect(ibanValid("GB82WEST12345698765432")).toBe(true); expect(ibanValid("GB83WEST12345698765432")).toBe(false);
  });
  it("masks a whole chat and says what it hid", () => {
    const c = { id: "x", site: "claude", siteChatId: "x", title: "a@b.io", url: "", createdAt: 0, updatedAt: 0, savedAt: 0, source: "page", folderId: null, tags: [], pinned: false, messages: [makeMsg("user", "my key ghp_abcdefghijklmnopqrstuvwxyz0123456789")] } as Chat;
    const r = maskChat(c);
    expect(JSON.stringify(r.chat)).not.toMatch(/ghp_|a@b\.io/);
    expect(r.total).toBe(2);
    expect(maskSummary(r.counts)).toMatch(/email/);
  });
});

describe("access", () => {
  it("diffs manifests", () => {
    const a = accessOf({ permissions: ["storage"], host_permissions: ["https://claude.ai/*"] });
    const b = accessOf({ permissions: ["storage", "sidePanel"], host_permissions: ["https://claude.ai/*"], optional_permissions: ["identity"] });
    expect(diffAccess(a, b)).toEqual({ added: ["sidePanel", "identity (only if you allow it)"], removed: [] });
    expect(diffAccess(undefined, b)).toEqual({ added: [], removed: [] });
    expect(explain("https://chatgpt.com/*")).toBe("read chats on chatgpt.com");
  });
});
