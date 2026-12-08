/**
 * Deal calculators (A154): money maths for shopping deals, not loans.
 * A calculator, not advice. All rates, fees and offers are typed in by the user from the
 * product page or the bank's offer terms; nothing here is a bank's real number.
 * RBI Digital Lending Directions: these pages never link to a loan or BNPL product (see PLAN.md).
 */

const r2 = (x: number) => Math.round(x * 100) / 100;

function need(ok: boolean, what: string) {
  if (!ok) throw new RangeError(what);
}
const money = (x: number, what: string) => need(Number.isFinite(x) && x >= 0, `${what} must be a number ≥ 0`);
const pctOk = (x: number, what: string) => need(Number.isFinite(x) && x >= 0 && x <= 100, `${what} must be 0–100`);

export interface CardOfferInput { price: number; pct?: number; flat?: number; cap?: number; minSpend?: number }

/** Bank card offer: instant discount or cashback, % with a cap, or a flat amount, above a minimum spend. */
export function cardOffer({ price, pct = 0, flat = 0, cap = Infinity, minSpend = 0 }: CardOfferInput) {
  money(price, "price"); pctOk(pct, "offer %"); money(flat, "flat offer"); money(minSpend, "minimum spend");
  need(cap === Infinity || (Number.isFinite(cap) && cap >= 0), "cap must be a number ≥ 0");
  if (price < minSpend) return { eligible: false, saving: 0, pay: price };
  const saving = r2(Math.min(price, Math.min((price * pct) / 100, cap) + flat));
  return { eligible: true, saving, pay: r2(price - saving) };
}

function monthlyEmi(loan: number, annualPct: number, months: number) {
  const r = annualPct / 1200;
  return r === 0 ? loan / months : (loan * r * Math.pow(1 + r, months)) / (Math.pow(1 + r, months) - 1);
}

/** The upfront discount a "no-cost EMI" needs so the instalments add up to the price. */
export function noCostDiscount(price: number, annualPct: number, months: number) {
  money(price, "price"); money(annualPct, "interest rate");
  need(Number.isInteger(months) && months >= 1 && months <= 120, "months must be a whole number 1–120");
  const factor = (monthlyEmi(1, annualPct, months) * months);
  return r2(price - price / factor);
}

export interface EmiVsFullInput {
  price: number; fullDiscount: number; emiDiscount: number;
  rate: number; months: number; fee: number; gstPct: number;
}

/** Pay in full (with its card discount) vs card EMI (its discount, interest, GST on interest, processing fee + GST). */
export function emiVsFull(i: EmiVsFullInput) {
  money(i.price, "price"); money(i.fullDiscount, "full-pay discount"); money(i.emiDiscount, "EMI discount");
  money(i.rate, "interest rate"); money(i.fee, "processing fee"); pctOk(i.gstPct, "GST %");
  need(i.rate <= 60, "interest rate must be ≤ 60% a year");
  need(Number.isInteger(i.months) && i.months >= 1 && i.months <= 120, "months must be a whole number 1–120");
  need(i.fullDiscount <= i.price && i.emiDiscount <= i.price, "a discount cannot be bigger than the price");

  const full = r2(i.price - i.fullDiscount);
  const loan = i.price - i.emiDiscount;
  const monthly = monthlyEmi(loan, i.rate, i.months);
  const instalments = monthly * i.months;
  const interest = instalments - loan;
  const gstOnInterest = (interest * i.gstPct) / 100;
  const feeWithGst = i.fee * (1 + i.gstPct / 100);
  const total = r2(instalments + gstOnInterest + feeWithGst);
  const better = total < full ? "emi" : "full";
  return {
    full,
    emi: { monthly: r2(monthly), instalments: r2(instalments), interest: r2(interest), gstOnInterest: r2(gstOnInterest), fee: r2(feeWithGst), total },
    better: better as "emi" | "full",
    difference: r2(Math.abs(total - full)),
  };
}
