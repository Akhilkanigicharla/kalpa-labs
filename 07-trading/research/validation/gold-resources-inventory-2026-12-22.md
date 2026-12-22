# Gold bot: every shared resource, what it offered, and whether v1.8 uses it (22 Dec 2026)

Read on 22 Dec 2026: all `07-trading/research/reel-*.md` notes, the other gold research notes in `07-trading/research/`
(MSNR, EMA video, combo/best-combo, order-block terminal, Critical Trading playlist, Drive folder review, Kronos, SMC/Fib/
martingale, long-history verdict, EA design, reading list, TradingAgents, A280-A291, video notes), the headings and verdict
lines of every `validation/*.md` (newest: `best-bots-ideas-2026-12-19.md`, sections 1-9), the standard
`/mnt/project-files/standards/trading-quant-mistakes-20-2026-12-19.md`, the file list of `/mnt/project-files/gold-top5/`
and the v1.8 preset `ea/phase5/presets/Demo_v18_noemt_10K.set`. Research only, not investment advice. Nothing was run.

"In v1.8" means the preset above: weight 1.0 on MSNR fresh_v long H12, Donchian H4, News drift, Williams, Volume profile,
Order block strong; Donchian H1 0.5, Donchian M30 0.35, Pullback M15 0.25, Pullback M5 0.125; EMT M5 0; every MSNR H1/H2/H4
setup 0; ML tree gate on, ML brain on (`inp_MixBrainAll`), news-tone inputs on (`inp_MixMLNews`). "R" = average R a trade
after a $0.20 spread unless the row says otherwise. "A401" = the house pass rule (200+ trades, positive before and after
2018, last two years and at doubled spread).

## 1. Inventory

### Reels (Instagram / Facebook)

| Resource (date shared) | What it offers | Tested? | Result in plain words | In v1.8? |
|---|---|---|---|---|
| SpikeCharting "GPT-6.3 Astra vs Claude Fable 5.2" (17 Dec) | Harmonic X-A-B-C-D pattern, plus 13 other chart drawings | `reel-harmonic`, T0045 | Only 32 harmonics in 17 years of H1 gold; the 20 bot trades they agree with average -0.284R vs +0.109R for all; other 13 drawings were already tested or in the bot | no (OB and POC already were) |
| Same reel, the AI's trade reverse-engineered (17 Dec) | Sweep, CHoCH, buy the 0.618 pull-back, stop past the low, 1.5 extension | `reel-ote`, T0046-48 | Fails: -0.010R on 5,014 M15 trades; added to v1.6 it cut net from $21,926 to $7,166 | no |
| "14 candlestick patterns" (17 Dec) | Hammer/star, engulfing, double bottom, H&S, flags etc. as confirmation | `reel-patterns-ob`, T0040 (T0042-43 not run) | As a filter on bot trades: 17 kept trades, too few to judge; bar-built versions pre-registered, no result recorded | no |
| Bitsoftrade "14 chart patterns" screenshot (18 Dec) | The same 14 patterns traded alone, then as ML inputs | A494 (trials 620-633), A495 (T0634) | 13 of 14 fail; bull flag passes thinly (+0.032R, +0.005R at double spread) and fails the money test; as ML inputs no gain | no |
| Phantom PIP "Order block strength levels" (9 Dec, again 17 Dec) | Weak / normal / strong order-block zones | A462; T0041 filter; T0044 not run | Strong alone +0.211R on 277 but -0.037R in the last two years (fails A401); as a filter it hurts (-0.474R, 6 trades) | **yes** (setup "Order block strong", weight 1.0) |
| Bhupesh Thukral "Order Block Terminal" (10 Dec) | OB must break the last 7 candles' high (break of structure); order-flow score | A476 pre-registered | No result recorded; CVD / depth signals cannot be built from MT5 tick volume | no |
| Kishan Chawla "14 quant terms" (18 Dec) | Monte Carlo, walk-forward, Sharpe/Sortino, Kelly, BH/Bonferroni, regime, clustering | A498, T0049 | Sortino, volatility-clustering test, BH and Bonferroni added to `src/metrics.py`; of 80 setup series 16 survive BH, 1 Bonferroni (Williams); News drift (q 0.142) and Volume profile (q 0.189) not significant | partly (lab checks only) |
| Bhupesh Thukral "quant-formulas-trading" plugin (18 Dec) | 49 quant formulas as a Claude Code plugin (MIT) | read, not installed | Formulas match textbooks; our PSR/DSR now pinned by 28 reference checks (all pass); plugin's install steps break our rules | partly (lab tests only) |
| Kishan Chawla options quiz, Levels 1-5 (18 Dec) | IV rank, gamma, delta hedge, vol crush, crash correlation | T0050-55 | Cards mostly true ("bonds drop too" false in 2008/2020); 6 filters on v1.7: none pass (v1.7 $25,452 / $4,478 DD; e.g. skip high GVZ $23,184 / $4,652) | no |
| "Technical Trading" top 5 LuxAlgo liquidity indicators (18 Dec) | Liquidity swings, sweeps, pools, buy/sell-side, delta profiler | no new trial | Licence non-commercial; the rules behind them failed in six earlier gold tests (e.g. PDL sweep -0.055R, Asian sweep -0.158R) | no (EA logs liquidity levels as context only) |
| @wickcheck "Rebuild any EA with AI" (19 Dec) | Clone paid MQL5 EAs from their demos | reference only | Breaks MQL5 Market terms; its 1-minute-OHLC, zero-latency test proves nothing; led to the demo-vs-replay check using v1.7's replay | partly (monitoring only) |
| QuantFinance AI "20 trading mistakes quants never make" (19 Dec, re-sent 22 Dec) | 20-item checklist | A506, T0070-71 | Rails test passes on all 12 presets; EMT M5 flagged (-0.069R on 727); led to the A500 loss audit and v1.8 | **yes** (v1.8 = EMT off; rails tests) |
| NiccoFx "3-step sniper entry" 1H/15M/5M FVG (19 Dec) | Sweep of last hour's low, 15M confirm, 5M gap entry, 1:4 | A502, T0059-61 | Fails: -0.063R on 1,926; v1.6 + it $13,748 vs $21,926 | no |
| Xauusd.gang sniper with 5M order block (19 Dec) | Same recipe, OB entry | A503, T0062-64 | Fails: -0.061R on 615; the "1:4" trades -0.141R | no |
| Kishan Chawla to IQCapital "Drift VWAP pullback" (19 Dec) | VWAP trend pull-back, funded-account claim | T0056-58 | Fails: -0.029R on 10,115; its 41.5% E8 "pass" at 1% risk is luck | no |
| Reels of 7 Dec: CRT and market-profile D-shape | Candle-range theory; D-shape breakout | A437 (559-560) | CRT -0.095R (63% wins); D-shape +0.008R, negative at double spread | no |
| Roman Savero volume profile + 4-shapes/footprint reels (8 Dec) | Accumulation box with POC | A451 (596-597) | Time-at-price box passes A401: +0.039R on 1,351 (+0.014R at double spread); tick-volume box fails | **yes** ("Volume profile H1") |
| Drysdale VWAP Wave / VWAP breakout fail / Initial Balance (8 Dec) | Three NQ 5-minute VWAP and IB methods | A452, A455, A453 | All fail; VWAP fail -0.076R on 2,351 | no (VWAP fail weight 0) |
| Finance Wala "10 candlesticks" (8 Dec) | Hammer / star with confirmation | A454 | Fails: -0.207R on 337 | no |
| SachinTRW "3 candle top down" (8 Dec) | PDL sweep + order block | A456 | Fails: -0.055R on 504 | no |
| G Street Trades "Exhaustion Mean Theory" (9 Dec) | Mean reversion on M5 | A460 | Fails: -0.077R on 2,229 despite 73.8% wins; ran as EMT M5 in v1.2-v1.7 (PF 0.72) | no (removed in v1.8) |
| GAPAT "Tradefather" (9 Dec) | Opening range + 8/21 EMA | A464 | Fails: -0.055R on 6,052 | no |
| GraphBabaFx Fib OTE 0.705 / 0.786 (9 Dec) | Fibonacci "optimal trade entry" | A465 | Fails: +0.022R on 1,221, negative last two years | no |
| TWJ Asia "failure swing to EQ" (10 Dec) | Asian sweep back to range middle | A466 | Fails: -0.158R on 393 | no |
| "Learn 5 years in 9 videos" / TradingLab valid FVG (10 Dec) | Fair value gap with 6 checks | A467 | Fails: -0.017R on 410 | no |
| Telegram ad "AI-driven market analysis" (10 Dec) | News-reading AI | A470 | Headlines add AUC +0.003 (needed +0.020): fails | no |
| Follow-up: GDELT live news tone in the ML gate (10 Dec) | 3 news-tone inputs | A471 (T0619) | No proven gain: AUC +0.010 (needed +0.020); kept-trade R fell from +473 to +188; in the bot "by CEO decision" | **yes** (`inp_MixMLNews=true`) |

### Videos and playlists

| Resource (date shared) | What it offers | Tested? | Result in plain words | In v1.8? |
|---|---|---|---|---|
| LuxAlgo "EMA strategy that makes $250K a month" (12 Nov) | EMA crossover | ema-video note | Video unreadable (YouTube bot wall); EMA cross rejected on Nifty and BTC; not run on gold | no |
| Sujith Surya MSNR playlist, 36 videos (20 Nov) | Malaysian S&R: fresh/unfresh levels, QM, sweeps, storyline, session models | A292-A293, A308-A309, A314, A323, A386 | Robust gold test 0 of 384 versions pass; independent study finds no edge; only fresh_v long 12h holds on broker data 2004-2026 (A386); MSNR H1/H2/H4 lost on demo (PF 0.49, A500) | partly (fresh_v long H12 only) |
| Critical Trading playlist, 19 videos (28 Nov; rules 6 Dec) | 13 rule-based daily strategies | A249 | All 13 fail on NSE ETFs incl. GOLDBEES; not run on XAUUSD | no |
| AI Pathways "Claude tested 100,000 price action strategies" (7 Nov) | Regime to core to sleeves architecture | notes only | Proposed an India Nifty/gold ETF rotation; no gold-bot result recorded | no |
| David Arias "Kronos" candlestick model (13 Nov) | Open foundation model for candles | Kronos OOS test, A250 | Nifty daily +13.4% vs +2.4% hold, but fails Bank Nifty; probabilities worse than a coin flip on all 4 markets; not run on gold | no |
| Revelio "Turtle" (14 Nov) | 20/55-day breakout | `turtle` in `src/strategies.py` | On GOLDBEES not better than the existing gold leg; not run on XAUUSD | no |
| Five videos of 13 Nov (platforms, no-code, PnL, Grok desk) | Tools and promotions | notes only | Skipped: no testable rule | no |
| AI Pathways "MIT AI hedge fund" / TradingAgents (18 Oct; reel 21 Nov) | Multi-agent LLM analyst desk | adopted for NSE research | Research input only, never a signal; not gold | no |

### GitHub repos and open source

| Resource (date) | What it offers | Tested? | Result in plain words | In v1.8? |
|---|---|---|---|---|
| djoffrey/HarmonicPatterns (via 17 Dec reel) | Harmonic detection code (MIT) | reference for T0045 | Rules used, no code; result above | no |
| joshyattridge/smart-money-concepts (17 Dec check) | FVG, BOS/CHoCH, OB, liquidity library | read | Not added: its swing points look ahead; own `src/smc.py` covers it | no |
| GoldScalperM15, gold-london-breakout, TPSL, GOLD_ORB (19 Dec) | Asian / London range breakouts | A507 ideas A, L | Asian range -0.007R at double costs; London + EMA50 +0.005R (random beats it 17%); 0-1 of 4 periods better | no |
| Bruhmoment2023-real/malaysian-snr (20 Nov) | Independent MSNR study | used as a cross-check | No edge vs random before costs, about -0.55R after | no |
| amazon chronos-bolt-small / Chronos-2 (5-6 Dec) | Time-series foundation models | A407, A426 | Chronos direction 50.7% H4 / 50.4% H1 / 49.8% M15, loses when traded; Chronos-2 adds +0.007 AUC, dropped | no |
| LightGBM, XGBoost, ExtraTrees (9 Dec) | Tree ensemble for meta-labelling | A429, A442, A443 | Walk-forward twin passed on five firms (A442); the shipped model has no out-of-sample score of its own | **yes** (ML tree gate on 4 lower setups) |
| Open TradingView MSNR scripts (20 Nov) | Written MSNR rules | basis of `src/msnr.py` | See MSNR playlist row | partly |
| awesome-systematic-trading + 8 backtest libraries (5 Dec) | Backtest tooling | licence check | Tools for the lab (quantstats, bt); no gold result | no |

### Papers and books

| Resource | What it offers | Tested? | Result in plain words | In v1.8? |
|---|---|---|---|---|
| Lopez de Prado meta-labelling (AFML ch. 3 and 10), Joubert 2022 | ML that judges or sizes each signal | A426, A429, A443, A491, A513-A516 | Gate kept (A443); brain blocks News drift (A491). Later brains: logistic brain $6,527 vs $8,162 out of sample, A514/A514b and the A516 sizing brain ($8,631 vs $9,111 at double costs) do not beat v1.8; shuffled labels match them | partly (A443 gate + A491 brain; A513-A516 not shipped) |
| Bailey & Lopez de Prado PSR, DSR, PBO, False Strategy Theorem | Overfitting checks | `src/gate.py`, `src/metrics.py` | Pinned to outside numbers (3.26 for 1,000 trials); all pass | partly (lab gate) |
| Benjamini-Hochberg 1995, McLeod-Li 1983, Sortino & Price 1994 | Multiple testing, clustering, downside ratio | A498 | See "14 quant terms" row | partly (lab) |
| Gao, Han, Li & Zhou 2018; Jin 2020; Ma 2025 | Intraday momentum | A507 idea M | Fails: -0.058R at double costs, 0 of 4 periods | no |
| Blose & Gondhalekar 2014, Blose et al. 2018 | Gold rises overnight | A363 B3, A507 idea D | Fails both times (-0.003R at double costs) | no |
| Moskowitz et al. 2012; Szakmary 2010 / Clenow; Holmberg ORB; Connors RSI(2); Moreira & Muir 2017 | Trend, channel, ORB, mean reversion, vol sizing | A363 B1-B6, A507 V | No idea passes; vol sizing raises drawdown 47% (A507) | no |
| Larry Williams, Andrea Unger (World Cup winners) | Volatility breakout; yesterday's-extreme breakout | A433, A435 | Williams +0.099R on 2,264, the only setup that survives Bonferroni; Unger +0.056R passes step 1, fails step 2 | **yes** (Williams) / no (Unger) |
| Wilder 1978 ADX gate | Trade only when trending | A421 | Tested; the pick was "earned size + cushion sizing", not the ADX gate | no |
| Longin & Solnik 2001 | Correlation rises in crashes | T0054-55 | Gold/stocks panic guards cost money | no |
| TradingView FVG/OB placebo studies; Taranto & Khan 2020 martingale | Placebo evidence; martingale ruin | smc-fib-martingale (NSE) | OB no edge; martingale -99.9% on real order; banned in all Kalpa bots | no (banned) |

### Live gold bots studied (19 Dec; trade lists in `/mnt/project-files/gold-top5/`, 11 CSV files)

| Bot | What it offers | Tested? | Result in plain words | In v1.8? |
|---|---|---|---|---|
| Gold Reaper V2 (`gold-reaper-v2-trades.csv`) | Level breakouts with stop orders, fake-out exit, trailing | A507-A513 | Live PF 2.01, 72% wins, 16.9% DD. Our rebuild matches its live weeks (PF 2.03) but loses before it went live: PF 1.07 (0.86 at double costs) 2016-20, 0.98 (0.84) 2021-Oct 2024. KalpaGRStyle EA compiled, not on the demo; inside the ML brain it makes every version worse | no |
| Goldtrade Pro ICM, Range Breakout EA, Prop Firm Gold EA | Daily S/R breakouts, quiet-hours range, prior-day breaks | A507 ideas A, F, T, P | All fail; prior-day high/low (P) closest: better in 3 of 4 periods inside v1.8 but loses alone 2016-20 | no |
| Gold Spike, EdgeTraders, Diamondhill, Algo Mind, Samurai AI | Strong live records | same-minute check | 51-79% of trades open in the same minute as Gold Reaper: copies, not separate strategies | no |
| DFway (`dfway-trades.csv`) | PF 2.09, 192 trades since 27 Nov 2025 | no | Named the only strong independent one; not rebuilt | no |
| Gold Breakout Low Risk, MSC Gold Fund Pro, Paul's HighProfit LowRisk, UpperX Gold | Trade lists saved 19 Dec | no | No result recorded in any doc | no |
| Quantum Queen/Emperor, AI Gold Sniper, Mad Turtle, GoldWave, MSC Gold Stable Pro | Popular EAs | screened | Rejected for grid, martingale, no stop or win-small-lose-big | no |

### Checklists and standards

| Resource | What it offers | Tested? | Result in plain words | In v1.8? |
|---|---|---|---|---|
| 20 quant mistakes standard (19 Dec, re-sent 22 Dec) | Gates for every new strategy | A506 + rails tests | See section 3. The standard points to "section 5 on v1.8" of `reel-quant-mistakes-2026-12-19.md`; that section does not exist on this branch or `origin/main` | yes (rails tests on presets) |

### Other (Drive folder, own designs, friend's EA)

| Resource (date) | What it offers | Tested? | Result in plain words | In v1.8? |
|---|---|---|---|---|
| Drive folder, 9 gold EA files (3 Dec) | 7 EAs/indicators + 2 design docs | review, A360, standalone test | All 7 bots lose or make about $0 over 21 years (Fib618: +$879 in 2 years, -$9,559 over 21); Marubozu trail, H4 regime gate, two-sided sweep added to the bot: none passes | no |
| Akhil's "XAUUSD Institutional EA" design (21 Nov) | H4/H1/M15/M5 filters, 3-trade ladder, phase-3 gate | A315-A317 | As written 0-1 trades in 2 years; loosened about +0.08R; ladder +0.05R; lot formula 10-100x off | no |
| Akhil's "sell to $3,100, then buy, 9 EMA + MSNR" (21 Nov) | Price-level plan | A308 | -0.003R on 1,057; daily-EMA side +0.025R; every Topstep version loses after fees | no |
| "Combine MSNR + FVG + OB" (21 Nov) | Best-of combinations | A314, A323 | +0.28R where picked, +0.01R on unseen data | no |
| Akhil's own bot collection (5 Dec) | 13 bot/timeframe runs | A378 | 0 of 13 make money 2009-2026 after costs | no |
| Friend's "A+ SMC/ICT + EMA 9/21" M15 EA (10 Dec) | Sweep + CHoCH + 5R | A468 | Passes alone (+0.117R on 379) but fails the money test on all five firms | no |

Where v1.8's ten setups came from: Williams (World Cup, A433), Volume profile H1 (reel, A451), Order block strong (reel,
A462), MSNR fresh_v long H12 (playlist, A386); Donchian H4 (A401), Donchian H1/M30 and Pullback M15/M5 (A413-A414) and
News drift (A410) are the lab's own rules. The ML gate and brain come from the meta-labelling papers.

## 2. Not yet tested (no backtest result in any doc)

- **T0042 / T0043 / T0044** (candle families from bars, chart patterns, weak/normal/strong OB zones as filters on bot
  trades): pre-registered 17 Dec, never run. Fair test: run `reel_patterns_ob.py` on the OANDA M1 file with the rules as written.
- **A476 order block + break of structure** (Order Block Terminal reel): pre-registered, no result. Fair test: A462 frame,
  BOS-alone and BOS+strong arms, A401 then the money test.
- **DFway** live bot: fair test: rebuild from `dfway-trades.csv` like A509-A512 and judge only on years before it went live.
- **Gold Breakout Low Risk, MSC Gold Fund Pro, Paul's HighProfit LowRisk, UpperX Gold** trade lists: fair test: first
  check for grid/martingale and same-minute copying of Gold Reaper, then rebuild only an independent, stop-loss bot.
- **Kronos on gold**: only Nifty / Bank Nifty were tested. Fair test: XAUUSD bars after Aug 2025 (after its training data),
  Brier vs random walk, then as a filter on v1.8 trades.
- **MSNR session models** (Asia range BOS, 30-minute breaker blocks, playlist setups 1, 4, 5, 7) and video 13.1
  "probability magic levels": fair test: code from the video text, A401 on OANDA M1. (Asian-range ideas in A466/A507 failed.)
- **Critical Trading's 13 rules and Turtle on XAUUSD**: tested only on NSE ETFs / GOLDBEES. Fair test: daily XAUUSD with
  A401 (note: Donchian D1 was earlier dropped with only 93 trades).
- **Drive-folder overlays** "max 3 trades a day" and "pause after 2-3 losses" on v1.8: fair test: replay the v1.8 trade
  list with each overlay, pre-registered, compared on $ and drawdown in each period.
- **"Skip Donchian H1 and Pullback M15 when gold is wild"** (A506 question): fair test: pre-register, judge on a held-out
  period only, since the cells were found on all the data.
- **Trading against a fresh hammer/star** (+0.49R on 36 trades, seen after looking): fair test: its own pre-registered trial.
- **Prior-day high/low breakout (P) and Order block strong**: both marked "recheck after more 2026-27 data".
- **Setup retirement rule** (mistake 15) and a **no-look-ahead test for Pullback M15/M5**: proposed, not written.
- **KalpaGRStyle side-by-side on the demo**: built, not run live (needs Akhil's yes).
- Cannot be tested on MT5 spot gold: liquidity heatmap, CVD, buy share, order-book imbalance (no depth or real volume);
  statistical arbitrage (one symbol).

## 3. 20 quant mistakes: how the gold research stands

Source for every line unless named: `reel-quant-mistakes-2026-12-19.md` section 3 (judged on v1.7) and section 4 results.

1. Overfitting: **covered**. Pre-registered A401 rule, walk-forward, PBO, DSR, trials log (`trials.csv`).
2. Revenge trading: **partly**. Day loss stop and firm day-line check; no streak pause on purpose (A347); after one loss -0.128R on 1,720 trades (D2, no flag).
3. Look-ahead bias: **covered, one gap**. Causal tests, Donchian H1/M30 test added; Pullback M15/M5 still have no truncation test.
4. FOMO entries: **covered**. Closed-bar signals, spread/spike/news guards, 2-hour block around CPI, jobs, FOMC.
5. Averaging down: **partly**. No martingale/grid; v1.7/v1.8 allow 2 trades per lower setup; "add to loser" trades +0.217R (D1, no flag).
6. Over-leverage: **covered**. 0.30% risk, 0.10 lot per $10K cap, 2x min-lot limit, 2% open risk; rails test on all presets.
7. Gambler's fallacy: **covered**. No size change after wins or losses; rails test.
8. Ignoring costs: **partly**. Spread and doubled-spread test everywhere; swap not in gold replays (D6: one more spread + swap cuts $26,365 to $13,833).
9. Survivorship bias: **covered where it applies** (one market; point-in-time lists for Nifty work).
10. No stop-loss: **covered**. Minimum $1.50 stop on every order, kill switch, rails test.
11. Small samples: **covered**. 30+ OOS trades in the gate, A401 needs 200; every v1.7 setup has 100+ trades (D3).
12. Confirmation bias: **partly**. Rules pushed before results, failed trials kept. The daily demo check compares with v1.7; `demo_vs_replay.py` has a v1.8 entry whose start waits for the v1.8 deploy.
13. Recency bias: **covered**. Both halves, last two years, last 12 months (D4).
14. Anchoring: **covered**. Rule-based exits, fixed loss limits.
15. Sunk cost: **partly**. EMT M5 was finally removed in v1.8 (A500), but no written retirement rule exists.
16. Correlation is not causation: **partly**. ML gate has no out-of-sample score of its own (`ml-gate-ea-2026-12-09.md`); A513-A516 brains match shuffled-label twins (`best-bots-ideas` sections 7-9).
17. Regime blindness: **partly**. H4 trend filter, spike breaker; D4 found Donchian H1 (-0.205R) and Pullback M15 (-0.057R) lose in wild gold; untested as a rule.
18. Data snooping: **covered, with a finding**. BH/Bonferroni (A498): News drift and Volume profile do not survive BH, yet both run in v1.8.
19. All-in on one: **partly**. No setup over 21% of profit, but 57% of multi-trade days are one-way bets on gold (D7); 2% open-risk cap limits it.
20. Ignoring tail risk: **partly**. Gap budget, news de-risk, Monte Carlo; worst $10K-basis day -$188; 79% of bootstrapped years see an $800 fall from a peak (D5b).

Tally: covered 11 (1, 3, 4, 6, 7, 9, 10, 11, 13, 14, 18; 3 and 18 with a caveat), partly 9 (2, 5, 8, 12, 15, 16, 17, 19, 20), not covered 0.
