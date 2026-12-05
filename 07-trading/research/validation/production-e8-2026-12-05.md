# A399: quant brain bot made production ready, with the E8 account rules

Akhil, 5 Dec 2026: "Make it production ready for real money and use the same EA account rules I will deploy bot". Reading taken: "EA account rules" = the E8 Pro $10K rules already in `presets/E8_Pro_10K_challenge.set` (the only account rules the EA has); "it" = the brain bot at the last setting he asked for (19 strategies, target 0.3R, A398). If he meant something else, it goes to the CEO queue.

## 0. Rules, written before any result (trial 360)

**Three parts**
1. **Compile**: a GitHub Actions job (`.github/workflows/ea-compile.yml`) installs MetaTrader 5 with MetaQuotes' own installer on a Windows runner and compiles `EA_XAUUSD.mq5` with MetaEditor. Pass = "0 errors" and an `.ex5` file. Every compile error is fixed in this item. This EA has not been compiled since A376.
2. **E8 preset for the brain**: `presets/E8_Pro_10K_brain.set` = the E8 challenge preset's guard rails, unchanged (risk 0.30% a trade, EA day stop 1.5%, day profit cap 2%, closed-loss cap $150, firm limits 2.5% a day and 8% total, weekend budget 1.5%), with the 19 strategies, the brain cut-off and the 0.3R target.
3. **What happens to an E8 account**: the A398 trade list (53,435 trades, target 0.3R, out-of-sample picks) replayed under the E8 rules.

**E8 replay, fixed now**
- Account $10,000. A challenge starts on the first trading day of every month from Jan 2013 to Jun 2026.
- Size as the EA sizes: lots = risk budget / (stop distance + spread), rounded down to 0.01; if that is zero, 0.01 lot is used when it risks no more than 1.5 x the budget, else the trade is skipped. Budget = 0.30% of the current balance.
- EA day rules: no new trade after the day's closed result reaches -$150 or +2% of the day's opening balance.
- E8 rules: **fail** when the balance is at or under $9,200 (8% static loss) or a day's closed loss reaches 2.5% of that day's opening balance; **pass** when the balance reaches $10,800 (8% target). Open (floating) loss is not modelled, which favours the bot.
- A challenge that neither passes nor fails within 12 months is counted as "still open".
- Reported: number of passes, fails, still open; median days to the end; the same for the first and second half of the starts.

**When real orders are allowed (the gate, decided now; it is the repo's own rule in CLAUDE.md 4 and the A376 E8 rule)**
- Compile passes, and
- the E8 replay passes at least half of its challenges and fails fewer than a quarter, and
- the bot's average R is above zero in both halves of the backtest and over the last two years, and
- two weeks on the demo match the simulator trade for trade within the measured spread.
- Until all four hold, the E8 brain preset ships with `inp_DryRun=true`: the EA runs, scores, sizes and logs every order it would send, and sends none. Arming is one line in the preset and is Akhil's to change; the preset header says which line and what the replay showed.

Not investment advice; Claude is not a licensed adviser. No account is bought, no login or key is handled.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `8d36865`)

**Short answer: the engineering is now production ready (the EA compiles clean for the first time, the E8 rules are wired to the brain, 510 tests pass). The strategy is not: replayed under the E8 rules it failed all 162 challenges and passed none. The E8 brain preset therefore ships log-only; arming it is one line and is Akhil's decision.**

### 1a. The gate
| Gate | Result |
|---|---|
| EA compiles | **Pass.** MetaEditor: `Result: 0 errors, 0 warnings`, `EA_XAUUSD.ex5` 457,578 bytes (Actions run 47506840502 on `8d36865`, includes the A394 brain and A395 scalping code). |
| E8 replay: at least half pass, under a quarter fail | **Fail.** 0 of 162 passed, 162 failed. |
| Average R above zero in both halves and the last two years | **Fail.** -0.064R, -0.075R; last two years -$6,346 at 0.01 lot (A398). |
| Two demo weeks match the simulator | **Not run.** Needs the bot on Akhil's demo (C119). |

### 1b. E8 Pro $10K replay of the A398 trade list (target 0.3R, 70.7% wins)
| Starts | Passed (+8%) | Failed (8% loss or 2.5% day loss) | Still open after 12 months | Median days to fail | Median trades before failing |
|---|---|---|---|---|---|
| All 162 (Jan 2013–Jun 2026) | 0 | 162 | 0 | 60 | 532 |
| First 81 (2013–Sep 2019) | 0 | 81 | 0 | 106 | 601 |
| Last 81 (Oct 2019–Jun 2026) | 0 | 81 | 0 | 38 | 465 |

- Fastest failure 10 days, slowest 357 days. 161 ended on the 8% loss line, 1 on the 2.5% day rule. No challenge ever reached +8%. Every row: `production-e8-challenges-2013-2026.csv`.
- Arithmetic check: about 530 trades x $30 risk x -0.072R = about -$1,100; the loss line is -$800. The replay is the backtest's loss per trade at E8's size, nothing more.
- One change from section 0: lots are capped at 0.10 (the EA's `inp_MixMaxLot` default, which the E8 presets do not override). Found while writing the replay; it makes the bot lose slower (median 60 days against 49 without the cap), and the pass count is 0 either way.
- Floating loss is not modelled and E8 also breaches on equity, so the real account would fail no later than this.

### 1c. What ships
- `.github/workflows/ea-compile.yml`: compiles the EA on every change to it. First run green in 85 seconds. No login, no secrets.
- `presets/E8_Pro_10K_brain.set`: E8 challenge guard rails unchanged + 19 strategies + brain + 0.3R target, `inp_DryRun=true`. The header gives the replay result and names the one line that arms it.
- `research/e8_account.py`, `tests/test_e8_account.py` (8).

### 1d. What production ready does and does not mean here
- Ready: the code builds, the guards are the audited E8 set (A336, A347), sizing and limits are tested, every order the bot would send is logged.
- Not ready: there is no evidence the bot makes money, and consistent evidence over 53,435 trades that it loses about 7% of the risk on each. A paid challenge run on it would be expected to end on the loss line in about two months.

Run again: `cd 07-trading && python3 research/brain_win67.py /tmp/gold_m1_stitched_srv.parquet /tmp && python3 research/e8_account.py /tmp/brain-win67-all-trades-2013-2026.csv`. Not investment advice.
