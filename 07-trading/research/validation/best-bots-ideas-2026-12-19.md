# A507: ideas from the best live gold bots, tested against v1.8 (19 Dec 2026)

**Headline (corrected 19 Dec after Akhil's objection): Gold Reaper is better than our bot. Its live record (PF 2.01,
72% wins, 16.9% drawdown over 112 weeks) beats v1.8's own backtest over the same weeks (PF 1.33, 27% wins, 21.3%
drawdown). We rebuilt its trading shape but not its results (section 5), so v1.8 is not at that level yet.**

Akhil asked (19 Dec) to find the best algo gold bots, learn how they work and use it to improve our gold bot.
The reel's method (rebuild a Market EA from its free demo) breaks the MQL5 Market terms, so nothing was downloaded,
decompiled or copied. Ideas come only from public signal pages, product descriptions, MIT-licensed open source and
peer-reviewed papers. Result: none of the 10 ideas improves v1.8 when added to it. That says the ideas don't help *our* bot; it does not say our bot is better than the bots they came from (section 5).

## 1. The best live gold bots (public pages read 19 Dec 2026)

| Bot | Live record | Profit factor | Max drawdown | How it trades (public description) |
|---|---|---|---|---|
| Gold Reaper V2 (MQL5 signal 2265877) | 112 weeks, 970 trades, gold only | 2.01 | 16.9% balance (AlgoCheck also 16.9%) | Breakouts of key levels with pending orders, "fake breakout" filter, trailing stop and target |
| Goldtrade Pro ICM (signal 2084890) | 167 weeks, 822 trades | 1.68 | 32.0% balance | Daily support/resistance breakouts, trailing stop. AlgoCheck says martingale/grid, against the seller |
| Range Breakout EA (signal 2271995) | 109 weeks, gold 324 of 2,225 deals | 1.18 | 28.3% balance | Quiet-hours range, trade the break, close late in the day |
| Prop Firm Gold EA (product 153540) | 298 trades since 28 Dec 2025 | n/a | 18.4% (AlgoCheck) | Intraday breakouts in the day's direction, daily drawdown stop |

Rejected for grid, martingale, no stop-loss or win-small-lose-big: Quantum Queen / Queen X, Quantum Emperor (GBPUSD),
AI Gold Sniper (removed from MQL5 July 2026), Mad Turtle, GoldWave, MSC Gold Stable Pro.

Open source (licence checked): GoldScalperM15 (Kla1524, MIT; Asian range M15 breakout, out-of-sample PF 1.54),
gold-london-breakout (LosFrost13, MIT; holdout PF 1.25), TPSL (MIT). GOLD_ORB has no licence (ideas only). Three
high-star repos ship Windows installers and look like malware lures; not opened.

Papers: Gao, Han, Li & Zhou 2018 (JFE, intraday momentum); Jin et al. 2020 and Ma et al. 2025 (gold futures);
Blose, Gondhalekar & Kort 2018 (gold overnight returns positive, daytime negative).

## 2. Method (fixed before the run)

`research/best_bots_ideas.py`, workflow run 50441505013, OANDA XAU_USD 1-minute 2009-01-01 to 2026-12-11, server
clock (New York + 7 h), entry at the next minute's open, 0.20 spread, stop before target inside a minute, live news and
rollover gates. Variants (2-5 per idea) use numbers from the sources. Walk-forward: each year from 2016 trades the
variant with the best stress R/trade over all earlier years. Standalone gate: >= 200 trades and stress R/trade > 0,
then random-direction null. Bot gate: added to v1.8 on the fixed $10K account (0.5 and 1.0 weight), beat v1.8 on $ and
profit factor at double costs in at least 3 of 4 periods with max drawdown no bigger. Every variant is in the log.

v1.8 baseline reproduced exactly: 13,348 trades, +$14,504, PF 1.17 (1.11 at double costs), max DD $2,987.

## 3. Results (walk-forward stream 2016 on; bot = v1.8 + idea at 0.5 weight)

| Idea (source) | Trades | Stress R/trade | Stress PF | Bot $ | Bot DD | Periods better | Keep |
|---|---|---|---|---|---|---|---|
| A Asian range breakout (Range Breakout EA, GoldScalperM15) | 1,240 | -0.007 | 0.98 | 14,372 | 3,055 | 0/4 | no |
| F A + false-break exit (Gold Reaper) | 1,176 | -0.046 | 0.66 | 14,129 | 3,049 | 0/4 | no |
| T A + breakeven 1R, trail 1.5R (Gold Reaper) | 1,176 | -0.008 | 0.98 | 14,482 | 3,093 | 1/4 | no |
| L London range + daily EMA50 trend (gold-london-breakout) | 1,041 | +0.005 | 1.01 | 15,036 | 2,889 | 1/4 | no (null: 17% of random runs beat it) |
| P Prior-day high/low stop orders (Gold Reaper, Goldtrade Pro) | 1,280 | -0.002 | 0.99 | 14,653 | 2,998 | 3/4 | no (loses alone, DD +$11) |
| M COMEX intraday momentum (Gao 2018, Ma 2025) | 1,420 | -0.058 | 0.74 | 13,966 | 2,897 | 0/4 | no |
| D Asia long drift (Blose 2018) | 2,262 | -0.003 | 0.98 | 14,928 | 3,129 | 2/4 | no |

Changes to v1.8's own trades:

| Change | Trades | $ | PF stress | Max DD | Last 12 months $ | Periods better | Keep |
|---|---|---|---|---|---|---|---|
| v1.8 (now) | 13,348 | 14,504 | 1.11 | 2,987 | 3,453 | - | - |
| B1 no shorts 00-09 server | 12,060 | 12,663 | 1.10 | 3,337 | 959 | 2/4 | no |
| B2 no longs 15-22 server | 10,043 | 11,822 | 1.11 | 2,468 | 3,737 | 2/4 | no (2021-24 falls from $4,489 to $2,612) |
| V size by 1/volatility | 12,474 | 17,386 | 1.12 | 4,391 | 105 | 2/4 | no (DD +47%) |

## 4. What it means

- The ideas behind the best live gold bots (session ranges, prior-day breakouts, trailing exits) are already close to
  what v1.8 does (Williams breakout, Donchian, volume profile). On 17 years with costs none adds an edge on top.
- Gold Reaper's real advantage is likely execution and exit details that are not public; copying them is not allowed.
- Prior-day high/low (P) is the closest: better in 3 of 4 periods inside the bot and positive since 2021, but it loses
  2016-2020 and on its own at double costs, so it is not added. Worth re-checking after more 2026-27 data.
- Bot unchanged. No preset, EA or demo change in this PR.

## 5. A508: Gold Reaper's style rebuilt on its own (`research/gr_style_rebuild.py`, run 50443218425)

Public mechanics used (seller page, tradingkernel.com strategy lab, MQL5 blog 776719): 8 strategies breaking recent
swing highs/lows from H1 to D1, stop orders a few basis points inside the level, two levels armed per side, stops 6-13x
the take profit, trailing stop that locks profit, fake-out exit when the entry candle closes back through the level.
Its trade-by-trade history needs an MQL5 login, so only the signal's summary stats can be matched. Rebuild: 6 strategies
(H1/H4/D1, swing size 3 and 6 bars), stop orders 2 bp inside, 6 exit variants; walk-forward picks per year.

Same weeks as the live signal (22 Oct 2024 to 11 Dec 2026, end of our data):

| | Gold Reaper live | Rebuild, closest variant (tp 1 ATR, stop 6x, trail) | v1.8 backtest |
|---|---|---|---|
| Trades a week | 7 | 7.8 | 16.6 |
| Average hold | 4 h | 4.2 h | 25.5 h |
| Long share | 59.5% | 59.1% | 59.5% |
| Win rate | 72.2% | 51.5% | 27.2% |
| Profit factor | 2.01 | 1.14 | 1.33 |
| Max drawdown | 16.9% (balance) | 3.7% (fixed $10K) | 21.3% (fixed $10K) |

- The rebuild matches its frequency, hold time and long/short mix, so the shape is right. It does not match the win rate
  or profit factor: the edge is in details that are not public (the fake-breakout filter, entry confirmation, the
  trailing take profit) and possibly in execution.
- Over 2016 on, the walk-forward rebuild makes +$642 on a fixed $10K (PF 1.05, 0.90 at double costs, stress R -0.005
  a trade); its wide stops also mean many trades are skipped at the minimum lot on $10K. Added to v1.8 it fails the gate
  (0/4 and 1/4 periods better, drawdown $3,148 and $3,220 vs $2,987).
- Gold Reaper's own caveats: MQL5 notes 80% of its growth came in 30 days (3.85% of days); 2 years live, in a strong gold
  rise; reviewers report copy failures and slippage; tradingkernel's every-tick test 2020-2026 gives PF 1.94 with zero
  commission.

Buying or renting it is a money decision for Akhil (official page, read 19 Dec 2026): buy $949 (the description says the
final price will be $990), rent 3 months $399, 6 months $499, 1 year $615; copy the signal for $35 a month; free demo;
10 activations; $600 minimum deposit; rating 4.37 from 125 reviews.
