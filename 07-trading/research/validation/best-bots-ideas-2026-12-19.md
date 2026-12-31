# A507: ideas from the best live gold bots, tested against v1.8 (19 Dec 2026)

**Headline (corrected 19 Dec after Akhil's objection): Gold Reaper is better than our bot. Its live record (PF 2.01,
72% wins, 16.9% drawdown over 112 weeks) beats v1.8's own backtest over the same weeks (PF 1.33, 27% wins, 21.3%
drawdown). Rebuilt from its own public trade list (section 6), our copy reproduces its live weeks (PF 2.03) but loses
before 2024 after costs, so neither the copy nor v1.8 is proven at Gold Reaper's live level.**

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

## 6. A509-A512: Gold Reaper rebuilt from its own public trade list, and the final bot

**Data.** SignalStart (Myfxbook's signal site) shows Gold Reaper's whole closed-trade list without a login:
`research/validation/live-gold-bots/gold-reaper-v2-trades.csv`, 971 trades. Recomputed from that file: profit $5,214.69
(the same as Myfxbook), profit factor 2.011, 71.6% of trades in profit, 59.5% long. Of the next strongest gold accounts,
Gold Spike, EdgeTraders, Diamondhill, Algo Mind and Samurai AI open 51-79% of their trades in the same minute as Gold
Reaper, so they run Gold Reaper or copy it; DFway (PF 2.09, 192 trades since 27 Nov 2025, one source) is the only strong
independent one and is not rebuilt here. "GPT Astra" is not a gold bot: it is OpenAI's model line (GPT-6.x Astra). The
one MQL5 gold EA that uses the name in its sales text (AI Gold Darwin, signal 2397880) has 24 trades in 9 weeks on a
$200 account, too few to judge.

**What its trades show (A509, `gr-infer-run.log`).** Its clock is our server clock (97% of entry prices sit inside the
matching 1-minute bar). 96% of entries are stop orders crossing the price; 85% are within 8 bp of a high or low of the
last 48/96 hours, 30 H4 bars or 2-20 days touched for the first time, a few bp before the level. Target about 0.33% of
price, losing stops about 0.51%, winners stopped out with a median +0.034% locked, and 94% of exits with no SL/TP shown
come right after a 15-minute close back through the entry price.

**Rebuild and filter (A510-A511).** The rebuild was tuned only to *match* Gold Reaper's trades (same side, within 3
minutes), not for profit. A skip filter learned from which breakouts it takes, fitted on the first 60% of its live weeks,
picks its trades on the last 40% with 48-56% precision and 81-85% recall.

**Final test (A512, `final-bot-run.log`; fixed $10K, 0.30% risk a trade, 0.20 spread, stress = double costs):**

| | Gold Reaper's live weeks (fitted) | 2016-2020 (not seen) | 2021 to 21 Oct 2024 (not seen) |
|---|---|---|---|
| Gold Reaper rebuild, PF (double costs) | 2.03 (1.88), 963 trades | 1.07 (0.86) | 0.98 (0.84) |
| v1.8, PF (double costs) | 1.33 (1.30) | 1.14 (1.06) | 1.11 (1.06) |
| v1.8 + rebuild at half size, PF (double costs) | 1.41 (1.37) | 1.14 (1.04) | 1.10 (1.03) |

- The rebuild reproduces Gold Reaper's live weeks (PF 2.03 vs its 2.01 live, 963 vs 964 trades) but the same rules do
  not make money before it went live once costs are counted. Its entries are better than random (null test: 0 of 50
  random-direction runs beat it), but only just above break-even at double costs.
- Added to v1.8 at half size it raises 2016 on from $14,504 to $16,679, but almost all of that comes from the fitted live
  weeks; in both unseen periods it is no better than v1.8 and its drawdown is $3,006 vs $2,987. So it is not added to the
  demo bot.
- Our reading: Gold Reaper's live edge is tied to the 2024-2026 gold market and to how its author keeps tuning it
  (version 5.90, 17 Dec 2026). We cannot show it would have worked in earlier years, and our copy of it does not.

**Checks.** (1) `final_bot.py` numbers; (2) `verify_final.py` recomputes every headline number from the saved trade file
with separate code: PASS on all checks (`final-bot-verify.log`); (3) 300 rebuild trades re-simulated by a plain loop: 299
identical (99.7%). Gold Reaper's own figures were checked against MQL5, Myfxbook and its raw trade list. An MT5 strategy
tester run was not done (it needs a broker data feed on a Windows machine; the demo server was left alone).

**MT5 build.** `ea/kalpa_gr_style/KalpaGRStyle.mq5` (+ `.ex5`, compiled by MetaEditor: 0 errors, 0 warnings): the
rebuild with its filter, demo-only lock on by default, 0.30% risk, 2% open-risk cap, 1.5% day-loss stop, rollover and
payroll pauses. `tests/test_kalpa_gr_style.py` checks that its constants are exactly the tested ones. It is not on the
demo and should only go there as a side-by-side test with Akhil's yes.

## 7. A513: the ML brain with everything found today (`research/brain_findings.py`, `brain-findings-run.log`)

Akhil (19 Dec): "Enhance our current existing ml with all the things you found". Added to the brain: the Gold Reaper
rebuild as a setup it can take or skip (half size, its Gold Reaper-fitted filter not used), 14 regime inputs (H1/D1
volatility, volatility vs its 100-day median for wild gold days, 20-day trend and distance to the 20-day high/low, 4 h and
24 h momentum, today's range, hour, weekday, stop size, D1 EMA50 side), and a quarterly retrain on all earlier trades
with open trades purged and a 5-day gap. Five versions were fixed before the run. Out of sample: every quarter from 2017
(each scored by a model trained only on earlier trades). Fixed $10K, 0.20 spread; "double costs" adds 0.20.

| 2017 to 21 Oct 2024 (out of sample) | Trades | $ | PF (double costs) | $ at double costs | Max drawdown |
|---|---|---|---|---|---|
| v1.8 | 10,213 | 8,162 | 1.13 (1.06) | 4,062 | $2,987 (25.1%) |
| v1.8 + logistic brain | 5,824 | 6,527 | 1.14 (1.08) | 3,720 | $1,707 (13.7%) |
| v1.8 + Gold Reaper setup, no brain | 22,036 | 6,644 | 1.09 (0.99) | -610 | $3,204 |
| v1.8 + Gold Reaper setup + logistic brain | 11,523 | 3,035 | 1.07 (0.98) | -998 | $1,379 |
| v1.8 + Gold Reaper setup + LightGBM brain | 11,142 | 3,483 | 1.09 (1.00) | -159 | $1,129 |

- The best version is v1.8 + logistic brain without the Gold Reaper setup. It skips 43% of trades (mostly Pullback M5,
  Pullback M15 and some Donchian H1), lifts PF slightly and nearly halves the drawdown, but makes less money ($6,527 vs
  $8,162; $3,720 vs $4,062 at double costs). It is better in 2017-2020 ($4,935 vs $4,729) and worse in 2021 to Oct 2024
  ($1,593 vs $3,433).
- Label-shuffle test: brains trained on shuffled labels made $969, $368, $1,892, $4,087 and $2,676 at double costs;
  one of five did as well as the real one, so its money result is not clearly better than luck. Part of the lower
  drawdown simply comes from trading fewer trades.
- Adding the Gold Reaper setup makes every version worse out of sample, with or without a brain.
- Verdict: the enhanced brain does **not** beat v1.8 out of sample on money; v1.8 stays. No MT5 brain export.
- Checks: `verify_ml.py` recomputed every headline number from the saved trades (PASS); a re-run with the training rows in
  another order gave identical picks (100%); the v1.8 row matches the earlier runs ($13,618 from 2017 + $885 in 2016 =
  $14,503 vs $14,504, rounding).

## 8. A514 and A514b: one ML brain over every strategy and time frame (`meta_brain.py`, `meta_brain_v2.py`)

Akhil (19 Dec): "Mix kalpaGRstyle and ml brain ... take more trades in all time frames using all the bot strategies ...
make human quantative ai brain to take trades". Candidates: v1.8's 10 setups (M5 to H12), KalpaGRStyle (H1/H4/D1),
and one source version each of the other distinct entry rules (Asian range, London range + trend, prior-day break,
COMEX intraday momentum, Asia long drift), new ones at half size: 36,432 candidates from 2017. The brain sees 21
inputs per candidate: regime and volatility, session, minutes to and since the next news/rollover/weekend gate, how
many other strategies agree or disagree in the last 4 h, how many trades are already open on that side, and the
strategy's and the whole book's recent results. Portfolio limits: 4 new trades an hour, 3 open per side, 2% open
risk, $150 day stop. Quarterly purged walk-forward from 2017, fixed $10K, double costs.

Raw result of each strategy 2017 to Oct 2024 at double costs (R per trade): Pullback M15 +0.096, Pullback M5 +0.082,
Williams +0.072, Donchian M30 +0.039, Donchian H1 +0.029, London range +0.025, Prior-day break +0.013,
Asian range -0.002, Asia drift -0.009, KalpaGRStyle -0.020, Intraday momentum -0.063. Most of the new rules have no
edge after costs in these years, so adding them gives the brain more noise to sort, not more profit.

| 2017 to 21 Oct 2024 (out of sample) | Trades/day | Win | $ | PF (double costs) | $ at double costs | Max DD |
|---|---|---|---|---|---|---|
| v1.8 | 5.0 | 24% | 8,162 | 1.13 (1.06) | 4,062 | $2,987 |
| A514 all strategies, no brain (with limits) | 5.7 | 35% | 3,308 | 1.07 (0.98) | -806 | $1,303 |
| A514 all + logistic brain (best of 4) | 5.0 | 45% | 2,414 | 1.06 (0.97) | -1,344 | $794 |
| A514b v1.8 + LightGBM return brain (best of 4) | 0.8 | 36% | 2,111 | 1.14 (1.08) | 1,222 | $1,287 |
| A514b all + LightGBM return brain | 1.8 | 42% | 1,819 | 1.12 (1.03) | 405 | $724 |
| A514b all + weighted logistic brain | 2.1 | 33% | 2,105 | 1.08 (1.01) | 352 | $1,612 |

- A514 failed for a reason found in the run: the label "trade made money" taught the brain win rate. It kept trades
  averaging -0.003 R and skipped trades averaging +0.035 R (it dropped 90%+ of v1.8's Pullback trades, the bot's main
  profit). Shuffled-label brains did as well 4 times in 5.
- A514b (second and last try, declared in its file) weighted each trade by its size and used fixed take rules. The best
  version, v1.8 + LightGBM return brain, earns more per trade and no shuffled brain matched it (0 of 5), so it does
  learn something. But it takes only 0.8 trades a day, makes $1,222 at double costs against v1.8's $4,062, and loses in
  2021 to Oct 2024 (-$610). Its picks were 95.9% the same on a re-run with the rows in another order (LightGBM row
  sampling).
- Verdict: no version beats v1.8 out of sample, and none takes more trades with profit holding. No MT5 build.
- Checks: `verify_ml.py` recomputed every headline number from the saved trades for both runs (PASS); the v1.8 row
  matches sections 6 and 7 exactly.

## 9. A516 (22 Dec): the existing brain used to size trades, not skip them (`brain_sizing.py`)

Akhil (22 Dec): "Update existing ml brain". v1.8 keeps every trade; a sizing layer (meta-labelling for bet size, Lopez de
Prado 2018 ch. 10; Joubert 2022) sets each trade's size between 0.5x and 1.5x from the brain's score, refitted every
quarter through Dec 2026. 2017 to Dec 2026, all out of sample, fixed $10K, double costs:

| | Trades/day | Win | $ | $ at double costs | PF (double costs) | Max DD |
|---|---|---|---|---|---|---|
| v1.8 | 4.65 | 24.7% | 13,618 | 9,111 | 1.17 (1.11) | $2,987 |
| + sizing brain, LightGBM return | 4.56 | 25.3% | 13,534 | 8,631 | 1.15 (1.09) | $3,445 |
| + sizing brain, weighted logistic | 4.46 | 24.7% | 11,448 | 6,887 | 1.15 (1.08) | $3,380 |

- Neither beats v1.8 on profit or drawdown, so nothing ships. The score barely relates to the result (correlation
  +0.005 and -0.009). Shuffled-label versions made $5,768 to $12,834; 2 of 5 beat the real one, so the sizing is luck.
- A few trades drop out because 0.5x hits the minimum lot (12,058 to 11,809).
- Re-run with the training rows in another order gave slightly different sizes (LightGBM row sampling), 9% identical
  to the last digit; the account result is what the shuffle test judges.
- `verify_ml.py` PASS. Conclusion across A513-A516: with these inputs no brain can tell v1.8's better trades from its
  worse ones at entry. v1.8 stays as is.

## 10. A517 (22 Dec): every untested idea as quant rules + multi-timeframe ML (`quant_ml_final.py`)

Inventory of all 66 resources shared for the gold bot: `gold-resources-inventory-2026-12-22.md` (49 tested, 7 fully in
v1.8, 17 never tested). The untested ones that can be tested on MT5 gold data became 5 quant rules, one ML model with
multi-timeframe inputs (H1/H4/D1 RSI, Bollinger width, EMA20 slope, M15/D1 ATR ratio on top of the 21 A514 inputs), and 2
combinations, all fixed before the run and fitted quarterly on earlier data only. 2017 to Dec 2026, fixed $10K, double costs:

| Version | Trades/day | Win | $ at double costs | PF (double) | Max DD |
|---|---|---|---|---|---|
| v1.8 | 4.65 | 24.7% | 9,111 | 1.11 | $2,987 |
| Q1 wild-gold skip (Donchian H1, Pullback M15) | 4.52 | 24.9% | **9,498** | 1.12 | $2,987 |
| Q2 regime gate (setup x volatility x trend) | 2.17 | 28.0% | 4,721 | 1.10 | $2,287 |
| Q3 setup retirement (half size) | 4.48 | 24.7% | 7,087 | 1.11 | $2,749 |
| Q4 pause after 3 losses | 1.65 | 30.0% | 3,251 | 1.10 | $1,402 |
| Q5 max 3 trades a day | 2.10 | 28.1% | 4,759 | 1.11 | $1,402 |
| M1 multi-timeframe ML | 1.48 | 35.2% | 4,458 | 1.13 | $2,129 |
| C1 regime gate + retirement + ML | 0.83 | 37.6% | 2,501 | 1.13 | $1,228 |
| C2 wild-gold + retirement + loss pause | 1.57 | 29.7% | 831 | 1.03 | $1,434 |

- Only Q1 makes more money than v1.8: +$387 at double costs over 10 years, better in 2021-2024 (+$568) and 2025 to Dec
  2026 (+$175, worst drop $2,468 vs $2,770). Its 448 skipped trades averaged -0.09 R. Dropping 448 trades at random 20
  times beat it once (5%). Worst drop over the whole period is the same as v1.8 ($2,987, in 2018), so it does not meet
  the "better on both" rule; it is a small, likely real gain.
- Everything else raises win rate and cuts drawdown by trading less, and loses half or more of the profit.
- `verify_ml.py` PASS.

## 11. A518-A519 (22 Dec): competition winners' methods, scored on green days; v1.9

Akhil: "enhance the ml brain to quant level which makes profit by every end of the day". Research on the winners of
Jane Street, Optiver, G-Research, Ubiquant, Numerai, the MQL5 championships and the futures World Cup:
`competition-winners-2026-12-22.md`. Applied (`green_days.py`, all fixed before the run): an ensemble brain (|R|-weighted
logistic + LightGBM on three labels x 3 seeds + LightGBM return model, refitted monthly with a 5-day purge, skips only when
all three agree a trade is bad), and a day profit lock picked each quarter by the Jane Street daily utility score.
2017 to Dec 2026, fixed $10K, double costs (green day = the day's closed trades made money after double costs):

| Version | Trades/day | $ at double costs | Max DD | Green days | Worst day | Daily utility |
|---|---|---|---|---|---|---|
| v1.8 | 4.65 | 9,111 | $2,987 | 38.1% | -$188 | 5,378 |
| **v1.9 = v1.8 + wild-gold skip** | 4.52 | **9,498** | $2,987 | 38.5% | -$188 | **5,963** |
| v1.9 + ensemble brain | 2.96 | 6,259 | $2,341 | **40.6%** | -$176 | 3,627 |
| v1.9 + day profit lock | 4.51 | 9,486 | $3,003 | 38.6% | -$188 | 5,950 |
| v1.9 + ensemble + day lock | 2.96 | 6,251 | $2,351 | 40.6% | -$176 | 3,620 |

- v1.9 is the best by profit and by the daily score. Random skips of the same size matched its daily score 1 time in 20
  and never matched its green-day share. In 2025 to Dec 2026 its worst drop is $2,468 vs $2,770.
- The ensemble brain gives the most green days (40.6%) and the smallest worst day, but skips 4,585 trades that averaged
  +0.14 R and earns a third less. The day lock almost never triggers (most green days come from one or two trades).
- v1.8's profit comes from fewer, larger winning days: 38% of days are green. No version tested lifts that above 41%
  without giving up profit. `verify_ml.py` PASS.
- A519: the cut v1.9 ships with is 1.5 (the walk-forward pick in every quarter since mid-2019; 11% of Donchian H1 and
  pullback M15 trades are skipped at that cut). EA: `inp_WildGoldCut` in `CMixEngine.mqh` (0 = off, v1.8 behaviour),
  preset `Demo_v19_wildgold_10K.set` = v1.8's preset + `inp_WildGoldCut=1.5`. Not on the demo; that needs Akhil's yes.

## 12. Quick +$2 / +$3 trades on every strategy, with the ML brain (A520, 22 Dec 2026)

Ask: use all strategies, take many more quick trades that close at +$2 or +$3, plus the longer trades, with a quant/ML layer picking entries.
Test: every v1.8 and idea-bot entry (M5 to D1) re-run from the same entry and stop with the target moved to +$2 or +$3; walk-forward ML brain (monthly refits, 5-day embargo) skipping likely losers; fixed $10K account, out of sample 2017 to Dec 2026, double costs. Script: `07-trading/research/scalp_brain.py`, results `reports/scalp-brain-2026-12-22.json`. verify_ml.py: PASS.

Raw entries (20,440): the +$2 target is hit 64.6% of the time and +$3 55.9%, but after double costs the average trade loses $0.16 (+$2) and $0.10 (+$3) per 0.01 lot. Small targets do not survive costs: the stops are much bigger than the targets.

| Version | Trades/day | Win rate | Net, normal costs | Net, double costs | Worst drop | Green days | Worst day | Last 12 months, double costs |
|---|---|---|---|---|---|---|---|---|
| v1.9 (on the demo) | 4.52 | 24.9% | $13,923 | $9,498 | $2,987 | 38.5% | -$188 | +$3,384 |
| All, close at +$2 | 6.81 | 66.6% | $1,303 | -$5,037 | $854 | 52.2% | -$81 | -$325 |
| All, +$2, ML brain | 4.64 | 69.6% | $2,728 | -$1,334 | $492 | 58.6% | -$64 | -$300 |
| All, close at +$3 | 6.64 | 59.7% | $3,098 | -$3,050 | $892 | 51.8% | -$94 | -$488 |
| All, +$3, ML brain | 5.06 | 60.9% | $3,209 | -$1,311 | $855 | 54.7% | -$102 | -$477 |

Verdict: more trades, higher win rate, more green days and far smaller drops, but every scalp version loses money after double costs and in the last 12 months even at normal costs. v1.9 stays. No demo change.

## 13. A521: a brain made only for quick trades (rules written before any result, 22 Dec 2026)

Ask (Sir, 22 Dec): "prepare ML brain good enough to take quick trades and win". A520 failed because it reused the old entries with far stops. A521 builds quick trades from scratch, using what the best published work does (predict the trade's result in R with gradient boosting and trade only when the predicted edge beats the cost; triple-barrier labels; trend and volatility state as inputs). Sources read: arXiv 2511.08571 (gold walk-forward, edge from trend/momentum state), the MQL5 blog "How a gold ML model decides, and what its honest out-of-sample record is" (LightGBM predicting R, cost gate, H1), GitHub xaubot-ai (XGBoost + HMM regime on M15; its backtest states no costs). Our own earlier tests: brain-scalp-2026-12-05 (M5/M15 brain, -0.072R a trade) and quant-scalp-crossasset-2026-12-05 (ML found about $0.04/oz before a $0.40 cost).

Design: every closed M5 bar from mid-2013 is a possible long and short, entered at the next minute's open ($0.20 spread, stop before target inside a minute, 60-minute time exit, news/rollover/weekend gate shut for the whole hour means no trade). Five shapes: +$2/-$2, +$3/-$3, +$2/-$4, +1/-1 M5 ATR, +1.5/-1 M5 ATR (stop at least $1.50). LightGBM regressor on about 45 inputs predicts R. Quarterly walk-forward from 2017: train on 3 years, 5-day gap, choose the cut-off (top 0.5% to 20% of predictions) on the next 6 months by profit after double costs, 5-day gap, then trade the quarter; nothing traded in a quarter whose 6-month check made no profit. "Auto" picks the shape each quarter by that same check. One quick trade open at a time. Placebo = same brain trained on shuffled results. Every list goes through the fixed $10K account used for v1.9.

Pass rule: (a) quick brain auto alone, or v1.9 + quick brain auto, makes more after double costs than v1.9 over 2017 to Dec 2026; (b) quick brain auto alone is above zero after double costs in 2017-2020, 2021-2024, 2025 on and the last 12 months; (c) it beats its placebo by at least 0.03R a trade after double costs. Only if all three pass is a demo switch proposed (Sir's yes needed). Otherwise v1.9 stays and the numbers are reported as they are.

### 13a. A521 results (workflow run 51164890149, 22 Dec 2026; log lines in `validation/quick-brain-run.log`)

Short answer: no. The quick-trade brain does not beat v1.9, and it fails all three pass rules. v1.9 stays on the demo.

Raw (every M5 bar, both sides, 2017 to Dec 2026, normal costs): every shape loses before any brain. +$2/-$2 averages -0.10R, +$3/-$3 -0.07R, +$2/-$4 -0.05R, the ATR shapes -0.11R. At double costs each trade loses about $0.40 at 0.01 lot.

Fixed $10K account, 2017 to Dec 2026, out of sample:

| Version | Trades/day | Win rate | Net, normal costs | Net, double costs | Worst drop | Green days | Last 12 months, double costs |
|---|---|---|---|---|---|---|---|
| v1.9 (on the demo) | 4.52 | 24.9% | $13,923 | $9,498 | $2,987 | 38.5% | +$3,384 |
| Quick brain auto (shape picked each quarter) | 0.68 | 53.1% | $822 | -$1,681 | $1,331 | 52.8% | -$1,217 |
| v1.9 + quick brain auto | 5.19 | 28.6% | $14,859 | $7,955 | $2,907 | 39.2% | +$2,145 |
| Quick brain +$2/-$2 | 0.33 | 51.8% | $233 | -$431 | $485 | 52.3% | no trades |
| Quick brain +$3/-$3 | 0.30 | 51.0% | $384 | -$1,017 | $1,142 | 50.4% | -$950 |
| Quick brain +$2/-$4 | 0.46 | 61.7% | $425 | -$892 | $331 | 54.6% | no trades |
| Quick brain +1/-1 ATR | 0.43 | 52.2% | $853 | +$45 | $327 | 54.4% | +$71 |
| Quick brain +1.5/-1 ATR | 0.13 | 45.8% | $646 | +$184 | $341 | 56.7% | +$113 |
| Placebo (shuffled results) | 0.14 | 53.6% | $12 | -$265 | $293 | 46.4% | -$233 |

What it means: the brain does find something. Its picks lift the win rate from about 44% to 52-62% and turn -0.10R into +0.02 to +0.08R before double costs. The ATR shapes even stay just above zero at double costs, and +1.5/-1 ATR beats its placebo by 0.04R. But the edge is a few cents a trade. The 6-month check often says "don't trade", so it takes well under one trade a day, and it makes $45 to $184 in ten years against v1.9's $9,498. Adding it to v1.9 lowers profit after double costs ($7,955). Pass rules: (a) fail, (b) fail, (c) fail for auto.

Verify: 12 "mismatches", all periods with no trades where the report says None and the recount says 0; every number with trades matched. Trials count +11.
