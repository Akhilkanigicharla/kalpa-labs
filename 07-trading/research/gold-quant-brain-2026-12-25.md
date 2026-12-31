# A585 Quant-grade gold brain: plan and choice rule (written 25 Dec 2026, before any result)

Akhil, 25 Dec 8:46 AM IST: "I am saying quant level ml best version ... use your best resources and fix them according
to my ask". Research only: no server, no orders, no preset. Nothing goes on the demo without his yes to the numbers.

## 1. Faults found in the earlier brain tests, fixed here
| Fault | Where | Fix |
|---|---|---|
| Order-block zone marked dead up to 1 hour before the H1 bar that kills it has closed (sees later prices) | reel_patterns_ob.ob_zones, used by final_features G2 | gq_inputs.ob_zones: a zone dies at the close of that bar |
| Dollar index used the day after its date. The Fed publishes H.10 once a week, Mondays 4:15 PM New York | quant_ml_parts.macro | usable from the Wednesday after the week it belongs to |
| Real and nominal yields, VIX used over the weekend before they are out | quant_ml_parts.macro | usable from midnight after the next business day |
| CFTC positions usable Friday 3:00 PM New York; they are released at 3:30 PM, and weeks later in the 2018-19 and 2025 government shutdowns | final_features G7 | usable from Saturday 00:00; shutdown weeks only from 9 Mar 2019 / 1 Jan 2026 |
| Lot sizer tested with fractions of the minimum lot. The bot rounds to 0.01 lot and SKIPS a trade when 0.01 lot risks more than 2x the budget, so a "0.5x" trade is often no trade | size_brain_export, final_brain | gq_sim.account uses the bot's own Lot() rule |
| No overnight fee (swap) | all exits research | demo broker's logged $12.60 (buy) / $4.60 (sell) per lot per night, three nights on Wednesday |
| Daily limits not applied after the exits changed | final_brain | 10 trades a day, 2 losses a setup a day, 2 open a setup, 1% day stop, 2% open risk, as the preset |

## 2. What is tested
- **Entries:** the demo's own entries (v2.0 list: v1.9 setups + forecast gate), OANDA 1-minute, 2010 to 11 Dec 2026.
- **Exits:** simulated minute by minute with his two rules always on: a losing trade ends only at its stop
  (research/no_loss_close.py) and the first lock is entry + max(0.05R, 2 spreads + $0.10).
  A his rule; C +0.5R to breakeven then the setup's own exit; D C plus +0.5R locked at +1.5R; B v2.2 (first lock at +1.5R).
  Since 25 Dec the EA closes a trade itself only when it is one more spread in profit (A589), and that close slips like a
  stop; the test does the same.
  Menu R = A, C, D: every trade follows his breakeven rule. Menu F = A, B, C, D, as the demo's exit brain may pick B now.
- **Costs:** spread $0.20, slippage $0.05 on stops and $1.00 after market pauses and at 8:30 AM / 2:00 PM New York,
  swap. "Double" adds another $0.20 an ounce to every trade. All choices are made on DOUBLE costs.
- **Label:** the trade's net R at double costs under each exit (triple barrier: first of stop/lock, own exit, time),
  clipped to -1.5..8. The brain is a meta-label: the setups say where and which way, the brain picks exit and size.
- **Inputs:** Q = every idea from Akhil's list that can be read at the entry minute (top-down 4H/1H/15M/5M, order
  blocks, FVG, candles, VWAP + RVOL, EMA 9/21/50, Turtle range, opening/closing candle, sessions, levels, psychology,
  news tone) + volatility regime (ATR rank, 2-state HMM, forward-filtered) + official macro (dollar, real and nominal
  10-year yields, VIX, CFTC gold positions, scheduled US news). E10 = the 10 the EA has now. E20 = the 20 of Q with the
  most LightGBM gain on trades closed before 2014 only, fixed for all years.
- **Look-ahead test, on every input:** for 60 random entries, all prices from the entry minute on are replaced by
  rubbish and the inputs are rebuilt. An input that changes on any of them is dropped from the run and named.

**Changes made on 25 Dec after a run stopped, before any model result had been seen** (that run got as far as the look-ahead
test: 102 inputs, 2,460 trades compared, none changed):
- The trade list used by every earlier test starts in 2016, not 2010. The same code is now also asked for 2010-2015, and
  those years are only training data. From 2016 on the list stays exactly as it was. The yearly setup gate runs from 2011
  for the early years (each year learning from earlier ones only); the forecast gate has no history before 2017, so
  trades before that pass it unfiltered, as 2016 always did.
- Exit rule and slippage of a bot close brought to the EA's A589 rule (section 2).
- One clock: Core/CClock.mqh in the EA (New York + 7 h, the clock of the prices and the trade list). My own second clock
  file was removed.

## 3. Models (8), policies (4): 32 versions, all listed, none added later
base (shrunken average per setup) · ridge on Q · LightGBM on E10 · on E20 · on Q (5 seeds) · TabICLv2 on Q (tabular
foundation model) · GRU on the last 96 M15 bars + Q (sequence model) · ENS = plain average of ridge, LightGBM Q, TabICLv2, GRU.
Each predicts net R for every exit; the exit with the highest prediction in the menu (R or F) is used.
- Size-only: top third of predictions 1.5x, middle 1x, bottom third 0.5x but never under 0.01 lot when 1x would trade
  (every trade kept, as Akhil chose on 24 Dec).
- May-skip: the same, and a bottom-third trade with a negative prediction is skipped. Needs Akhil's own yes, because he
  chose to keep the trades.
- Thirds come from the previous two years' out-of-sample predictions, never from the test year.

## 4. Testing
Walk-forward by year, test years 2015-2026. Training uses only trades whose every exit had closed 10 days before the
year starts (purged + embargo). 2015-2016 only warm up the size thirds. **Choosing uses 2017-2024 only.** 2025 to Dec
2026 was already looked at twice, so it is a weak check. The real unseen test is the demo from Monday 28 Dec.
Compared on the same years, costs and account rules: demo now (exit brain A/B + sizer, refitted each year), his rule
alone, v2.2 alone, C, D, and the setups' own exits (does not follow his rule, for reference).

## 5. Choice rule (fixed now)
A version is **good enough for the demo** when, on 2017-2024 at double costs, all hold:
1. profit above zero and above the demo setup's;
2. worst drop at most 1.10x the demo setup's;
3. better than the demo setup in at least 5 of the 8 years;
4. a 20-day block bootstrap of the daily difference is above zero in at least 90% of 5,000 draws;
5. beats at least 95 of 100 copies whose predictions were shuffled between trades of the same setup and year;
6. probability of backtest overfitting (CSCV, 16 blocks, all 32 versions) at most 30%.
The choice is made twice and never merged: once among the 16 menu R versions (his breakeven rule on every trade, always
reported first) and once among the 16 menu F versions (marked as breaking his rule on some trades). In each, the highest
profit / worst drop at double costs among the versions that pass is chosen. (Split into two choices on 25 Dec 9:15 AM IST,
before any run had started, after Akhil's words of 24 Dec about his rule being replaced.)
Then the weak check: on 2025-2026 it must make at least the demo setup's profit at double costs, with a drop at most
1.25x. If it fails, nothing is offered from that menu and the next version down is NOT tried.
**Good enough to talk about real money** also needs a deflated Sharpe above 0.95 (all versions ever tried counted: 136
logged trials + about 80 on 24-25 Dec + these 32 = 250) and several weeks of demo profit. That switch is Akhil's own.
Random entries: the same number of trades at the same minute of day on random days with the same side, stop and exit,
100 times, to see whether the entries themselves have an edge under his rule.
If nothing passes, the report says so and says what would be needed.
If TabICLv2, the GRU or ENS wins, the EA cannot run it directly: LightGBM is trained to copy it and that copy must pass
rules 1-6 itself before it is offered.

## 6. Research used (checked 25 Dec 2026)
| Source | Licence | Taken |
|---|---|---|
| soda-inria/tabicl, TabICLv2 (arXiv 2602.11139), 1,561 stars | BSD-3 (code and weights) | the tabular foundation model |
| Prior-Labs TabPFN 2.5 / 3.5; google/tabfm 1.1 | non-commercial weights | not used: trading his money is not research use |
| nvidia/Kumo-Tabular | OpenMDW 1.1 | allowed, not used: one foundation model was fixed in the plan |
| BeyondArena (arXiv 2606.30410), 142 datasets | paper | trees still win on time-ordered data, so LightGBM stays the main model |
| Pretrained time-series models on returns (arXiv 2606.27100); our own A557 benchmark | paper | gains over a random walk are small and rare: no foundation price forecaster is used as a signal |
| Meta-labelling with experts (arXiv 2612.08107) | paper | small gains, no model best everywhere: average the models, do not pick one by eye |
| Lopez de Prado, AFML (triple barrier, meta-label, purge + embargo); Bailey & Lopez de Prado (deflated Sharpe, CSCV) | books, papers | labels, testing, choice rule; own code |
| eslazarev/purged-cross-validation 71 stars, skfolio 2,816 stars | MIT, BSD-3 | read for method, not installed |
| microsoft/qlib 51,403 stars | MIT | yearly rolling refit idea; its stack is for many stocks |
| hudson-and-thames/mlfinlab 4,993 stars | not open | not used |
| Fed H.10 / H.15, CFTC release pages | official | release times in section 1 |

## 7. How it finishes without a session, and what comes next
The workflow "Gold quant brain A585" (branch gold-quant-brain) needs nobody: prep, then the models side by side with each
year saved as it is done, then a job that finishes whatever stopped, then the judge. The judge applies section 5 by itself and
commits research/validation/gq-brain-result.md (the table), reports/gq-brain-result.json and the verdicts in
research/trials.csv, and sends Akhil's own Telegram a short summary. If it did not start or failed before the judge: run it
again from the Actions page, or push any change to research/gq_run.py on this branch.
Whoever carries on (Claude, the company brain or a person):
1. Read the table. If it says "Not complete", restart the failed jobs; choose nothing from a partial table.
2. Check three lines in the prep log first: CLOCK (smallest gap must be at +0h), LOOKAHEAD_TEST (changed must be empty or
   the named inputs dropped), LIST_CHECK (almost all trades from 2016 on in both builds).
3. Tell Akhil the numbers as simulated, in this order: best version that keeps his breakeven rule on every trade, best
   mixed version (it breaks his rule on some trades), demo setup, his rule alone, v2.2; with losing trades, worst drop and
   losing years. If nothing passed, say so and suggest no change.
4. Only if a version passed AND Akhil says yes to its numbers: write it into the EA (trees as in
   research/exit_brain_export.py, clock from Core/CClock.mqh), prove Python and the EA pick the same exit and size on 25 or
   more real trades, then hand it to the gold bot task for the demo. A TabICLv2, GRU or ENS winner first needs the LightGBM
   copy of section 5. No other change to the demo, never to a real account, never a loosened check.

## 8. Result (run 51745759453, 25 Dec 2026, finished 3:15 PM IST; all figures simulated)
**No version passed.** All 32 lost money over 2017-2024 at double costs (rule 1), so nothing is offered for the demo and the
next step of section 7 (export) does not start. Checks before reading: clock gap smallest at +0h ($0.195), look-ahead test
none of 102 inputs changed (2,460 trades), 13,033 of 13,239 trades from 2016 on are the same in both list builds.

| $10K, 0.25% a trade | 2017-2024 double | Worst drop | Losing years of 8 | 2017-2024 normal | 2025-2026 double |
|---|---|---|---|---|---|
| Best that keeps his rule on every trade (LightGBM, 20 inputs, may skip) | -$1,234 | $2,768 | 6 | +$1,127 | +$898 |
| Best mixed, breaks his rule on some trades (average of 4 models, may skip) | -$140 | $3,223 | 4 | +$2,361 | +$2,576 |
| Demo now (v2.6 brain + sizer) | -$3,775 | $4,523 | 6 | -$967 | +$2,014 |
| His rule alone | -$4,331 | $4,578 | 7 | -$1,652 | +$147 |
| v2.2 alone | -$2,276 | $3,794 | 5 | +$280 | +$3,027 |

- The new brains lose less than the demo setup, mostly by skipping about a quarter to a third of the trades. They do not turn the entries into a
  profit: predictions rank trades under his exits barely better than chance (rank correlation 0.02 to 0.04).
- The entries are better than random ones (beat 99 to 100 of 100 random copies under every exit), but the edge is about as
  large as the costs: under his rule -0.05R a trade at double costs, under the setups' own exits +0.04R.
- 2020 and 2026 (strong trends) make the profit; 2018, 2021 and 2023 lose under nearly every version.
- The untested ideas (day candle, yesterday's candle, London first hour, last trades lost or won) and T0042-T0044
  (candle, chart-pattern and order-block filters): none helps in both periods; the pattern filters had too few trades or hurt.
- What would be needed: entries with a clearly larger edge per trade, or lower trading costs; not
  another model on the same entries. The unseen test is the demo from 28 Dec.
