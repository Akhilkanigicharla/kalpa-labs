# Stronger self-updating for the half-hour brain (A660, written 1 January 2027 before any result)
Akhil, 1 January, 8:01 PM: "You mentioned skill faded that is why earlier in our conversation I said self updating brain right why didn't you implement". His first ask was on 25 December: the gold brain must learn by itself.
Simulated. What was already on in the test that faded (line 5 of high-win-2027-01-02.md): every quarter a new brain from all earlier half hours, a trade counts half as much for every 3 years of age. What was missing: anything faster, learning from its own trades, and the same renewal inside the bot itself.

## The lines. Everything is learned only from half hours that had ended 10 days before the month
| Line | Renewal |
|---|---|
| 0 | as it is: every quarter, half weight for every 3 years |
| 1 | every month, half weight for every 3 years |
| 2 | every month, half weight for every year |
| 3 | every month, half weight for every 6 months |
| 4 | every month, half weight for every 3 years, and its own trades (the picks of line 0 that had ended) count 5 times: it learns from its own mistakes and wins |
| 5 | every month, half weight for every 3 years, and an input is switched off for the month when its link with the result over the last 12 months points the other way than in the 36 months before, or is next to nothing (under 0.01). At least 20 inputs stay |
| 6 | each month the brain of 1 to 5 that ranked best over the last 12 months takes over |
| 7 | the average of 1 to 5 |
| 8 | the line chosen among 0 to 7, and a drift alarm: when its ranking over the last 3 months (every half hour, not only its picks) is under 0.51, half the lot until it is back. No trade is skipped |
| 9 | the same alarm, but the whole half-hour part rests until it is back (his "switch off what stopped working") |
Three seeds each instead of five, to keep the machines free; line 0 is also shown with three.

## The choice and the marks
Lines 0 to 7 on 2013 to 2021 only: at least 3 trades a day, then the most profit for each dollar of worst drop. Passes only with a profit in 2013 to 2021, 2022 to 2024 and 2025 to 2026, a worst drop under $2,000, t of at least 3.0 over 2013 to 2024 (about 630 tries so far), and then the same sign on the second price source.
**"The fade is smaller"** is a question of its own, answered for every line: the ranking (0.5 = no skill) and the result a trade before costs in 2022 to 2024 against line 0. It counts as smaller only when both are better and the dollars of 2022 to 2024 are too.
Whatever comes out, the renewal goes into the final bot, because he asked for it; which pace it gets follows the choice above.
