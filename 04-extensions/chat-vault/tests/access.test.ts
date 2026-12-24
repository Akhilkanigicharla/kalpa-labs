import { describe, expect, it } from "vitest";
import { describeAccess, hostOf, syncLine } from "../lib/access";

const manifest = {
  permissions: ["storage", "unlimitedStorage", "sidePanel"],
  host_permissions: ["https://chatgpt.com/*", "https://claude.ai/*"],
  optional_permissions: ["history"],
  optional_host_permissions: ["https://kalpalabs.dpdns.org/*", "https://huggingface.co/*", "https://*.hf.co/*"],
  content_security_policy: { extension_pages: "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; object-src 'none'" },
};

describe("what the extension can see (built from the manifest)", () => {
  it("names every always-on permission and every site, in plain words", () => {
    const r = describeAccess(manifest);
    expect(r.always).toHaveLength(3);
    expect(r.always.join(" ")).toMatch(/storage/);
    expect(r.sites).toEqual(["chatgpt.com", "claude.ai"]);
  });
  it("lists optional access with whether it is allowed right now", () => {
    const off = describeAccess(manifest, {});
    expect(off.optional.map((o) => [o.key, o.granted])).toEqual([["history", false], ["kalpalabs.dpdns.org", false], ["huggingface.co", false]]);
    const half = describeAccess(manifest, { permissions: ["history"], origins: ["https://huggingface.co/*"] });
    expect(half.optional.find((o) => o.key === "history")?.granted).toBe(true);
    expect(half.optional.find((o) => o.key === "huggingface.co")?.granted).toBe(false);   // the model needs both of its hosts
    const on = describeAccess(manifest, { origins: ["https://huggingface.co/*", "https://*.hf.co/*"] });
    expect(on.optional.find((o) => o.key === "huggingface.co")?.granted).toBe(true);
  });
  it("says meaning search downloads a data file, not code", () => {
    const hf = describeAccess(manifest).optional.find((o) => o.key === "huggingface.co")!;
    expect(hf.text).toMatch(/data file/);
    expect(hf.text).toMatch(/not code/);
    expect(hf.text).toMatch(/huggingface\.co and \*\.hf\.co/);
  });
  it("only claims 'no history' while history is not allowed", () => {
    expect(describeAccess(manifest).cannot.join(" ")).toMatch(/can't see your browsing history/);
    expect(describeAccess(manifest, { permissions: ["history"] }).cannot.join(" ")).not.toMatch(/history/);
    expect(describeAccess({ ...manifest, permissions: [...manifest.permissions, "history"] }).cannot.join(" ")).not.toMatch(/history/);
  });
  it("only claims 'no code from the internet' when the security policy allows only its own scripts", () => {
    expect(describeAccess(manifest).cannot.join(" ")).toMatch(/can't run code from the internet/);
    const loose = { ...manifest, content_security_policy: { extension_pages: "script-src 'self' https://cdn.example.com" } };
    expect(describeAccess(loose).cannot.join(" ")).not.toMatch(/code from the internet/);
  });
  it("never says 'only the AI sites' when it can read every website", () => {
    const wide = describeAccess({ ...manifest, host_permissions: ["<all_urls>"] });
    expect(wide.always.join(" ")).toMatch(/every website/);
    expect(wide.cannot.join(" ")).not.toMatch(/other than the AI sites/);
  });
  it("reads host names out of match patterns", () => {
    expect(hostOf("https://*.hf.co/*")).toBe("*.hf.co");
    expect(hostOf("https://claude.ai/*")).toBe("claude.ai");
  });
});

describe("the account sync line on the Privacy screen", () => {
  const m = { host_permissions: ["https://chatgpt.com/*", "https://claude.ai/*"] };
  it("says honestly what sync does, that it sends nothing to us, and where it is on", () => {
    const off = syncLine(m, [])!;
    expect(off.granted).toBe(false);
    expect(off.text).toContain("sends nothing to us");
    expect(off.text).toContain("Sync now");
    expect(off.text).toContain("short list from our website");
    expect(off.text).toContain("Off for every site.");
    expect(syncLine(m, ["ChatGPT"])!.text).toContain("On now for: ChatGPT.");
  });
  it("has no line when the manifest lists no AI site", () => { expect(syncLine({ host_permissions: [] }, [])).toBeNull(); });
});
