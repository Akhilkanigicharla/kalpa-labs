# A379: quantitative scalping + intraday gold bot, cross-asset (5 Dec 2026)

Akhil (5 Dec 2026): "build quantitative scalping + intraday gold bot, use all the resources I gave and search the
whole internet, and the bot needs to match 43% pass and more than that, make it possible."

Reading taken: "43%" = the win rate. The handoff says the bot's live trades (3 of 7 = 43% wins) "match the backtest:
43% wins". So the bar is: at least 43% winning trades AND money made after costs. A win rate on its own proves
nothing (a 1:1 target wins about half the time and still loses the cost), so both are required.
Other reading (43% chance of passing a prop challenge) not taken: no such figure exists in the repo.

## Sources (searched 5 Dec 2026; ideas only, no code copied)
- Already tested and failed on gold after costs (A364–A368, A377, A378): order blocks / FVG / fib / EMA pullbacks
  on M1–H1, noise-area momentum, first-half-hour momentum, time-of-day seasonality, news drift, Asian mean
  reversion, and every bot in Akhil's files. Not repeated here.
- New family, cross-asset: Adrangi et al. (Applied Financial Economics, 15-minute gold and silver futures: the two
  are tied by their spread and adjust to each other); AUT thesis 2013 (intraday: gold is led by silver, and by oil
  to a lesser extent); Batten, Lucey, McGroarty, Peat, Urquhart (PLOS ONE 2017, 5-minute precious metals 2000–2015:
  intraday periodicity, returns and volatility interact); Hauptfleisch, Putniņš, Lucey (J. Futures Markets, "Who
  sets the price of gold? London or New York": price discovery shares vary intraday and over the years).
- Baltussen, Da, Lammers, Martens (JFE 2021, "Hedging demand and market intraday momentum"): intraday momentum
  in futures across asset classes 1974–2020. Used here as the own-shock continuation control.

## 0. Pass rules (written and committed before any result)
Data: HistData M1 (HF `elthariel/histdata_fx_1m`: xauusd, xagusd, eurusd, usdjpy, one vendor, one clock),
2009-03 onward, 5-minute bars on a common grid (a bar counts only if every symbol used traded in it).
z_x(t) = 5-minute log return of x at bar t divided by the standard deviation of x's 5-minute returns over the
previous 288 bars (bar t excluded). usd(t) = (usdjpy return − eurusd return) / 2.
Signals at each 5-minute close:
- S1 silver leads: z_silver ≥ +2 and z_gold < +1 → buy gold; z_silver ≤ −2 and z_gold > −1 → sell gold.
- S2 dollar leads: z_usd ≥ +2 and z_gold > −1 → sell gold; z_usd ≤ −2 and z_gold < +1 → buy gold.
- S3 both agree: silver z and (−usd z) both ≥ +1.5 and z_gold < +1 → buy; both ≤ −1.5 and z_gold > −1 → sell.
- S4 own shock continues (control): z_gold ≥ +2 → buy; z_gold ≤ −2 → sell.
- S5 machine learning: gradient-boosted trees (scikit-learn HistGradientBoostingRegressor, defaults, max_iter 200)
  on z-scaled returns of the four assets over 5, 15 and 60 minutes, gold's 1-day volatility and the hour;
  target = gold's next 15-minute move in volatility units; for each year from 2013 the model is trained on all
  earlier years only; trade when |prediction| is above the 95th percentile of |prediction| on its training years.
Trade: enter at the open of the next gold minute bar, exit at the open of the minute bar 15 minutes later
(S1–S4 also 60 minutes). One position per strategy at a time. No entries in vendor-clock hours 21 and 22 (New
York 16:00–18:00, the daily break), nor hour 20 for the 60-minute hold. Cost $0.40/oz a round trip; stress $0.80.
Swing variants of the one sleeve that passed A376 (fresh_v long H12, EA order, same data and code as A376):
W1 target 1.5R, W2 target 1.0R (A376 used 2R and won 38.9% of 591 trades).
Trials: S1–S4 × 2 holds = 8, S5 = 1, W1–W2 = 2 → 11 (count 161 + 11 = 172).
PASS, S strategies: ≥ 500 trades; net ≥ +$0.10/oz a trade overall and > 0 in both halves (to 2017 / from 2018);
net > 0 at $0.80; daily Sharpe after cost ≥ 0.5. Placebo (leader signal shifted by 288 bars) is reported.
PASS, W variants: ≥ 300 trades; ≥ +0.05R after cost in both halves; > 0 at 2x cost.
Akhil's bar on top: win rate ≥ 43% (reported for every run).
If something passes both: holdout / EA port is the next step, and it goes on the demo only.
If nothing passes: say so. Research only, not investment advice.

## 1. Results (run 5 Dec 2026, after the rules above were committed in `6003f0f`)

**Short answer: 0 of 11 trials pass. No scalping or intraday rule here makes money after the $0.40 cost. One swing variant reaches a 44% win rate and stays profitable, but it misses the pass rule by a hair and earns less than the version already in the bot. Trials count is now 172.**

### 1a. Scalping / intraday (gold, 2009-03 to 2025-03; S5 from 2013; $ per oz per trade)

| Strategy | Hold | Trades | A year | Win % after cost | Before cost | After $0.40 | To 2017 | From 2018 | At $0.80 | Daily Sharpe | Placebo before cost | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 silver leads | 15m | 10,178 | 614 | 35.0% | +0.010 | -0.390 | -0.400 | -0.377 | -0.790 | -4.30 | -0.004 | fail |
| S1 silver leads | 60m | 8,458 | 510 | 40.8% | -0.022 | -0.422 | -0.408 | -0.441 | -0.822 | -2.31 | -0.040 | fail |
| S2 dollar leads | 15m | 23,687 | 1428 | 35.4% | +0.001 | -0.399 | -0.396 | -0.403 | -0.799 | -7.14 | +0.018 | fail |
| S2 dollar leads | 60m | 16,975 | 1023 | 42.3% | -0.012 | -0.412 | -0.401 | -0.427 | -0.812 | -3.33 | -0.001 | fail |
| S3 silver + dollar agree | 15m | 2,992 | 180 | 38.0% | +0.074 | -0.326 | -0.265 | -0.395 | -0.726 | -1.97 | +0.002 | fail |
| S3 silver + dollar agree | 60m | 2,776 | 167 | 45.1% | +0.099 | -0.301 | -0.195 | -0.420 | -0.701 | -0.95 | +0.036 | fail |
| S4 own shock continues | 15m | 43,014 | 2593 | 34.5% | -0.037 | -0.437 | -0.429 | -0.446 | -0.837 | -9.09 | +0.012 | fail |
| S4 own shock continues | 60m | 25,251 | 1522 | 39.8% | -0.006 | -0.406 | -0.400 | -0.414 | -0.806 | -3.67 | +0.022 | fail |
| S5 machine learning | 15m | 26,114 | 2064 | 39.1% | +0.036 | -0.364 | -0.398 | -0.339 | -0.764 | -6.81 | n/a | fail |

### 1b. Swing sleeve with nearer targets (fresh_v long H12, EA order, 2009-03 to 2026-01, R per trade)

| Target | Trades | Win % | Avg R after cost | To 2017 | From 2018 | At 2x cost | Total R | Verdict |
|---|---|---|---|---|---|---|---|---|
| 2.0R | 591 | 38.9% | +0.120 | +0.089 | +0.153 | +0.090 | +70.9 | in the bot (A376) |
| 1.5R | 659 | 44.0% | +0.065 | +0.043 | +0.088 | +0.035 | +42.9 | fail |
| 1.0R | 770 | 51.8% | +0.006 | -0.008 | +0.020 | -0.025 | +4.3 | fail |

### 1c. What the numbers say
1. **The patterns are real but tiny.** When silver and the dollar both point the same way, gold follows by about $0.07–$0.10 an ounce over the next 15–60 minutes (the shifted placebo gives $0.00–$0.04). The machine-learning model finds about $0.04 an ounce on 26,114 trades. The cost of one trade is $0.40. That gap is the whole story of gold scalping on a retail account.
2. **Silver alone, the dollar alone and gold's own shocks predict nothing** ($0.00 ± 0.04 before cost).
3. **Win rate and profit pull against each other.** On the one sleeve that works, moving the target from 2R to 1.5R lifts wins from 38.9% to 44.0% and cuts the profit from +70.9R to +42.9R; at 1R it wins 51.8% and makes nothing (+4.3R).
4. **The 1.5R variant meets Akhil's 43% bar and is positive in both halves and at 2x cost, but fails the pre-registered rule** (first half +0.043R, rule ≥ +0.05R). A first run with the 12-hour bars cut on the UTC clock instead of the broker clock gave 42.3% wins and +0.017R for it, so it is also less stable than the 2R version (+0.087R on that clock, still passing). That first run was a set-up mistake (A376 uses the broker clock) and is reported here, not hidden.
5. **What would have to change for scalping to pay:** a round-trip cost under about $0.05–$0.10 an ounce, which is 4 to 8 times cheaper than what we assume. The real spread on the demo is still unmeasured (A361).

### 1d. Limits
- One vendor's minute data; fixed cost; no slippage on fast moves (which would hurt these entries more).
- S5 uses default model settings by design (no tuning, to keep the trial count honest).

Run again: `cd 07-trading && python3 research/quant_scalp_x.py /tmp/hx /path/xauusd_M1.parquet` (about 8 minutes; data from HF `elthariel/histdata_fx_1m`). Numbers: `reports/quant-scalp-crossasset-2026-12-05.json`. Research only, not investment advice.
