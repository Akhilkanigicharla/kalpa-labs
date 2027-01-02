# Why the 67% version loses in 2022 to 2024, and what may fix it (A658, written 1 January 2027 before any result)
Akhil, 1 January, 7:21 PM: "What the best version win 67% check that work on it like strategy everything ... and enhance it and check the number with both Claude and antigravity use different backtesting grounds and prepare it for real money".
Simulated. The version is line 5 of high-win-2027-01-02.md: five brains, trained every quarter, newer trades count more, asked for 10 trades a day. Its predictions exist already (run 53143523969).

## Part 1, the questions (a look, nothing is chosen from it)
For 2013 to 2021, 2022 to 2024 and 2025 to 2026, over the brain's picks: the result in risks before and after costs; how big the costs are against the risk; by size of the stop in dollars, by side, with or against the slow trend, by four parts of the day, by the fear index, by the lot the brain chose; and how good the brain's own estimate was, each year: what it promised against what came.

## Part 2, the fixes, each alone on the same picks
| Line | Change | Why it could help |
|---|---|---|
| 0 | none | |
| 1 | expected result at least 0.05 of the risk, not just above zero | room for costs and for a brain that promises too much |
| 2 | at least 0.10 | the same, stricter |
| 3 | only with the slow trend (Forecast-to-Fill score of the trade's side at least 0.5) | 2022 to 2024 had long one-way moves |
| 4 | no new trade while the brain's own last 200 finished picks made less than zero on average | a brain that stopped working shows it in its own results |
| 5 | the same, but half the lot instead of no trade | keeps the trades he asked for |
| 6 | the expected result corrected by what really came in the last two years (a straight line, refitted monthly), then at least 0.05 | the same illness, a finer medicine |
| 7 | only when the stop is at least $5 away | a fixed cost of about $0.50 an ounce eats a tenth of a smaller risk |
| 8 | all of 1 to 7 that beat line 0 on 2013 to 2021 by profit for each dollar of worst drop (the better one of 1 and 2, and of 4 and 5) | |
| 9 | line 8 with the four-part formula under one 2% limit | |
"Own results" and corrections use only trades that had ended before the new one starts.

## The choice and the marks
Chosen among 0 to 8 on 2013 to 2021 only: at least 3 trades a day, then the most profit for each dollar of worst drop.
It passes only with a profit in 2013 to 2021, in 2022 to 2024, in 2025 to 2026 and in the hold-out of part 3, a worst drop under $2,000, and t of at least 3.0 over 2013 to 2024 (about 615 tries so far). Lines 4 to 6 were thought of because 2022 to 2024 was seen to fail, so 2022 to 2024 can no longer prove anything by itself. Part 3 can.

## Part 3, grounds never used before
1. **June 2004 to December 2008, another price source** (the public MetaTrader price file "XAUUSD 2004 to 2025"; our tests so far use OANDA from 2009). Nothing in this project has ever looked at these years. The brain learns from 2009 to 2026 and is asked about the years before, with the same settings. Its cut comes from the scores of the earlier half hours in the file (no results needed), from January 2005 on. What didn't exist or isn't in our files for those years stays missing.
2. **The same years 2013 to 2025 on that other source**: the same decisions, played out on the other prices. Shows how much hangs on one broker's candles.
3. **The bot's own code** (ea/mql_check) for the version that is handed over.
4. **Antigravity's own rebuild** on its data, from the rules.
Only the chosen line is taken to part 3, once.

## Result of parts 1 and 2 (run 53149772995, 1 January 2027), written before part 3
**Why 2022 to 2024 loses.** The brain's picks made 0.115 of the risk a trade before costs in 2013 to 2021 and 0.012 in 2022 to 2024, so it is the skill that went, not the costs (a stop was $10.65 away, costs about 0.05 of it). It promised 69% wins and +0.09 a trade, and 64% and -0.04 came. How well it ranks (0.5 = not at all) was 0.52 to 0.575 in 2013 to 2018 and only 0.493 to 0.532 since 2019. It sold 65% of the time while gold rose. In short: a small skill that faded, not one bad setting.
**The fixes.** On 2013 to 2021, lines 3, 5 and 7 beat line 0 by profit for each dollar of worst drop (8.52, 3.85, 4.94 against 3.70). By the rule the choice is **line 3, only with the slow trend**: 2013 to 2021 +$18,992 (7,032 orders, 70.5% above zero, worst drop $2,230, 3.0 a day), 2022 to 2024 **-$2,132**, 2025 to 2026 +$12,457, t 2.36. Together (line 8): +$7,990, -$1,556, +$11,654.
**No fix passes.** Every one of the nine lines but line 6 loses in 2022 to 2024, and line 6 made $32 there with 203 trades. The fix does not hold.
A point to check in our own numbers: 2014 alone is 667 of the 1,100 risks that line 0 earned from 2013 to 2021, and 118 picks with a stop under $3 made 1.25 risks each on average. Part 3 lists the 40 best picks with their dates and plays every pick on a second price source.

## Result of part 3 (run 53150456705)
**Second price source, the same decisions, 2013 to September 2025:** the numbers hold. 29,668 of 38,259 picks exist there, results agree with a correlation of 0.87 and the same sign in 97%. Line 0: +$16,588, -$890, +$7,073 (ours +$18,022, -$879, +$13,283 to December 2026). Line 3: +$16,742, -$1,819, +$7,598. So 2014's big year is real gold moves, not a data fault.
**But a few days carry it.** The 40 best picks come from some ten moves: 12 April 2013 (gold's crash), 27 May 2014 (13 trades on one fall), 2 September 2014, 6 August 2021, 19 February 2019. Without its best 1% of trades line 0 loses 1,281 risks, line 3 on the other source keeps 428. Many trades on one move are one bet, so the real number of independent wins is far smaller than the count.
**2005 to 2008, never used before:** line 0 +$2,380 with a worst drop of $8,286 (7,780 orders: 1,680 real wins, 3,154 tiny wins, 2,946 losers; 62.1% above zero; 2005 and 2006 -$5,647, 2007 and 2008 +$8,027; t 0.41). Line 3 +$1,748, worst drop $4,351, t 0.42. Random picks as many lose $23,202 and $13,528. The brain ranks a little better than chance there too (0.53 to 0.56), on years it never saw.
**Verdict: it does not pass and is not fit for real money.** There is a small real skill, it is there on every ground, and it is not big enough to pay the costs and the bad years with a worst drop a $10,000 account can stand.
