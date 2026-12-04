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
