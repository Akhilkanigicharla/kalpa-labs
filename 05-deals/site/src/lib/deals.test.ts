import { describe, expect, it } from "vitest";
import { cardOffer, emiVsFull, noCostDiscount } from "./deals";

describe("card offer savings (A154)", () => {
  it("caps the discount", () => {
    expect(cardOffer({ price: 20000, pct: 10, cap: 1500, minSpend: 5000 })).toEqual({ eligible: true, saving: 1500, pay: 18500 });
  });
  it("gives nothing below the minimum spend", () => {
    expect(cardOffer({ price: 4999, pct: 10, cap: 1500, minSpend: 5000 })).toEqual({ eligible: false, saving: 0, pay: 4999 });
  });
  it("no cap means the full percentage, paise kept", () => {
    expect(cardOffer({ price: 999.5, pct: 5 })).toEqual({ eligible: true, saving: 49.98, pay: 949.52 });
  });
  it("flat cashback is taken off once", () => {
    expect(cardOffer({ price: 3000, flat: 250 }).saving).toBe(250);
  });
  it("saving never exceeds the price", () => {
    expect(cardOffer({ price: 100, flat: 500 }).pay).toBe(0);
  });
  it.each([[-1], [NaN], [Infinity]])("rejects a bad price %s", (price) => {
    expect(() => cardOffer({ price, pct: 10 })).toThrow(RangeError);
  });
  it("rejects a percentage over 100", () => {
    expect(() => cardOffer({ price: 100, pct: 101 })).toThrow(RangeError);
  });
});

describe("EMI vs full price (A154)", () => {
  it("zero-interest EMI still costs the fee + GST", () => {
    const r = emiVsFull({ price: 60000, fullDiscount: 3000, emiDiscount: 0, rate: 0, months: 6, fee: 199, gstPct: 18 });
    expect(r.full).toBe(57000);
    expect(r.emi.interest).toBe(0);
    expect(r.emi.total).toBe(60234.82);
    expect(r.better).toBe("full");
    expect(r.difference).toBe(3234.82);
  });
  it("'no-cost' EMI: discount = interest, so EMIs add up to the price, but GST on interest is extra", () => {
    const d = noCostDiscount(60000, 15, 6);
    const r = emiVsFull({ price: 60000, fullDiscount: 0, emiDiscount: d, rate: 15, months: 6, fee: 0, gstPct: 18 });
    expect(Math.abs(r.emi.instalments - 60000)).toBeLessThan(1);
    expect(r.emi.gstOnInterest).toBeCloseTo(r.emi.interest * 0.18, 1);
    expect(r.emi.total).toBeGreaterThan(60000);
    expect(r.better).toBe("full");
  });
  it("EMI wins when its discount beats the full-pay discount by more than the extra costs", () => {
    const r = emiVsFull({ price: 50000, fullDiscount: 0, emiDiscount: 5000, rate: 0, months: 3, fee: 0, gstPct: 18 });
    expect(r.better).toBe("emi");
    expect(r.difference).toBe(5000);
  });
  it("monthly EMI is shown rounded to paise", () => {
    const r = emiVsFull({ price: 12000, fullDiscount: 0, emiDiscount: 0, rate: 12, months: 12, fee: 0, gstPct: 18 });
    expect(r.emi.monthly).toBe(1066.19);
  });
  it.each([[0], [1.5], [-3], [121]])("rejects months = %s", (months) => {
    expect(() => emiVsFull({ price: 1000, fullDiscount: 0, emiDiscount: 0, rate: 12, months, fee: 0, gstPct: 18 })).toThrow(RangeError);
  });
  it("rejects a discount bigger than the price", () => {
    expect(() => emiVsFull({ price: 1000, fullDiscount: 1001, emiDiscount: 0, rate: 0, months: 3, fee: 0, gstPct: 18 })).toThrow(RangeError);
  });
  it("noCostDiscount is 0 at 0% interest", () => {
    expect(noCostDiscount(10000, 0, 6)).toBe(0);
  });
});
