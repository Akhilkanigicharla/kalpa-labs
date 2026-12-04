# A378: Akhil's own bot collection, re-tested with the corrected method (5 Dec 2026)

Akhil (5 Dec 2026) uploaded 12 files and said "use all of this and update with latest":
GoldTrend.mq5, ICT_RR_HYBRID_5ERS.mq5, RAJA_HHLL_FVG_EA.mq5 (+ the RAJA indicator), XAUUSD_ICT_Sweep_EA.mq5,
Fib_xauusd.pdf (Fib618_Continuation_V5), WakaWaka_EA.mq5, XAUUSD_EA_Architecture.md (twice),
XAUUSD_ICT_EA_strategy_spec.md, EA_XAUUSD_Phase5.zip, STOCK_INTRADY_BOT.zip.

What each file is:
- EA_XAUUSD_Phase5.zip: the 35-file EA our repo's EA grew from (same files minus CMixEngine and CMSNREngine).
- STOCK_INTRADY_BOT.zip: password-locked (15 files: app.py, broker.py, trader.py, login/token scripts). Not
  opened. Claude does not ask for or handle passwords; it also seems to hold broker login code.
- The six gold bots and the two design docs were first tested on 3 Dec (`drive-bots-standalone-2026-12-03.md`)
  on H1 bars only (plus 60 days of M15), and compared with a bot result that A375 has since shown to be wrong.
What is new here: (1) the simulator behind that test gets the no-edge check; (2) each bot runs on the timeframe
its own header names (M5 / M15) over 17 years of minute data instead of 60 days; (3) one fixed cost.
The uploaded code is not copied into the repo (no licence stated; `research/drive_bots_standalone.py` is our own
re-implementation of the rules from 3 Dec).

## 0. Pass rules (written and committed before any result)
Data: HistData M1 2009-03 to 2026-01 resampled to M5, M15 and H1; broker server time for session filters.
Cost $0.40/oz round trip, stress $0.80. Risk $30 a trade as on 3 Dec. Entries and exits as each bot defines them,
through `drive_bots_standalone.py` unchanged.
No-edge check first: every bot on real gold minute moves with random signs (2014–2021, M15 and H1, 3 seeds,
zero cost). The simulator is usable if the average R of each bot lies between −0.08 and +0.05.
Runs: GoldTrend M15 and H1; ICT Sweep H1; ICT RR Hybrid M5, M15 and H1; RAJA M15 and H1; Fib618 M5, M15 and H1;
Architecture doc (ATR-scaled, and the "loose" variant) H1. 13 runs = 13 trials (trials count 148 + 13 = 161).
PASS for a run: at least 300 trades; average R ≥ +0.05 after cost in both halves of its trades; average R > 0
at $0.80; profit above the average of 20 random-entry runs with the same stops and targets.
WakaWaka is not re-run: a no-stop martingale grid on FX crosses was shown on 3 Dec to breach E8 limits within
weeks and to lose 94% on the long run; nothing in the corrected method changes that.
If a run passes: holdout on 2004–2009 H1 (H1 runs) or a no-edge-checked EA port (M5/M15 runs) is the next step.
If none passes: say so; the bot stays as rebuilt in A376.

## 1. Results (run 5 Dec 2026, after the rules above were committed in `dcf5c4d`)

**Short answer: 0 of 13 runs pass. No bot in the collection makes money over 2009–2026 after costs, on any timeframe its own header names. The bot stays as rebuilt in A376. Trials count is now 161.**

### 1a. No-edge check of the simulator (gold minute moves with random signs, 2014–2021, zero cost, 3 seeds)

| Bot and timeframe | No-edge avg R | Trades | Inside −0.08 to +0.05? |
|---|---|---|---|
| goldtrend 15min | +0.037 | 11,290 | yes |
| goldtrend 1h | +0.036 | 6,593 | yes |
| ict_sweep 1h | -0.085 | 349 | NO |
| hybrid 15min | +0.019 | 4,068 | yes |
| hybrid 1h | -0.113 | 865 | NO |
| raja 15min | +0.045 | 3,945 | yes |
| raja 1h | +0.055 | 1,026 | NO |
| fib 15min | +0.089 | 4,813 | NO |
| fib 1h | +0.062 | 2,194 | NO |
| architecture 1h loose | -0.100 | 927 | NO |
| architecture 1h (ATR-scaled) | +0.123 | 5 | too few trades to say |

Six of the ten checked simulators are outside the band, so their numbers need care:
- Too generous (fib 15min +0.089, fib 1h +0.062, raja 1h +0.055): the real results below are flattered, and they still lose. Fail stands.
- Too harsh (ict_sweep 1h −0.085, hybrid 1h −0.113, architecture loose −0.100): the simulator alone cannot condemn these three. The fair check for them is random entries through the same simulator (same bias): random entries beat them in 75%, 100% and 70% of runs. Verdict: not proven, and no reason to think there is an edge.
- The 5-minute runs were not part of the no-edge plan (M15 and H1 only); they lose by more than any plausible simulator error (−0.29R and −0.30R).
- Architecture loose is the only run whose real result (−0.013R) sits clearly above its own no-edge figure (−0.100R). It is still below random entries (−$183 against +$463), so the gap is gold's own rise, not the setup.

### 1b. Real gold, 2009-03 to 2026-01, $0.40 cost, $30 risk a trade

| Bot and timeframe | Trades | Win % | Avg R | Profit | Worst drop | Years + | 1st half R | 2nd half R | R at $0.80 | Random-entry avg profit | Random runs that beat it | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| goldtrend 15min | 10,451 | 34% | -0.109 | -34,046 | -35,691 | 2/18 | -0.119 | -0.098 | -0.229 | -38,340 | 15% | fail |
| goldtrend 1h | 4,721 | 34% | -0.067 | -9,427 | -9,891 | 3/18 | -0.050 | -0.083 | -0.159 | -14,492 | 0% | fail |
| ict_sweep 1h | 205 | 33% | -0.093 | -575 | -977 | 5/17 | -0.007 | -0.179 | -0.150 | -460 | 75% | fail |
| hybrid 5min | 4,644 | 34% | -0.289 | -8,302 | -9,463 | 3/18 | -0.252 | -0.325 | -0.611 | -11,744 | 5% | fail |
| hybrid 15min | 2,624 | 35% | -0.489 | -1,612 | -2,810 | 9/17 | -0.180 | -0.799 | -1.021 | -5,390 | 5% | fail |
| hybrid 1h | 800 | 32% | -0.139 | -1,815 | -2,403 | 7/18 | -0.203 | -0.075 | -0.233 | +35 | 100% | fail |
| raja 15min | 1,977 | 38% | -0.129 | -7,643 | -7,756 | 3/18 | -0.028 | -0.229 | -0.322 | -12,142 | 0% | fail |
| raja 1h | 462 | 41% | -0.114 | -1,574 | -2,129 | 7/18 | -0.077 | -0.151 | -0.210 | -1,162 | 60% | fail |
| fib 5min | 15,386 | 25% | -0.297 | -136,872 | -137,187 | 1/18 | -0.333 | -0.260 | -0.574 | -129,400 | 95% | fail |
| fib 15min | 5,806 | 28% | -0.156 | -27,156 | -27,261 | 0/18 | -0.149 | -0.163 | -0.335 | -33,071 | 0% | fail |
| fib 1h | 1,999 | 30% | -0.094 | -5,656 | -6,428 | 3/18 | -0.157 | -0.031 | -0.185 | -6,162 | 45% | fail |
| architecture 1h (ATR-scaled) | 2 | 50% | -0.040 | -2 | -37 | 1/2 | +1.144 | -1.223 | -0.090 | +10 | 50% | fail |
| architecture 1h loose | 471 | 41% | -0.013 | -183 | -1,049 | 7/18 | -0.074 | +0.047 | -0.050 | +463 | 70% | fail |

Profit is in dollars on a fixed $10K account at $30 a trade; a figure below −$10,000 means the account would have been emptied long before the end.

### 1c. What the numbers say
1. **Faster is worse.** Every bot loses more per trade on M5 and M15 than on H1 (Fib618: −0.09R on H1, −0.16R on M15, −0.30R on M5). The stop is smaller on fast charts, so the same $0.40 cost eats a bigger share of each trade.
2. **Some filters do help, but not enough.** GoldTrend H1, RAJA M15 and Fib618 M15 beat all 20 random-entry runs: their filters lose less than blind entries with the same stops. They still lose money in both halves.
3. **The claim in the Hybrid file** ("+$468 / 45% WR / PF 1.67" over three weeks in May–June) is a three-week sample. Over 17 years the same rules give 32–35% wins and a loss on every timeframe.
4. **Architecture doc, as written:** 2 trades in 17 years. Its filters almost never line up, as A315 and the 3 Dec test found.
5. **WakaWaka:** not re-run (section 0). No stop + martingale grid; never run it.

### 1d. Limits of this test
- One data source (HistData M1) and a fixed cost; the real broker spread is still unmeasured (A361).
- The rules are our reading of each file; trailing stops and partial closes are modelled on bars, not ticks.
- STOCK_INTRADY_BOT.zip was not tested (password-locked, see top).

Run again: `cd 07-trading && python3 research/own_bots_retest.py /path/xauusd_M1.parquet` (about 4 minutes). Numbers: `reports/own-bots-retest-2026-12-05.json`. Research only, not investment advice.
