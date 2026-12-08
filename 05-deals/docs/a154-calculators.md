# A154 · Which calculators help the deals business (proposal, waits Akhil's yes)

Written 8 Dec 2026, Lane B build sprint. Nothing is deleted until Akhil replies (CLAUDE.md rule 0: never narrow a product without his yes).

## The short answer
- **Add 2 deal calculators** (maths built and tested today, not yet on a page): **Card offer savings** and **EMI vs full price**. These are the only two that sit right next to a purchase where an affiliate deal link fits.
- **Keep 6** that sell our own kits (best rupees in b5, about 95% margin): income tax, salary, SIP, HRA, PPF, EMI.
- **Drop 3 from the menu** (pages stay online for search, no more work on them): FD, RD, gratuity. No product to sell next to them.
- **GST**: keep as a quiet page for small traders (no cross-sell, but it costs nothing to keep).

## Every calculator, one row each

| # | Calculator | Leads to a purchase where a deal link fits? | Our kit next to it | Proposal |
|---|---|---|---|---|
| 1 | Income tax (new vs old) | No | Tax planner | Keep |
| 2 | Salary in-hand | No | Tax planner | Keep |
| 3 | SIP | No (SEBI: no fund or broker links) | SIP/goal planner | Keep |
| 4 | EMI | No (RBI Digital Lending: no loan links) | Loan prepayment planner | Keep, neutral |
| 5 | FD | Only bank-deposit referrals, not a shopping deal | none | Drop from menu |
| 6 | PPF | No | Tax planner | Keep |
| 7 | HRA | No | Tax planner | Keep |
| 8 | GST | No | none | Keep, not promoted |
| 9 | Gratuity | No | none | Drop from menu |
| 10 | RD | Only bank-deposit referrals | none | Drop from menu |
| new | **Card offer savings** (% off with a cap, flat cashback, minimum spend) | **Yes**: phones, laptops, appliances on sale days | none | Add |
| new | **EMI vs full price** (card EMI interest, GST on interest, processing fee + GST, "no-cost" discount vs full-pay discount) | **Yes**: the same big purchases | none | Add |

Search interest per calculator: **unverified** (no free keyword tool run yet; free agent row K282 asks for public evidence, and Search Console data comes after C66).

## Rules the 2 new calculators keep
- Every number (offer %, cap, fee, interest rate, GST %) is typed by the user from the product or bank page; we show no bank's real offer as fact.
- "No-cost EMI" is shown honestly: the instalments equal the price, but GST on the interest and the processing fee are extra. The GST % is an input (default 18) because it is the user's bank statement that decides; the default is **unverified** until checked against a bank's own terms page.
- No loan or BNPL link on these pages (RBI Digital Lending Directions, PLAN.md). Any deal link next to them carries `#ad` (ASCI).
- Code: `05-deals/site/src/lib/deals.ts`, tests `deals.test.ts` (19 checks: caps, minimum spend, paise, bad input, 0% EMI, no-cost EMI, months 1–120).

## What happens after Akhil's yes
1. Wire the 2 new calculators into `calcs.ts` with English + Telugu labels, pages at `/card-offer` and `/emi-vs-full`.
2. Take FD, RD and gratuity out of the home menu (pages and URLs stay, so no broken links).
3. 390 px tap test light + dark, SEO test, then tick A154.
