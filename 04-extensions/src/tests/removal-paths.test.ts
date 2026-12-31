// v2.8.1 third check: every place that removes, overwrites or stops keeping a saved tab, with the rule that protects it.
// The list is tests/fixtures/removal-paths.json (and 04-extensions/store/REMOVAL-PATHS-2.8.1.md for people).
// A new place that matches the pattern below, or a change to how often a listed line appears, fails this test until
// the list says what protects it.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import reg from "./fixtures/removal-paths.json";

type Entry = { id: string; file: string; key: string; count: number; what: string; rule: string; test: string };
const R = reg as Entry[];
const ROOT = join(__dirname, "..");
const RX = new RegExp(String.raw`ss\.delete\(|objectStore\("(sessions|trash)"\)\.(delete|put)\(|\b(d|db\(\)|await db\(\))\.(delete|clear|put)\("(sessions|trash)"|\.clear\("(sessions|trash)"\)|\bdropAutos\(|\bpurgeTrash\(|\bemptyTrash\(|\bdeleteForever\(|\btrashSession\(|\btrashAll\(|\bapplyEdit\(|\bundoEdit\(|\bundeleteSession\(|\bputSession\(|\brestoreAll\(|\btabs\.remove\(|\bwindows\.remove\(|\bsnoozed: |\bliveWins: |\bspare(Gone)?: |ss\.put\(|\bpruneAuto\(|\bdropExtraPoints\(|\btrashCopy\(|\bcloseSaved\(|\btr\.delete\(|windows\.remove\(`);
const FILES = ["entrypoints/background.ts", ...readdirSync(join(ROOT, "lib")).filter((f) => f.endsWith(".ts")).map((f) => `lib/${f}`)];
const src = (f: string) => readFileSync(join(ROOT, f), "utf8").split("\n");

describe("v2.8.1 removal paths", () => {
  it("every line that removes, overwrites or stops keeping a saved tab is on the list", () => {
    const missing: string[] = [];
    for (const f of FILES) src(f).forEach((l, i) => {
      const t = l.trimStart();
      if (t.startsWith("import ") || t.startsWith("//") || t.startsWith("*")) return;
      if (RX.test(l) && !R.some((e) => e.file === f && l.includes(e.key))) missing.push(`${f}:${i + 1}: ${t.slice(0, 100)}`);
    });
    expect(missing).toEqual([]);
  });
  it("each entry still matches exactly as many lines as listed, and says what protects it", () => {
    for (const e of R) {
      expect(src(e.file).filter((l) => l.includes(e.key)).length, `${e.id} ${e.key}`).toBe(e.count);
      expect(e.rule.length, e.id).toBeGreaterThan(3);
      expect(existsSync(join(ROOT, "tests", e.test)), `${e.id} ${e.test}`).toBe(true);
    }
    expect(new Set(R.map((e) => e.id)).size).toBe(R.length);
  });
  it("the wipe for tests is called from no extension code", () => {
    for (const f of FILES) if (f !== "lib/store.ts") expect(src(f).join("\n")).not.toContain("_clearForTests");
    for (const d of ["entrypoints"]) for (const f of readdirSync(join(ROOT, d), { recursive: true }) as string[])
      if (f.endsWith(".ts")) expect(readFileSync(join(ROOT, d, f), "utf8")).not.toContain("_clearForTests");
  });
  it("the list for people names every entry", () => {
    const doc = readFileSync(join(ROOT, "..", "store", "REMOVAL-PATHS-2.8.1.md"), "utf8");
    for (const e of R) expect(doc, e.id).toContain(`| ${e.id} |`);
  });
});
