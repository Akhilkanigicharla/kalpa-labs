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
