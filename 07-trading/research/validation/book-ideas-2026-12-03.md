# A363: ideas from trading books and papers, tested on the final E8 bot (3 Dec 2026)

Akhil saw 4 losses in his first 7 live demo trades (3 wins +60.25 / +47.29 / +20.04, 4 losses -26.67 / -29.04 /
-22.87 / -11.19, net +$37.81) and asked: "read every book out there on the internet and update our strategy to make
more profit, test it and show me results".

Research only, not investment advice. Code: `07-trading/research/book_ideas.py`. Numbers:
`07-trading/reports/book-ideas-2026-12-03.json`. Tests: `07-trading/tests/test_book_ideas.py`.
Nothing in `07-trading/ea/` is changed by this study.

## 0. Pre-registration (written BEFORE any rule below was run)

### 0a. What the literature says (each claim checked against a second source; "unverified" where not)

| # | Idea | Evidence | Second source | Status |
|---|---|---|---|---|
| B1 | Time-series momentum: hold the sign of the past 12-month return, rebalance monthly | Moskowitz, Ooi, Pedersen (2012), JFE 104(2) 228-250: 58 futures, returns persist 1-12 months, partly reverse later | Hurst, Ooi, Pedersen (2017), JPM: profitable in every decade since 1880 (AQR page) | verified (paper level, not gold-only) |
| B2 | 50-day channel breakout with a 50/100 EMA trend filter and a 3 x ATR(100) trailing stop | Szakmary, Shen, Sharma (2010), JBF 34(2) 409-426: channel and MA rules net-positive in >= 22 of 28 commodity futures over 48 years | Clenow, *Following the Trend* (Wiley 2013): the exact 50/100/3-ATR numbers are from the book as commonly summarised; a public open-source "classic trend system" uses 50-day Donchian + EMA filter + ATR stop (TradingView) | channel family verified; exact Clenow numbers **unverified** |
| B3 | Gold overnight long: gold rises overnight and falls in the day session | Blose & Gondhalekar (2014), Applied Economics Letters 21(18): COMEX 1985-2012, overnight positive, day negative, "weakened substantially" | Blose, Gondhalekar, Kort (2018), J. Econ. Finance 42(3) (same lead author); QuantifiedStrategies on GLD: overnight ~+0.04%/trade, day flat (practitioner) | verified, but the effect is reported as shrinking |
| B4 | Opening-range breakout: trade in the direction of the first bar after the open, stop at the other end of that bar, exit at the close | Holmberg, Lonnbark, Lundstrom (2013), Finance Research Letters 10(1): ORB returns > 0 on (crude oil) futures; Zarattini & Aziz (2023, SSRN 4416622): QQQ first 5-min bar, stop at its low/high, 10R target, exit at close | Independent replication (MQL5 blog, 2026): gross edge reproduces on 5 indices, **net of costs ~0** | verified gross; costs likely kill it |
| B5 | RSI(2) mean reversion: buy RSI(2) <= 5 above the 200-day SMA, exit above the 5-day SMA (shorts mirrored) | Connors & Alvarez, *Short Term Trading Strategies That Work* (2008) - practitioner book, not peer-reviewed | StockCharts ChartSchool RSI(2) page gives the same rules | rules verified; edge on gold **unverified** |
| B6 | Volatility-managed sizing: take less risk when recent volatility is high | Moreira & Muir (2017), Journal of Finance (NBER w22208): scaling by inverse variance raises Sharpe of many factors | Barroso & Santa-Clara / Kelly literature is related but not re-checked here; Moreira-Muir published PDF | verified (factor level, not gold) |
| - | Kelly sizing | Kelly (1956), Thorp; fractional Kelly cuts drawdowns | Wikipedia + Berkeley "Good and bad properties of Kelly" (MacLean, Thorp, Ziemba) | used only as a check, never to raise risk |
| - | Testing method | Aronson, *Evidence-Based Technical Analysis* (Wiley 2006): data-mining bias, random/permutation baselines | Bailey & Lopez de Prado (2014) deflated Sharpe ratio, JPM | method, not a rule |

Not used: the London PM gold fix pattern (Caminschi & Heaney 2014, JFM 34(11): informed trading in the first
minutes of the fix; LBMA Alchemist 73 disputes the "manipulation" reading). The fix became an electronic auction in
2015 and the effect needs minute data, so it cannot be tested on 1h bars. Kaufman, Chan, Pardo, Bandy: their main
lessons are methods (walk-forward, costs, robustness), already built into the pass rule below.

### 0b. Rules fixed before testing (no parameter is fitted on the data, except B6's target, on in-sample only)

Time: all session times are New York local time. GC=F 1h is UTC (converted with DST); the 21y XAU/USD file is
broker time = New York + 7 h (its daily break is at 00:00). A "day" ends at 17:00 New York; a daily bar is known
at the close of its last 1h bar. Every signal uses closed bars only; entry is at the OPEN of the next 1h bar; inside
a bar the stop is checked before any target; a gap through the stop fills at the bar's open. Cost: $0.40 round trip
per oz on the 2y data (the same as the bot's strategies) plus the engine's +$0.30/oz/side; on the 21y data the same
cost as the 21y harness. One open trade per strategy at a time.

- **B1 TSMOM:** at the last daily close of each calendar month, side = sign(close - close 252 daily bars earlier).
  Stop = 3 x ATR20(daily) from entry. Exit at the next month-end entry bar (time exit) or the stop.
- **B2 Channel trend:** daily close > highest close of the previous 50 days and EMA50 > EMA100 -> long (short is the
  mirror). Stop = 3 x ATR100(daily); at every daily close the stop trails to (highest close since entry - 3 x
  ATR100) for longs (mirror for shorts), effective from the next bar. Exit only by the stop.
- **B3 Overnight long:** Monday-Thursday, long at the open of the 14:00 NY bar (after the 13:30 COMEX day close),
  exit at the open of the 08:00 NY bar next day. Stop = 1.5 x ATR14(1h) from entry.
- **B4 NY opening range:** the 08:00 NY 1h bar is the range. Close > open -> long at the 09:00 open; close < open ->
  short; skip if |close - open| < 0.1 x ATR14(1h). Stop = the range bar's low (long) / high (short). Target = 10 x
  risk. Exit at the open of the 16:00 NY bar.
- **B5 RSI(2):** daily: close > SMA200 and RSI(2) <= 5 -> long; close < SMA200 and RSI(2) >= 95 -> short. Exit at the
  first daily close above SMA5 (long) / below SMA5 (short), at the next bar's open. Disaster stop 3 x ATR10(daily).
- **B6 Volatility-managed sizing (all bot trades):** multiplier m = min(1, v* / v) with v = variance of the last 21
  daily returns known at entry and v* = median of v over the in-sample period (2y: first half; 21y: 2004-2014);
  m floored at 0.25. m is never above 1, so no risk limit is raised.

In the bot (2y engine, `final_e8.py` settings unchanged) each new strategy B1-B5 is added at weight 0.5 (0.15% risk
per trade, same x1.5 / x0.75 rule, same 2% open-risk cap, min lot 0.01 with the existing 1.5x rule). If the engine
cannot size a strategy's trades (stop too wide for 0.01 lot), they are skipped: that counts as "no gain".
In the 21y harness (`btc_test` R-based, 0.30% x weight) the same weight 0.5 is used.

Nearby (+-25%) settings: B1 lookback 189/315 days, stop 2.25/3.75 ATR; B2 channel 38/62 days, stop 2.25/3.75 ATR;
B3 stop 1.125/1.875 ATR; B4 skip threshold 0.075/0.125 ATR; B5 RSI level 3.75/6.25 (shorts 96.25/93.75), exit SMA
4/6; B6 floor 0.19/0.31, window 16/26 days. 20 nearby runs + 6 main runs = 26 trials in this study.

### 0c. Pass rule (all must hold; IS = first half of 2y and 2004-2014, OOS = second half of 2y and 2015-2025)

- **P0 standalone (B1-B5):** on 21y OOS the strategy alone has average R > 0 AND above the 95th percentile of 200
  random-entry runs (same number of trades, random entry bar, sides drawn with the strategy's own long/short share so
  a long-only rule is compared with random long entries (Aronson's detrending point), the strategy's own holding
  times and stop distances in ATR units, same costs, stop only). Reported on 2y as well.
- **P1 OOS profit:** 2y OOS net > base AND 21y 2015-2025 profit > base.
- **P2 risk:** 2y worst day and worst drop not worse than base (<= $1 rounding) AND 21y OOS worst drop not worse.
- **P3 2x costs:** 2y net at 2x costs with the $9,300 floor off > base (floor off), AND 21y OOS at 2x costs > base.
  The floor-on 2x result is reported too (the base hits the floor there).
- **P4 robustness:** every +-25% version also passes P1.
- **P5 years:** better than base in >= 7 of the 11 OOS years 2015-2025.
- **P6 deflated Sharpe:** on 2y daily P&L, DSR > base DSR, trials = A360's 31 + A362's 1 + this study's 26 = 58,
  variance of Sharpe across all of them.

Only rules that pass everything may be proposed as an MQL5 change (proposal only).

### 0d. Live-result question (answered from the existing backtest, not a trial)
With the bot's backtest win rate, how often do 7 trades contain 4+ losses, and what longest losing streak should
Akhil expect in a month?

## 1. Results (run after section 0 was written)

Baseline reproduced exactly: 2y 2,201 trades, +$8,696, worst day -$174, worst drop $503, OOS +$3,329; 21y OOS
2015-2025 +$60,699, worst drop -$1,418. GC=F 1h 2024-07-01 to 2026-11-20, OOS split 2025-09-10.

### 1a. Each idea alone (R per trade incl. costs; random = 200 random-entry runs, P0)

| Idea | 21y IS avg R | 21y OOS avg R (n) | Random p95 | Beats random? | 2y OOS avg R (n) | Min-lot risk on $10K |
|---|---|---|---|---|---|---|
| B1 TSMOM 12m | +0.23 | +0.10 (128) | +0.29 | no (51st pct) | +0.06 (14) | 3.0% (stop $302) |
| B2 Channel trend | +0.10 | +0.36 (41) | +0.53 | no (81st pct) | +1.02 (4) | 2.0% (stop $197) |
| B3 Overnight long | +0.02 | +0.07 (2,104) | +0.06 | **yes (97th pct)** | +0.08 (241) | 0.22% |
| B4 NY opening range | -0.03 | -0.05 (2,442) | -0.02 | no | -0.24 (271) | 0.13% |
| B5 RSI(2) | +0.07 | -0.04 (53) | +0.14 | no | -0.13 (6) | 3.2% (stop $321) |

### 1b. Added to the bot (2y engine, final_e8 settings; 21y R harness), weight 0.5

| Idea | BOOK trades taken (2y) | 2y net | 2y OOS | Worst day / drop | 2x cost floor off (on) | 21y OOS | 21y OOS drop | OOS yrs better | DSR | Pass |
|---|---|---|---|---|---|---|---|---|---|---|
| Base | - | $8,696 | $3,329 | -$174 / $503 | $4,081 (-$705 floor hit) | $60,699 | -$1,418 | - | 0.9937 | |
| B1 | **0** (stop too wide) | $8,710* | $3,334* | -$174 / $498* | $4,096* | $60,888 | -$1,418 | 5/11 | 0.9938* | no (P0, P4, P5) |
| B2 | **0** (stop too wide) | $8,696 | $3,329 | -$174 / $503 | $4,081 | $60,920 | -$1,426 | 9/11 | 0.9937 | no (P0-P4) |
| B3 | 174, +$621 | $9,614 | $3,290 | **-$178** / $503 | $4,400 ($4,400) | $62,821 | **-$1,482** | 7/11 | 0.9966 | **no (P1, P2, P4)** |
| B4 | 336, -$741 | $7,961 | $2,846 | -$174 / $641 | $2,399 (-$715) | $58,923 | -$1,553 | 3/11 | 0.9753 | no |
| B5 | **0** (stop too wide) | $8,719* | $3,334* | -$174 / $498* | $4,118* | $60,663 | -$1,418 | 6/11 | 0.9939* | no (P0, P1, P3-P5) |
| B6 vol sizing | n/a | $4,734 | $675 | -$174 / $414 | $1,569 | $56,849 | -$1,418 | 0/11 | 0.8824 | no |

\* B1 and B5 took zero trades; the small differences are the engine's unstable tie order when rows are added
(path noise), not an effect of the idea.

**Verdict: no idea passes the pre-registered rule. Nothing is added to the bot or the EA.**

- **B3 gold overnight long** is the only idea with real evidence: on 21y OOS it beats 97% of random long entries
  (+0.07R vs +0.01R) and adds +$2,122 (21y OOS) and +$918 (2y). But almost all of the 2y gain is in-sample: 2y OOS
  is -$39 vs base, the worst day gets $4 worse and the 21y OOS worst drop $64 worse, and the +-25% stop versions also
  lose OOS on 2y (P4). Blose & Gondhalekar already reported the effect "weakened substantially". Worth watching, not
  worth adding now.
- **B1 TSMOM, B2 channel trend, B5 RSI(2)** use daily stops of $200-320 on gold at today's prices. At 0.01 lot that
  is 2-3% risk per trade on $10K, so the engine (0.15-0.45% target, 1.5x min-lot rule) never takes them. Daily trend
  following at 0.30% risk needs roughly a $70K-110K account at today's gold prices. Alone, none beats its random-entry baseline either.
- **B4 opening range** loses after costs (-0.05R on 21y OOS, -0.24R on 2y OOS), matching the independent replication
  that found the ORB edge is eaten by costs.
- **B6 volatility-managed sizing** can only cut risk here (no limit is raised). Smaller targets push many trades below
  0.01 lot, so 760 trades are skipped and 2y profit halves; 21y OOS is lower in 11 of 11 years. Gold's high-volatility
  periods are not worse for this bot, so the Moreira-Muir effect does not carry over.
- **Kelly check:** full Kelly on the bot's 2y trade results is 8.0% per trade; the bot risks 0.30% (1/27 of Kelly).
  Risk is already far on the safe side; nothing suggests raising it, and the E8 rules cap it anyway.
- **Multiple testing:** 58 trials so far (A360 31 + A362 1 + A363 26). Base DSR 0.9937; the expected best Sharpe from
  luck alone is 1.20 annualised.

### 1c. Akhil's 7 live trades vs the backtest

- Backtest (2y, 2,201 trades): 42.2% wins, average win +$44.47, average loss -$25.59 (payoff 1.74).
  Live: 3 of 7 = 43% wins, average win +$42.53, average loss -$22.44 (payoff 1.89), net +$37.81. **The live trades
  match the backtest.**
- **4 or more losses in 7 trades:** 67% by the binomial math at a 57.8% loss rate; 68% of all 7-trade windows in the
  2y backtest (66% in 21 years). Seeing 4 losses out of 7 is the normal case, not a warning sign.
- **Longest losing streak in a month** (about 76 trades a month): median 7 in a row, 1 month in 10 has 9+, worst
  month 11 (21y: median 7, 90th percentile 10, worst 16). A random 42%-win sequence gives the same (median 7, p90 10),
  so streaks are luck, not a broken bot.
- What would be a real warning: win rate below about 30% after 100+ trades, or average loss bigger than average win.

## 2. MQL5 change

None. No rule passed. `07-trading/ea/` is unchanged.

## 3. Sources (fetched 3 Dec 2026)

- Moskowitz, Ooi, Pedersen (2012) Time Series Momentum, JFE 104(2): https://papers.ssrn.com/abstract=2089463 ,
  https://econpapers.repec.org/RePEc:eee:jfinec:v:104:y:2012:i:2:p:228-250
- Hurst, Ooi, Pedersen (2017) A Century of Evidence on Trend-Following Investing, JPM:
  https://www.aqr.com/insights/research/journal-article/a-century-of-evidence-on-trend-following-investing
- Szakmary, Shen, Sharma (2010) Trend-following trading strategies in commodity futures, JBF 34(2):
  https://ideas.repec.org/a/eee/jbfina/v34y2010i2p409-426.html
- Clenow (2013) Following the Trend (Wiley): https://oreilly.com/library/view/following-the-trend/9781118410844 ;
  open-source 50-day Donchian + EMA + ATR stop system: https://www.tradingview.com/script/xM16I5bD-Classic-Long-Term-Trend-Following-System/
- Blose & Gondhalekar (2014) Overnight gold returns, Applied Economics Letters 21(18):
  https://ideas.repec.org/a/taf/apeclt/v21y2014i18p1269-1272.html
- Blose, Gondhalekar, Kort (2018) Overnight versus day returns in gold, J. Econ. Finance 42(3):
  https://ideas.repec.org/a/spr/jecfin/v42y2018i3d10.1007_s12197-017-9403-0.html
- QuantifiedStrategies, gold overnight on GLD: https://quantifiedstrategies.substack.com/p/a-quantitative-look-at-the-gold-overnight
- Holmberg, Lonnbark, Lundstrom (2013) Opening range breakout, Finance Research Letters 10(1):
  https://ideas.repec.org/a/eee/finlet/v10y2013i1p27-33.html
- Zarattini & Aziz (2023) Can Day Trading Really Be Profitable?: https://papers.ssrn.com/abstract=4416622 ;
  summary: https://www.cxoadvisory.com/technical-trading/day-trading-with-an-opening-range-breakout-strategy
- ORB replication net of costs: https://www.mql5.com/en/blogs/post/776235
- Connors RSI(2) rules: https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/rsi-2
- Moreira & Muir (2017) Volatility-Managed Portfolios, JF: https://www.nber.org/papers/w22208 ,
  https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf
- Kelly criterion: https://en.wikipedia.org/wiki/Kelly_criterion ; https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf
- Aronson (2006) Evidence-Based Technical Analysis: https://www.oreilly.com/library/view/evidence-based-technical-analysis/9780470008744/
- Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio: https://papers.ssrn.com/abstract=2460551
- Caminschi & Heaney (2014) London PM gold fix, JFM 34(11): https://ideas.repec.org/a/wly/jfutmk/v34y2014i11p1003-1039.html ;
  LBMA Alchemist 73: https://www.lbma.org.uk/alchemist/issue-73/has-there-been-a-decade-of-london-pm-gold-fixing-manipulation
