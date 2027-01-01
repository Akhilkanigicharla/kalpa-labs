import { describe, expect, it } from "vitest";
import { RULES, SMALL_SAVINGS, ratesCurrent, todayIst } from "./fin";
import { bySlug } from "./calcs";

describe("small savings rates (PPF, post office RD)", () => {
  it("are for the quarter we are in: update rates.ts when this fails", () => {
    expect(ratesCurrent(todayIst()), `rates.ts is for ${SMALL_SAVINGS.quarter.en}; put in the new quarter's rates`).toBe(true);
  });
  it("feed the sums and every label from one place", () => {
    expect(RULES.ppfRate).toBe(SMALL_SAVINGS.ppf);
    expect(RULES.postOfficeRd).toBe(SMALL_SAVINGS.postOfficeRd);
    const pct = (x: number) => `${Math.round(x * 1000) / 10}%`;
    for (const [slug, rate] of [["ppf", SMALL_SAVINGS.ppf], ["rd", SMALL_SAVINGS.postOfficeRd]] as const) {
      const c = bySlug(slug);
      const text = JSON.stringify([c.title, c.blurb, c.faqs]);
      expect(text).toContain(pct(rate));
      expect(text).toContain(SMALL_SAVINGS.quarter.en);
      expect(text).toContain(SMALL_SAVINGS.quarter.te);
      const labels = text.match(/(Jan|Apr|Jul|Oct)[a-z]*–(Mar|Jun|Sep|Dec)[a-z]* 20\d\d/g) || [];
      expect(labels.filter((l) => l !== SMALL_SAVINGS.quarter.en && l !== SMALL_SAVINGS.quarter.enLong)).toEqual([]);
    }
  });
  it("todayIst uses India's date near midnight UTC", () => {
    expect(todayIst(new Date("2026-12-31T18:29:00Z"))).toBe("2026-12-31");
    expect(todayIst(new Date("2026-12-31T18:31:00Z"))).toBe("2027-01-01");
    const after = new Date(Date.parse(`${SMALL_SAVINGS.validUntil}T00:00:00Z`) + 86400e3).toISOString().slice(0, 10);
    expect(ratesCurrent(after)).toBe(false); // the day after the quarter ends, whichever quarter rates.ts holds
    expect(ratesCurrent(SMALL_SAVINGS.validUntil)).toBe(true);
  });
});
