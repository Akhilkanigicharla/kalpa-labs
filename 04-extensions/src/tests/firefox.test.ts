// v2.9: Firefox build rules (manifest fields Mozilla needs) and the data-consent gate (lib/consent.ts).
import { describe, expect, it } from "vitest";
import { askConsent, CONSENT, hasConsent } from "../lib/consent";

const fake = (answer: boolean) => { const asked: unknown[] = []; return { asked, request: async (p: unknown) => { asked.push(p); return answer; }, contains: async (p: unknown) => { asked.push(p); return answer; } }; };

describe("Firefox data consent", () => {
  it("Chrome never asks and always goes ahead", async () => {
    const f = fake(false);
    expect(await askConsent("insights", f, false)).toBe(true);
    expect(await hasConsent("feedback", f, false)).toBe(true);
    expect(f.asked).toEqual([]);
  });
  it("Firefox asks for exactly the declared categories", async () => {
    const f = fake(true);
    expect(await askConsent("feedbackEmail", f, true)).toBe(true);
    expect(f.asked).toEqual([{ data_collection: ["technicalAndInteraction", "personalCommunications", "personallyIdentifyingInfo"] }]);
  });
  it("a no on Firefox means nothing is sent", async () => {
    expect(await hasConsent("insights", fake(false), true)).toBe(false);
    expect(await askConsent("feedback", fake(false), true)).toBe(false);
  });
  it("a broken permissions API counts as no", async () => {
    const boom = { request: async () => { throw new Error("x"); }, contains: async () => { throw new Error("x"); } };
    expect(await askConsent("insights", boom, true)).toBe(false);
    expect(await hasConsent("insights", boom, true)).toBe(false);
  });
  it("every category asked for is declared in the Firefox manifest", async () => {
    const cfg = await import("node:fs").then((fs) => fs.readFileSync(new URL("../wxt.config.ts", import.meta.url), "utf8"));
    const declared = /optional: \[([^\]]*)\]/.exec(cfg)?.[1] ?? "";
    for (const k of new Set(Object.values(CONSENT).flat())) expect(declared).toContain(`"${k}"`);
    expect(cfg).toContain('required: ["none"]');
    expect(cfg).toContain("delete m.externally_connectable");
  });
});
