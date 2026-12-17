// Small savings rates change every quarter. They live here, with the quarter they are for, so every page label and every
// sum reads one dated place. rates.test.ts fails the day after `validUntil`: update this file when the Ministry of
// Finance announces the next quarter (usually the last working day before it starts), then re-run the tests.
// Source for Oct–Dec 2026 (Q3 FY27, unchanged from Q2): Ministry of Finance notification of 30 Sept 2026, reported in
// https://www.businesstoday.in/personal-finance/story/small-savings-scheme-interest-rates-unchanged-for-q3-fy27-check-ppf-scss-ssy-rates-558892-2026-09-30
export const SMALL_SAVINGS = {
  quarter: { en: "Oct–Dec 2026", te: "అక్టో–డిసెం 2026", enLong: "October–December 2026", teLong: "అక్టోబర్–డిసెంబర్ 2026" },
  validFrom: "2026-10-01",
  validUntil: "2026-12-31", // last day (IST) these rates apply
  ppf: 0.071,               // Public Provident Fund, a year
  postOfficeRd: 0.067,      // Post office 5-year recurring deposit, a year
};

/** True while the rates above are for the quarter that includes `today` (a YYYY-MM-DD date in IST). */
export const ratesCurrent = (today: string) => SMALL_SAVINGS.validFrom <= today && today <= SMALL_SAVINGS.validUntil;
/** Today's date in India (YYYY-MM-DD), whatever the machine's time zone. */
export const todayIst = (now = new Date()) => new Date(now.getTime() + 5.5 * 3600e3).toISOString().slice(0, 10);
