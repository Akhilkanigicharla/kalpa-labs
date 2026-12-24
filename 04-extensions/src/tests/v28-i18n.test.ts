// v2.8 strings exist in all 12 languages with the same placeholders (the real-Chrome check is tests/e2e/i18n.e2e.mjs)
import { describe, expect, it } from "vitest";
import { LANGS, translate } from "../lib/i18n";
import { V28_EU } from "../lib/locales/v28-eu";
import { V28_WORLD } from "../lib/locales/v28-world";
import { UNLOCKS } from "../lib/pay";

const all = { ...V28_EU, ...V28_WORLD } as Record<string, Record<string, unknown>>;
const keys = Object.keys(V28_EU.ro);
const slots = (s: string) => (s.match(/\$\d/g) ?? []).sort().join();

describe("v2.8 translations", () => {
  it("every language has every key, with $1/$2 for each {n}/{s}/{t}", () => {
    expect(Object.keys(all).sort()).toEqual(Object.keys(LANGS).sort());
    for (const [lang, d] of Object.entries(all)) {
      expect(Object.keys(d).sort(), lang).toEqual([...keys].sort());
      for (const k of keys) {
        const want = (k.match(/\{[nst]\}/g) ?? []).map((_, i) => `$${i + 1}`).sort().join();
        const v = d[k] as string | { one: string; other: string; few?: string };
        for (const form of typeof v === "string" ? [v] : [v.one, v.other, ...(v.few ? [v.few] : [])]) expect(slots(form), `${lang}: ${k}`).toBe(want);
      }
    }
  });
  it("plurals and the Pro list come out translated", () => {
    expect(translate("5 restore points", "ru")).toBe("5 точек восстановления");
    expect(translate("2 restore points", "pl")).toBe("2 punkty przywracania");
    expect(translate("Pick a tab limit from 10 to 2000, or turn it off.", "de")).toMatch(/von 10 bis 2.000/);
    for (const l of Object.keys(LANGS)) for (const u of UNLOCKS.slice(-2)) expect(translate(u, l), `${l}: ${u}`).not.toBe(u);
  });
});
