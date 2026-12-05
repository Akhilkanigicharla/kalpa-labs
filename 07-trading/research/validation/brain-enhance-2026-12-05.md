# A421: three enhancements to the all-timeframes brain (rules written before any result)

Akhil, 5 Dec 2026: "Do enhancement to brain". Research only, not investment advice.

## 0. Rules (pushed before the code is run)

**Reading of the request (assumption, logged):** the brain to enhance is the all-timeframes brain (A420). Its weakness is measured: it earns the most (+21.8R a year) but its worst drop is 81.9R and it fails 76 of 186 E8 replays. So "enhancement" here means: keep the extra profit of the lower timeframes, cut the drop, pass E8 as often as the session brain. Other reading (more new strategies) is not taken: 430 trials say the edge on small charts is thin and adding rules has not helped.

**Three known techniques, each fixed in advance (no tuning):**

1. **Earned size (Kelly 1956, Thorp):** a rule is sized by its own past record, mean R divided by the variance of R. Each 1 January, for each lower-timeframe member (H1, M30, M15, M5), using only its trades closed before that date: weight = min(1, its mean/variance divided by the 12h member's mean/variance). Weight 0 until both it and the 12h member have 100 closed trades, and 0 in any year its past mean is not above zero. The session-brain members (12h, H4, news) stay at weight 1.
2. **Trend-strength gate (Wilder 1978):** the lower-timeframe members are all trend bets, so they may enter only when the last completed daily bar has ADX(14) above 25, Wilder's own threshold for "trending". Session-brain members are not gated.
3. **Cushion sizing (CPPI, Black and Perold 1987; Grossman and Zhou 1993):** in the account, risk per trade = set risk x (balance - loss limit) / (start balance - loss limit), never above the set risk. On E8 $10K: x (balance - 9,200) / 800. The closer the account is to the limit, the smaller every trade.

**Trials:** all seven combinations of the three (1, 2, 3, 1+2, 1+3, 2+3, 1+2+3) = trials 431 to 437. Nothing else is tried in this item.

**Data and method:** the A420 trade list (`all-timeframes-brain-trades-2009-2026.csv`, R rounded to 3 places, so totals can differ from A420 by 0.1R), daily bars from the same M1 file in server time, the same E8 Pro $10K replay from the same 186 monthly starts, at 0.50% and 0.30% risk.

**Pass rule (the more-money rule, unchanged since A406):** a combination wins only if it has more risk-weighted R a year than the session brain (+13.2R) AND no fewer E8 passes at 0.50% than the session brain (185 of 186). If several win, the pick is the one with the most R a year. For technique 3 alone the session brain is also replayed with cushion sizing, so the comparison is like for like.

**What ships:**
- A winner: its rules go into the EA (off by default), compile must be green, and `E8_Pro_10K_brain.set` moves to it, still log-only (`inp_DryRun=true`).
- No winner: the E8 preset does not move. The combination with the most E8 passes at 0.50% replaces the weights/switches in `Demo_AllTF_10K.set` only if it beats the A420 brain on both E8 passes and worst drop; the report says plainly that the rule was not met.
- Either way every number is reported, including the ones that got worse.

**Known limits, stated now:** all members were found on this data; technique 1 is walk-forward (no future data) but 2 and 3 are single fixed settings judged on the same history; the replay has no floating loss; a $10K account cannot place very small weights (0.01 lot minimum), so technique 1 will skip trades there that a larger account would take.

## 1. Results (run 6 Dec 2026; section 0 pushed first in `714eedf`)

**Short answer: the rule was met, by a small margin. The pick is "earned size + cushion sizing": +13.8R a year against the session brain's +13.2R, with the same E8 result (185 of 186 passed, 0 failed at 0.50%). The honest size of the gain is +0.6R a year, and since 2018 the pick is behind the session brain (+10.3R against +11.3R a year). The most useful thing found is cushion sizing: with it, no variant failed a single replayed challenge.**

### 1a. All rows (E8 columns: passed / failed / closed for 60 idle days, of 186; median days to pass)

| Brain | Trades a year | R a year | Worst drop | 2026 | E8 at 0.50% | Days | E8 at 0.30% | Days |
|---|---|---|---|---|---|---|---|---|
| session brain | 69 | +13.2R | 16.6R | -0.8R | 185 / 0 / 0 | 379 | 181 / 0 / 5 | 685 |
| session brain + cushion sizing | 69 | +13.2R | 16.6R | -0.8R | 185 / 0 / 0 | 414 | 181 / 0 / 5 | 711 |
| all-timeframes brain (A420) | 531 | +21.8R | 81.9R | +49.0R | 110 / 76 / 0 | 118 | 133 / 49 / 4 | 290 |
| earned size | 419 | +13.8R | 46.6R | +8.4R | 147 / 39 / 0 | 284 | 172 / 9 / 5 | 597 |
| ADX gate | 275 | +17.2R | 54.3R | +18.3R | 126 / 60 / 0 | 203 | 154 / 29 / 3 | 404 |
| cushion sizing | 531 | +21.8R | 81.9R | +49.0R | 129 / 0 / 57 | 196 | 128 / 0 / 58 | 308 |
| earned size + ADX gate | 196 | +13.3R | 28.5R | +4.0R | 162 / 24 / 0 | 338 | 181 / 0 / 5 | 669 |
| **earned size + cushion sizing** (the pick) | 419 | +13.8R | 46.6R | +8.4R | 185 / 0 / 0 | 360 | 181 / 0 / 5 | 643 |
| ADX gate + cushion sizing | 275 | +17.2R | 54.3R | +18.3R | 134 / 0 / 52 | 241 | 136 / 0 / 50 | 408 |
| earned size + ADX gate + cushion sizing | 196 | +13.3R | 28.5R | +4.0R | 185 / 0 / 0 | 395 | 181 / 0 / 5 | 716 |

- Winners under the rule: earned size + cushion sizing, earned size + ADX gate + cushion sizing. Pick = the one with more R a year.
- **Earned size** is what cut the drop: the lower timeframes' own records earn them 4% to 20% of a full trade (2027 weights: H1 0.1957, M30 0.0837, M15 0.0579, M5 0.0388), not the 12.5% to 50% set by hand in A420. At that size they added +11.2R in 18 years in total (H1 +6.9R, M30 -1.3R, M15 +2.8R, M5 +2.8R).
- **Cushion sizing** removed every failure in every variant. Where the trades are big (A420 weights) the account then gets stuck instead: 57 of 186 closed for 60 idle days, because near the limit even 0.01 lot is too big to place. With earned size it does not get stuck: 39 failures became 38 passes.
- **ADX gate** (daily ADX above 25 on 46% of days) dropped about half of the lower-timeframe trades and the worst drop from 81.9R to 54.3R, but also cut profit (21.8R to 17.2R a year) and did not fix E8 (126 passed, 60 failed). It is not in the pick and not in the EA.
- Cushion sizing on the session brain alone changes nothing in pass counts and is a little slower (median 414 days against 379 at 0.50%): that brain never came near the limit in these 186 starts.

### 1b. What this means on a $10K account today
- At the earned weights and 0.30% risk, 0 of the 1,009 lower-timeframe trades of 2025-26 could be placed on $10K (0.01 lot would risk more than 1.5 times the budget); at 0.50% risk, 2% to 12%. Gold's stops are now too wide for those sizes. On a $100K account 93% to 100% would be placed.
- So on the $10K E8 preset the pick behaves today as the session brain plus cushion sizing. The lower-timeframe profit in the table comes mostly from years when gold was cheaper and its stops smaller.
- Split by time (risk-weighted R a year): to 2017 pick +17.4R, session +15.1R; from 2018 pick +10.3R, session +11.3R; last two years pick +47.4R in total, session +38.9R.

### 1c. What was built
- `research/e8_account.py::replay(..., cushion=True)`; `research/brain_enhance.py` (Wilder ADX, walk-forward Kelly weights, the seven combinations).
- EA: `inp_MixCushionSizing` (default false) and `CushionMult()` in `CMixEngine.mqh`: risk x (equity - firm loss limit) / (start size - firm loss limit), never above 1; it needs `inp_FirmMaxLossPct` set (E8 presets: 8). Compile: 0 errors, 0 warnings (run 47554576478, commit `bc4051c`, .ex5 473,392 bytes).
- `E8_Pro_10K_brain.set` moves to the pick as section 0 said: the four lower-timeframe weights for 2027 and `inp_MixCushionSizing=true`. Still `inp_DryRun=true` (log-only); every guard rail unchanged. No other preset changes.
- Tests: ADX against an independent Wilder average; earned size uses only the past; the gate uses the last completed day; cushion in the replay; the EA formula transcribed line for line equals the replay formula; preset equals the report.

### 1d. Limits
- 437 trials to date. A +0.6R a year margin is well inside what chance alone produces across that many trials; treat the pick as "no worse than the session brain on E8, with a brake", not as a proven gain.
- Assumption made while building (not spelled out in section 0): in combinations with the gate, a member's earned size is computed from its gated trades.
- The EA's cushion uses equity (open trades included); the replay uses closed balance. The EA also stops all trading at its own floor (9,300 on E8 $10K), which the replay does not model.
- The earned weights are refreshed once a year by re-running the script; the preset holds the 2027 values. The replay has no floating loss.

Run again: `cd 07-trading && python3 research/brain_enhance.py /tmp/gold_m1_stitched_srv.parquet` (about 3 minutes). Every trade of the pick: `brain-enhance-trades-2009-2026.csv`. Research only, not investment advice.
