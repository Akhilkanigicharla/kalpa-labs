/**
 * Kalpa calculators: money maths for India, tax year 2026-27 (FY 2026-27).
 * A calculator, not advice. Every rule cites its source; the Tax Rules Watcher re-checks on 1 Feb.
 *
 * Sources (checked 13 Oct 2026, see ../../research/deep-scan-v2.md; GST, gratuity and RD rules checked 17 Oct 2026, see RULES):
 *  - Slabs, rebate, standard deduction: Income-tax Act 2025 s.202 (new regime), s.156 (rebate, ex-87A),
 *    s.19 (standard deduction); Finance Bill 2026 changed no rates. https://www.indiabudget.gov.in/doc/memo.pdf
 *    https://www.incometaxindia.gov.in/w/tax-rates-and-computation
 *  - Surcharge + 4% Health & Education Cess: same Memorandum.
 *  - HRA: lowest of actual HRA, 50%/40% of salary, rent - 10% of salary; old regime only. Income-tax
 *    Rules 2026 extend 50% to Bengaluru, Hyderabad, Pune, Ahmedabad (with Delhi, Mumbai, Chennai,
 *    Kolkata). https://cleartax.in/s/hra-house-rent-allowance; re-checked 17 Dec 2026 against two reports of the
 *    notified rules (Rule 279, from 1 Apr 2026): upstox.com (20 Mar 2026) and moneylife.in. CBDT gazette itself not fetched.
 *  - PPF and post office RD rates: SMALL_SAVINGS below (the one dated place; rates.test.ts fails when its quarter is over).
 *  - Telangana professional tax slabs (Telangana Tax on Professions Act 1987 schedule, as listed 17 Dec 2026 by
 *    cleartax.in/s/professional-tax-telangana, zoho.com/in/payroll and greythr.com; official TS CT page not fetched):
 *    monthly salary up to ₹15,000 nil, ₹15,001–20,000 ₹150, above ₹20,000 ₹200.
 */
// Small savings rates change every quarter. They live here, with the quarter they are for, so every page label and
// every sum reads one dated place (kept inside fin.ts: 03-kits loads this file with plain Node, so it has no imports).
// rates.test.ts fails the day after `validUntil`: update this block when the Ministry of
// Finance announces the next quarter (usually the last working day before it starts), then re-run the tests.
// Source for Jan–Mar 2027 (Q4 FY27, unchanged from Q3): Ministry of Finance (Department of Economic Affairs) Office Memorandum
// of 31 Dec 2026, checked 1 Jan 2027 in three reports: postalstudy.in (quotes the OM), nationpress.com and thehawk.in:
// PPF 7.1%, post office 5-year RD 6.7%, from 1 Jan to 31 Mar 2027.
export const SMALL_SAVINGS = {
  quarter: { en: "Jan–Mar 2027", te: "జన–మార్చి 2027", enLong: "January–March 2027", teLong: "జనవరి–మార్చి 2027" },
  validFrom: "2027-01-01",
  validUntil: "2027-03-31", // last day (IST) these rates apply
  ppf: 0.071,               // Public Provident Fund, a year
  postOfficeRd: 0.067,      // Post office 5-year recurring deposit, a year
};

/** True while the rates above are for the quarter that includes `today` (a YYYY-MM-DD date in IST). */
export const ratesCurrent = (today: string) => SMALL_SAVINGS.validFrom <= today && today <= SMALL_SAVINGS.validUntil;
/** Today's date in India (YYYY-MM-DD), whatever the machine's time zone. */
export const todayIst = (now = new Date()) => new Date(now.getTime() + 5.5 * 3600e3).toISOString().slice(0, 10);


export type Regime = "new" | "old";
export type AgeBand = "below60" | "60to80" | "above80";

export const RULES = {
  taxYear: "2026-27",
  newSlabs: [[400000, 0], [800000, 0.05], [1200000, 0.1], [1600000, 0.15], [2000000, 0.2], [2400000, 0.25], [Infinity, 0.3]] as [number, number][],
  oldSlabs: {
    below60: [[250000, 0], [500000, 0.05], [1000000, 0.2], [Infinity, 0.3]],
    "60to80": [[300000, 0], [500000, 0.05], [1000000, 0.2], [Infinity, 0.3]],
    above80: [[500000, 0], [1000000, 0.2], [Infinity, 0.3]],
  } as Record<AgeBand, [number, number][]>,
  stdDeduction: { new: 75000, old: 50000 },
  rebate: { new: { limit: 1200000, max: 60000, marginal: true }, old: { limit: 500000, max: 12500, marginal: false } },
  surcharge: [[5000000, 0.1], [10000000, 0.15], [20000000, 0.25], [50000000, 0.37]] as [number, number][],
  newSurchargeCap: 0.25,
  cess: 0.04,
  hraMetros: ["Delhi", "Mumbai", "Chennai", "Kolkata", "Bengaluru", "Hyderabad", "Pune", "Ahmedabad"],
  ppfRate: SMALL_SAVINGS.ppf,
  ppfMaxPerYear: 150000,
  telanganaProfTaxSlabs: [[15000, 0], [20000, 150], [Infinity, 200]] as [number, number][], // [monthly salary up to, ₹ a month]
  pfWageCeiling: 15000,
  // A17 · GST 2.0 slabs from 22 Sept 2025 (56th GST Council): 5%, 18%, 40%; 3% gold/silver, 0.25% rough diamonds/stones
  gstRates: [5, 18, 40, 3, 0.25],
  // Payment of Gratuity Act 1972 s.4 / Code on Social Security 2020 s.53 (in force 21 Nov 2025): 15 days' wages per year,
  // a month = 26 working days, ceiling ₹20 lakh; tax-free up to ₹20 lakh (Income-tax Act 2025 Schedule II; s.10(10) of the 1961 Act)
  gratuityCeiling: 2000000,
  gratuityMinYears: 5,
  postOfficeRd: SMALL_SAVINGS.postOfficeRd, // post office 5-year RD (rates.ts)
};

const round10 = (x: number) => Math.round(x / 10) * 10; // s.288A/288B style rounding to the nearest ₹10

function slabTax(income: number, slabs: [number, number][]): number {
  let tax = 0, prev = 0;
  for (const [upto, rate] of slabs) {
    if (income <= prev) break;
    tax += (Math.min(income, upto) - prev) * rate;
    prev = upto;
  }
  return tax;
}

export interface TaxInput {
  gross: number;               // salary or total income before deductions (₹ a year)
  regime: Regime;
  salaried?: boolean;          // standard deduction applies (default true)
  deductions?: number;         // old regime: 80C, 80D, HRA exemption etc. combined
  age?: AgeBand;
}
export interface TaxResult {
  taxable: number; slabTax: number; rebate: number; surcharge: number; cess: number; total: number;
  effectiveRate: number; monthly: number;
}

export function incomeTax(i: TaxInput): TaxResult {
  const regime = i.regime;
  const std = i.salaried === false ? 0 : RULES.stdDeduction[regime];
  const ded = regime === "old" ? Math.max(0, i.deductions ?? 0) : 0;
  const taxable = Math.max(0, round10(i.gross - std - ded));
  const slabs = regime === "new" ? RULES.newSlabs : RULES.oldSlabs[i.age ?? "below60"];
  const base = slabTax(taxable, slabs);
  // rebate (s.156): full up to the limit; new regime adds marginal relief just above ₹12L
  const rb = RULES.rebate[regime];
  let rebate = 0;
  if (taxable <= rb.limit) rebate = Math.min(base, rb.max);
  else if (rb.marginal) rebate = Math.max(0, base - (taxable - rb.limit));
  const afterRebate = base - rebate;
  // surcharge with marginal relief at each threshold
  let surcharge = 0;
  const steps = RULES.surcharge.filter(([, r]) => regime === "old" || r <= RULES.newSurchargeCap);
  for (let k = steps.length - 1; k >= 0; k--) {
    const [th, rate] = steps[k];
    if (taxable > th) {
      const prevRate = k > 0 ? steps[k - 1][1] : 0;
      const atThreshold = slabTax(th, slabs) * (1 + prevRate);
      surcharge = Math.min(afterRebate * rate, atThreshold + (taxable - th) - afterRebate);
      surcharge = Math.max(0, surcharge);
      break;
    }
  }
  const cess = (afterRebate + surcharge) * RULES.cess;
  const total = round10(afterRebate + surcharge + cess);
  return { taxable, slabTax: base, rebate, surcharge, cess, total,
           effectiveRate: i.gross > 0 ? total / i.gross : 0, monthly: Math.round(total / 12) };
}

export function compareRegimes(gross: number, oldDeductions: number, age: AgeBand = "below60") {
  const n = incomeTax({ gross, regime: "new", age });
  const o = incomeTax({ gross, regime: "old", deductions: oldDeductions, age });
  return { new: n, old: o, better: (n.total <= o.total ? "new" : "old") as Regime, saving: Math.abs(n.total - o.total) };
}

/** Monthly SIP future value (payment at the start of each month). */
export function sip(monthly: number, annualRate: number, years: number) {
  const n = Math.round(years * 12), i = annualRate / 12;
  const fv = i === 0 ? monthly * n : monthly * ((Math.pow(1 + i, n) - 1) / i) * (1 + i);
  const invested = monthly * n;
  return { invested, value: Math.round(fv), gain: Math.round(fv - invested) };
}

/** Loan EMI (reducing balance). */
export function emi(principal: number, annualRate: number, years: number) {
  const n = Math.round(years * 12), r = annualRate / 12;
  if (!(n > 0)) return { emi: 0, totalInterest: 0, totalPaid: 0 };
  const e = r === 0 ? principal / n : (principal * r * Math.pow(1 + r, n)) / (Math.pow(1 + r, n) - 1);
  const total = e * n;
  return { emi: Math.round(e), totalInterest: Math.round(total - principal), totalPaid: Math.round(total) };
}

/** Fixed deposit with quarterly compounding (the usual Indian bank convention). */
export function fd(principal: number, annualRate: number, years: number, perYear = 4) {
  const value = principal * Math.pow(1 + annualRate / perYear, perYear * years);
  return { value: Math.round(value), interest: Math.round(value - principal) };
}

/** PPF: one deposit at the start of each financial year, compounded yearly. */
export function ppf(yearly: number, years = 15, rate = RULES.ppfRate) {
  const d = Math.min(yearly, RULES.ppfMaxPerYear);
  const value = d * ((Math.pow(1 + rate, years) - 1) / rate) * (1 + rate);
  return { deposited: d * years, value: Math.round(value), interest: Math.round(value - d * years), cappedAt: d < yearly ? RULES.ppfMaxPerYear : null };
}

/** HRA exemption (old regime only). Amounts are yearly. */
export function hra(basicPlusDa: number, hraReceived: number, rentPaid: number, city: string) {
  const metro = RULES.hraMetros.some((c) => c.toLowerCase() === city.trim().toLowerCase());
  const limits = [hraReceived, basicPlusDa * (metro ? 0.5 : 0.4), Math.max(0, rentPaid - 0.1 * basicPlusDa)];
  const exempt = Math.max(0, Math.min(...limits));
  return { exempt: Math.round(exempt), taxable: Math.round(hraReceived - exempt), metro, limits: limits.map(Math.round) };
}

/** Telangana professional tax for one month of salary (₹). */
export const profTaxMonthly = (monthlySalary: number) => RULES.telanganaProfTaxSlabs.find(([upto]) => monthlySalary <= upto)![1];

/** Salary in hand from CTC (new regime by default; Telangana professional tax). */
export function salary(ctc: number, opts: { basicPct?: number; pfOnFullBasic?: boolean; regime?: Regime; deductions?: number } = {}) {
  const basic = ctc * (opts.basicPct ?? 0.4);
  const pfBase = opts.pfOnFullBasic ? basic : Math.min(basic, RULES.pfWageCeiling * 12);
  const employerPf = 0.12 * pfBase;            // part of CTC, not paid out
  const employeePf = 0.12 * pfBase;
  const gross = ctc - employerPf;
  const tax = incomeTax({ gross, regime: opts.regime ?? "new", deductions: (opts.deductions ?? 0) + (opts.regime === "old" ? employeePf : 0) });
  const profTax = profTaxMonthly(gross / 12) * 12;
  const inHand = Math.max(0, gross - employeePf - tax.total - profTax); // never show a negative take-home
  return { gross: Math.round(gross), employeePf: Math.round(employeePf), tax: tax.total, profTax, inHandYear: Math.round(inHand), inHandMonth: Math.round(inHand / 12) };
}

export const inr = (x: number) => "₹" + Math.round(x).toLocaleString("en-IN");
/** ₹ with paise only when there are paise: ₹1,180 · ₹4.95 · ₹103.90 */
export const inrPaise = (x: number) => { const r = Math.round(x * 100) / 100; return "₹" + r.toLocaleString("en-IN", Number.isInteger(r) ? {} : { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };

const r2 = (x: number) => Math.round(x * 100) / 100;
/** Add GST to a price, or take it out of a GST-inclusive price. Paise kept; `half` is CGST = SGST inside one state. */
export function gst(amount: number, ratePct: number, mode: "add" | "remove") {
  const base = mode === "add" ? r2(amount) : r2((amount * 100) / (100 + ratePct));
  const total = mode === "add" ? r2(amount + (amount * ratePct) / 100) : r2(amount);
  const tax = r2(total - base);
  return { base, tax, total, half: tax / 2 };
}

/** Gratuity for an employee covered by the Act/Code. `wages` = monthly basic + DA; `totalPay` = monthly total pay (optional). */
export function gratuity(i: { wages: number; totalPay?: number; years: number; months: number; fixedTerm?: boolean }) {
  const wagesUsed = Math.max(i.wages, 0.5 * (i.totalPay || 0)); // Code on Social Security 2020 s.2(88): allowances over 50% count as wages
  const completedYears = Math.floor(i.years) + (i.months > 6 ? 1 : 0); // "every completed year … or part thereof in excess of six months"
  const served = i.years + i.months / 12;
  const eligible = i.fixedTerm ? served >= 1 : served >= RULES.gratuityMinYears || (i.years === 4 && i.months >= 8); // 240 days in year 5 (s.2A)
  const formula = Math.round((wagesUsed * 15 / 26) * completedYears);
  const amount = eligible ? Math.min(formula, RULES.gratuityCeiling) : 0;
  return { wagesUsed, completedYears, eligible, formula, amount, capped: eligible && formula > RULES.gratuityCeiling, taxFree: Math.min(amount, RULES.gratuityCeiling) };
}

/** Recurring deposit, quarterly compounding (banks and India Post): each instalment grows (1 + r/4)^(months left / 3). */
export function rd(monthly: number, annualRate: number, years: number) {
  const n = Math.round(years * 12), i = annualRate / 4;
  let value = 0; for (let m = 1; m <= n; m++) value += monthly * Math.pow(1 + i, m / 3);
  return { deposited: monthly * n, value: Math.round(value), interest: Math.round(value) - monthly * n };
}
