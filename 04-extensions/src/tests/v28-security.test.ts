// v2.8 security guard (research/tab-lifeboat-pro-research-2026-12-23.md: AsiaCCS 2024, NDSS 2024): the extension keeps
// minimum permissions, no web-accessible resources, no content scripts or host access, no remote code, pinned runtime deps.
import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

const root = path.resolve(import.meta.dirname, "..");
const config = fs.readFileSync(path.join(root, "wxt.config.ts"), "utf8");
const pkg = JSON.parse(fs.readFileSync(path.join(root, "package.json"), "utf8")) as { dependencies: Record<string, string> };

describe("manifest stays small", () => {
  it("only the permissions the store listing explains, all of them warning-free or optional", () => {
    expect(config).toContain('permissions: ["tabs", "tabGroups", "alarms", "storage", "unlimitedStorage", "contextMenus", "favicon", "sidePanel"]');
    expect(config).toContain('optional_permissions: ["downloads", "identity"]');
  });
  it("no web_accessible_resources, content scripts, host access or scripting (scroll restore was skipped for this reason)", () => {
    for (const k of ["web_accessible_resources", "content_scripts", "host_permissions", "optional_host_permissions", '"scripting"', "<all_urls>"]) expect(config, k).not.toContain(k);
    expect(fs.existsSync(path.join(root, "entrypoints", "content.ts"))).toBe(false);
  });
  it("the page CSP allows only our own scripts: no eval, no remote script hosts", () => {
    const csp = /extension_pages: "([^"]+)"/.exec(config)?.[1] ?? "";
    expect(csp).toMatch(/script-src 'self';/);
    expect(csp).not.toMatch(/unsafe-eval|unsafe-inline|wasm-unsafe-eval/);
    expect(csp).toMatch(/object-src 'none'/);
  });
  it("runtime dependencies are pinned to exact versions", () => {
    for (const [name, v] of Object.entries(pkg.dependencies)) expect(v, name).toMatch(/^\d+\.\d+\.\d+$/);
  });
  it("no code is fetched and run: no eval, new Function or remote import in our code", () => {
    const files = ["lib", "entrypoints"].flatMap((d) => fs.readdirSync(path.join(root, d), { recursive: true, encoding: "utf8" }).filter((f) => /\.ts$/.test(f)).map((f) => path.join(root, d, f)));
    for (const f of files) { const t = fs.readFileSync(f, "utf8"); expect(t, f).not.toMatch(/\beval\(|new Function\(|import\(\s*["'`]https?:/); }
  });
});
