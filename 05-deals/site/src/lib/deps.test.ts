// 22 Dec 2026: astro's svgo pulled css-select 6 / css-what 7 / domutils 3 with two high-severity advisories
// (npm audit, GHSA for css-select, domutils). package.json "overrides" pin the fixed versions; these checks keep
// them in place and prove svgo still works with them (CSS selectors are what css-select is used for).
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { optimize } from "svgo";

// read the installed package.json files directly (these packages' "exports" do not expose package.json)
const version = (path: string) => JSON.parse(readFileSync(new URL(`../../node_modules/${path}/package.json`, import.meta.url), "utf8")).version;

describe("patched svgo dependencies", () => {
  it("uses the fixed css-select, css-what and domutils", () => {
    expect(version("css-select")).toBe("7.0.0");
    expect(version("css-what")).toBe("8.1.0");
    expect(version("css-select/node_modules/domutils")).toBe("4.1.2");
  });

  it("svgo still inlines styles through CSS selectors", () => {
    const out = optimize('<svg xmlns="http://www.w3.org/2000/svg"><rect class="a" width="10" height="10"/><style>.a{fill:red}</style></svg>').data;
    expect(out).toContain("fill:red");
    expect(out).not.toContain("<style>");
  });
});
