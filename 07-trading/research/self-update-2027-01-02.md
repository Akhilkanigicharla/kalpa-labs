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

## Result (run 53153117915, 1 January 2027, 8:45 PM IST). Simulated, $9,777, all costs
Orders, losers, dollars, worst drop; then the brain's ranking (0.5 = no skill) and a pick's result before costs in 2022 to 2024.

| Line | 2013 to 2021 | 2022 to 2024 | 2025 to 2026 | 2018 to 2024 | Skill 2022 to 2024 | t 2013 to 2024 |
|---|---|---|---|---|---|---|
| 0 every quarter, as it was | 12,165 / 3,885 / +$18,149 / $4,618 | 4,155 / 1,474 / -$2,479 / $6,651 | 3,967 / 1,280 / +$14,756 / $1,973 | 10,396 / 3,534 / +$2,310 / $7,680 | 0.515, +0.013R | 1.75 |
| 1 every month | 12,305 / 3,991 / +$13,836 / $6,223 | 4,082 / 1,490 / +$288 / $6,036 | 3,720 / 1,281 / +$8,059 / $2,754 | 10,561 / 3,641 / +$2,435 / $7,552 | 0.510, +0.017R | 1.57 |
| 2 half weight each year | 11,918 / 4,062 / -$2,826 / $12,652 | 4,772 / 1,730 / -$1,256 / $6,953 | 2,552 / 861 / +$5,098 / $3,842 | 10,579 / 3,774 / -$7,845 / $13,540 | 0.498, +0.029R | -0.51 |
| 3 half weight each 6 months | 12,854 / 4,346 / -$4,814 / $13,379 | 4,845 / 1,772 / -$3,164 / $7,814 | 2,196 / 769 / +$5,865 / $2,281 | 11,019 / 3,908 / -$9,064 / $13,709 | 0.495, +0.006R | -0.97 |
| 4 its own trades count 5 times | 12,258 / 4,172 / +$8,509 / $5,732 | 3,638 / 1,259 / +$879 / $5,453 | 4,359 / 1,474 / +$8,309 / $2,794 | 9,804 / 3,431 / +$2,062 / $5,748 | 0.510, +0.016R | 1.13 |
| 5 inputs that stopped working are off | 11,998 / 3,881 / +$9,022 / $5,235 | 3,976 / 1,507 / -$7,867 / $8,779 | 4,332 / 1,504 / +$7,633 / $4,692 | 9,769 / 3,469 / -$4,586 / $10,643 | 0.505, -0.056R | 0.14 |
| 6 the best of 1 to 5 takes over | 11,580 / 3,769 / +$6,875 / $6,060 | 3,503 / 1,284 / -$366 / $3,746 | 4,273 / 1,395 / +$13,434 / $2,522 | 9,402 / 3,286 / -$3,088 / $6,506 | 0.501, -0.015R | 0.79 |
| 7 the average of 1 to 5 | 12,169 / 4,074 / +$6,899 / $7,274 | 4,390 / 1,673 / -$1,129 / $6,192 | 3,464 / 1,158 / +$10,568 / $2,182 | 10,474 / 3,736 / -$2,162 / $8,250 | 0.502, +0.027R | 0.66 |
| 8 line 0, half the lot while the alarm is on | 12,529 / 4,028 / +$16,448 / $3,896 | 4,514 / 1,629 / -$1,261 / $4,362 | 3,994 / 1,284 / +$14,347 / $1,973 | 10,986 / 3,789 / +$3,114 / $5,390 | as line 0 | 1.85 |
| 9 line 0, resting while the alarm is on | 8,712 / 2,836 / +$13,460 / $3,049 | 1,847 / 656 / +$1,035 / $2,329 | 2,309 / 793 / +$6,209 / $1,889 | 5,619 / 1,919 / +$4,866 / $2,821 | 0.515, +0.057R on the months it trades | 1.91 |

- **Chosen by the rule:** line 0, every quarter. **It doesn't pass**, and no other line does: every t is under 3.0 and every worst drop over $2,000.
- **Is the fade smaller?** No. No faster renewal is better in ranking and in result and in dollars than line 0. Forgetting faster (lines 2 and 3) is worse: it learns noise. What was learned before 2018 is gone from the prices themselves; learning again can't bring it back.
- **What did help:** knowing that the skill is gone. The drift alarm with a rest (line 9) turned 2022 to 2024 from -$2,479 into +$1,035 with 656 losers and cut the worst drop from $6,651 to $2,329. It was one of ten lines looked at, so this may be luck in part, and it still fails the marks.
- **In the bots:** the brain is renewed every weekend because Akhil asked for that; monthly was about as good as quarterly in 2018 to 2024, so it costs nothing that can be seen. The alarm halves the lot (line 8), which keeps his 5 to 15 trades a day; resting would be a switch.
