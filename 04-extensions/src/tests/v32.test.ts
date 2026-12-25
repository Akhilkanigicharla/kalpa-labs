// 25 Dec 2026 review: a new user with nothing saved yet must not read "Your tabs are safe". The card says
// "Nothing is saved yet" with one button that saves now, and every one of those words is translated in every language.
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { LANGS, translate } from "../lib/i18n";
import { V32_KEYS } from "../lib/locales/v32";

const html = readFileSync(new URL("../entrypoints/options/index.html", import.meta.url), "utf8");
const main = readFileSync(new URL("../entrypoints/options/main.ts", import.meta.url), "utf8");
const langs = Object.keys(LANGS);

describe("settings: honest safety card before the first save", () => {
  it("has the empty-state line and one Save now button on the card", () => {
    expect(html).toContain('id="st-empty"');
    expect(html).toMatch(/<button id="st-save-now" type="button" class="primary">Save my tabs now<\/button>/);
    expect(html.indexOf('id="st-empty"')).toBeLessThan(html.indexOf('id="st-persist"'));   // the sentence and its button come before the backup tip
  });
  it("only says 'Your tabs are safe' once a snapshot or a save exists", () => {
    expect(main).toMatch(/showSafe\(!!st\.lastSnapshot \|\| rows\.length > 0\)/);
    expect(main).toContain('"Nothing is saved yet"');
  });
  it("covers all 12 languages the extension has", () => {
    expect(langs.length).toBeGreaterThanOrEqual(12);
  });
  for (const lang of langs) {
    it(`${lang}: every new line is translated`, () => {
      for (const k of V32_KEYS) { const t = translate(k, lang); expect(t, `${lang}: ${k}`).not.toBe(k); expect(t.trim().length).toBeGreaterThan(0); }
    });
  }
});
