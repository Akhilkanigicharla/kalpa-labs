# Gold bot: every input Akhil has given, what was tested, and how the A546 quant brain uses it (23 Dec 2026)

This extends `gold-resources-inventory-2026-12-22.md` (66 resources, read in full) with everything from 22-23 Dec, and
adds one column: what the new quant brain (A546, `research/quant-brain-2026-12-23.md`) does with each. Nothing is
dropped silently: every row says Kept, Input, Used, Queued (goes to the daily research loop's backlog,
`research/quant_brain_queue.json`) or Out (with the test that failed). Research only, not investment advice.

Other sources read for this file: `00-hq/handover/gold-bot.md`, the gold-bot channel's notes as copied to this session
(its timeline and memory cannot be opened from a thread), `/mnt/project-files/standards/trading-quant-mistakes-20-2026-12-19.md`,
`competition-winners-2026-12-22.md`, `best-bots-ideas-2026-12-19.md` sections 1-13, PRs 129, 132, 133 (merged), 180 and 214.

## 1. Bot history (what runs and why)

| Version | What changed | Out-of-sample result (2017 to Dec 2026, fixed $10K, double costs) | Demo |
|---|---|---|---|
| v1.7 | 10 setups + ML tree gate + brain + news tone; EMT M5 on | (base of A500 loss audit) | until 22 Dec 08:20 UTC |
| v1.8 | EMT M5 off (mean reversion lost: PF 0.72 on demo) | $9,111, worst drop $2,987, 38.1% green days | 22 Dec 08:20-09:51 UTC |
| v1.9 | + wild-gold skip: Donchian H1 and Pullback M15 skipped when D1 ATR / 100-day median > 1.5 | $9,498, worst drop $2,987, 38.5% green days | since 22 Dec 09:51 UTC |

## 2. New since 22 Dec

| Input (date) | What it offers | Tested | Result | A546 brain |
|---|---|---|---|---|
| Competition winners' methods (22 Dec, A518) | Jane Street / Optiver / G-Research habits: purge + embargo, frequent refits, |R| weights, seed averaging, daily-utility score | A518 ensemble brain | 40.6% green days but $6,259 vs $9,498 | Used: monthly/quarterly refits with purge + 5-day embargo, daily-utility and green-day scoring in the judge |
| "Wild gold" skip (PR 129 finding, A517/A519) | Skip two setups on very volatile days | A517 Q1, A519 | $9,498 vs $9,111; random skips match it 1 in 20 | Kept (v1.9) |
| Max 3 trades a day, pause after losses, setup retirement (Drive folder / reels) | Overlays | A517 Q3-Q5 | None beat v1.8 | Out (re-checked yearly by the loop) |
| Scalp brain, +$2/+$3 quick trades (22 Dec, A520) | Many quick wins | PR 180 | All negative after costs: +$2 ML -$1,334, +$3 ML -$1,311 | Out as fixed-$ targets; quick wins re-tested as +1R halves of v1.9's own trades (A546 q) |
| Quick-trade ML brain (22 Dec, A521) | LightGBM picks M5 quick trades | PR 180 | Fails all 3 rules: -$1,681 at double costs | Out; best shape (+1.5/-1 ATR, +$184) queued for 2027 data |
| Top-down 4H/1H/15M/5M reel (23 Dec, A545) | Direction, liquidity, setup, confirmation | PR 214 | Nothing beats v1.9; 4H EMA50 switch $9,959 but drop $3,484 | Input: td_score is the "confirmations agree" test for scale-in (A546 s) |
| Forecast "6-7 setups ahead" (23 Dec, A546) | Best ML model predicts next setups; re-plan when wrong | A546 forecast_bench + quant_brain_v2 | Benchmark: quant-brain note 4c. As a filter on v1.9 the 24 h LightGBM forecast passed (+$611, drop -$264) but the gain is small and depends on the seed | Daily planner lists the next setups with probability and invalidation |
| Technical + fundamental drivers (23 Dec) | US dollar, real yields, Fed/CPI days | A546 m | $11,144 but worst drop $3,054 (fails); best in 2021-2024 | Input to the forecast model (FRED DTWEXBGS, DFII10; event timing already in) |
| Scale-in + quick win + runner (23 Dec) | More trades when confirmed; quick profit + runners | A546 q, s, qs | Quick win + runner $1,783 (cuts the big winners); scale-in $9,105 with a bigger drop (random adds do as well) | Out |
| Agent swarm (23 Dec) | One agent per job, best free model each | built | daily workflow | Roles: market research, data, model picker, setup planner, risk, judge, demo watcher |

## 3. Every resource from the 22 Dec inventory, row by row

| Group | Resource | In v1.8/v1.9 | A546 brain |
|---|---|---|---|
| Reels (Instagram / Facebook) | SpikeCharting "GPT-6.3 Astra vs Claude Fable 5.2" (17 Dec) | no (OB and POC already were) | Out: 32 harmonics in 17 years; the bot trades it agrees with average -0.284R (T0045). OB and POC parts already live. |
| Reels (Instagram / Facebook) | Same reel, the AI's trade reverse-engineered (17 Dec) | no | Out: -0.010R on 5,014 (T0046-48). Its sweep + CHoCH idea lives on as td_sweep / td_m5_bos inputs (A545). |
| Reels (Instagram / Facebook) | "14 candlestick patterns" (17 Dec) | no | Input: engulfing as td_m5_engulf (A545). Bar-built filters T0042-43 never ran: queued for the daily loop. |
| Reels (Instagram / Facebook) | Bitsoftrade "14 chart patterns" screenshot (18 Dec) | no | Out: 13 of 14 fail, bull flag fails the money test (A494-495). |
| Reels (Instagram / Facebook) | Phantom PIP "Order block strength levels" (9 Dec, again 17 Dec) | **yes** (setup "Order block strong", weight 1.0) | Kept: 'Order block strong' is one of v1.9's setups (weight 1.0). Zones-as-filter T0044 queued. |
| Reels (Instagram / Facebook) | Bhupesh Thukral "Order Block Terminal" (10 Dec) | no | Input: its break-of-structure rule is td_h4_bos / td_m5_bos (A545). OB+BOS setup A476 queued. CVD/order book impossible on MT5 spot gold. |
| Reels (Instagram / Facebook) | Kishan Chawla "14 quant terms" (18 Dec) | partly (lab checks only) | Used: walk-forward, Monte Carlo/luck tests, BH/Bonferroni, regime inputs are the brain's judge rules. |
| Reels (Instagram / Facebook) | Bhupesh Thukral "quant-formulas-trading" plugin (18 Dec) | partly (lab tests only) | Used as reference only (formulas match our pinned metrics); plugin not installed. |
| Reels (Instagram / Facebook) | Kishan Chawla options quiz, Levels 1-5 (18 Dec) | no | Out: 6 filters, none pass (T0050-55). |
| Reels (Instagram / Facebook) | "Technical Trading" top 5 LuxAlgo liquidity indicators (18 Dec) | no (EA logs liquidity levels as context only) | Input (own code, licence is non-commercial): liquidity room/sweep as td_liq_room, td_liq_risk, td_sweep (A545). |
| Reels (Instagram / Facebook) | @wickcheck "Rebuild any EA with AI" (19 Dec) | partly (monitoring only) | Used: demo-vs-replay monitoring = the Demo watcher role. Cloning paid EAs stays out (MQL5 terms). |
| Reels (Instagram / Facebook) | QuantFinance AI "20 trading mistakes quants never make" (19 Dec, re-sent 22 Dec) | **yes** (v1.8 = EMT off; rails tests) | Kept: rails tests on every preset; the judge applies them to every proposal. |
| Reels (Instagram / Facebook) | NiccoFx "3-step sniper entry" 1H/15M/5M FVG (19 Dec) | no | Out as a setup (-0.063R, A502); its 1H sweep / 15M / 5M steps are A545 inputs. |
| Reels (Instagram / Facebook) | Xauusd.gang sniper with 5M order block (19 Dec) | no | Out (-0.061R, A503). |
| Reels (Instagram / Facebook) | Kishan Chawla to IQCapital "Drift VWAP pullback" (19 Dec) | no | Out (-0.029R, T0056-58). |
| Reels (Instagram / Facebook) | Reels of 7 Dec: CRT and market-profile D-shape | no | Out (A437). |
| Reels (Instagram / Facebook) | Roman Savero volume profile + 4-shapes/footprint reels (8 Dec) | **yes** ("Volume profile H1") | Kept: 'Volume profile H1' setup in v1.9. |
| Reels (Instagram / Facebook) | Drysdale VWAP Wave / VWAP breakout fail / Initial Balance (8 Dec) | no (VWAP fail weight 0) | Out (A452/A453/A455). |
| Reels (Instagram / Facebook) | Finance Wala "10 candlesticks" (8 Dec) | no | Out (-0.207R, A454). |
| Reels (Instagram / Facebook) | SachinTRW "3 candle top down" (8 Dec) | no | Out (-0.055R, A456); its top-down idea re-tested as A545. |
| Reels (Instagram / Facebook) | G Street Trades "Exhaustion Mean Theory" (9 Dec) | no (removed in v1.8) | Out: EMT M5 removed in v1.8 (PF 0.72 on demo). |
| Reels (Instagram / Facebook) | GAPAT "Tradefather" (9 Dec) | no | Out (-0.055R, A464). |
| Reels (Instagram / Facebook) | GraphBabaFx Fib OTE 0.705 / 0.786 (9 Dec) | no | Out (A465). |
| Reels (Instagram / Facebook) | TWJ Asia "failure swing to EQ" (10 Dec) | no | Out (-0.158R, A466). |
| Reels (Instagram / Facebook) | "Learn 5 years in 9 videos" / TradingLab valid FVG (10 Dec) | no | Out as a setup (A467); FVG lives on as td_m15_fvg input (A545). |
| Reels (Instagram / Facebook) | Telegram ad "AI-driven market analysis" (10 Dec) | no | Out: headlines add AUC +0.003 (A470). |
| Reels (Instagram / Facebook) | Follow-up: GDELT live news tone in the ML gate (10 Dec) | **yes** (`inp_MixMLNews=true`) | Kept: news-tone inputs in the live gate; the Market research role refreshes it daily. |
| Videos and playlists | LuxAlgo "EMA strategy that makes $250K a month" (12 Nov) | no | Input: EMA side on 4H/D1 is in the brain (td_h4_ema, ema_d1_side); crossover as a setup stays out. |
| Videos and playlists | Sujith Surya MSNR playlist, 36 videos (20 Nov) | partly (fresh_v long H12 only) | Kept: MSNR fresh_v long H12 only. Session models queued for the daily loop. |
| Videos and playlists | Critical Trading playlist, 19 videos (28 Nov; rules 6 Dec) | no | Queued: 13 rules never run on XAUUSD. |
| Videos and playlists | AI Pathways "Claude tested 100,000 price action strategies" (7 Nov) | no | Used: regime -> core -> sleeves architecture = regime step of the daily loop. |
| Videos and playlists | David Arias "Kronos" candlestick model (13 Nov) | no | Benchmarked on gold for the first time in A546 (forecast_bench.py). |
| Videos and playlists | Revelio "Turtle" (14 Nov) | no | Queued: never run on XAUUSD (Donchian D1 dropped with 93 trades). |
| Videos and playlists | Five videos of 13 Nov (platforms, no-code, PnL, Grok desk) | no | Out: no testable rule. |
| Videos and playlists | AI Pathways "MIT AI hedge fund" / TradingAgents (18 Oct; reel 21 Nov) | no | Used: pattern for the agent roles (analyst / risk / judge); never a signal. |
| GitHub repos and open source | djoffrey/HarmonicPatterns (via 17 Dec reel) | no | Out (see harmonic reel). |
| GitHub repos and open source | joshyattridge/smart-money-concepts (17 Dec check) | no | Out: its swings look ahead; own lookahead-tested code (topdown_features.py) replaces it. |
| GitHub repos and open source | GoldScalperM15, gold-london-breakout, TPSL, GOLD_ORB (19 Dec) | no | Out (A507 ideas A, L fail). |
| GitHub repos and open source | Bruhmoment2023-real/malaysian-snr (20 Nov) | no | Used as the independent cross-check that MSNR has no broad edge. |
| GitHub repos and open source | amazon chronos-bolt-small / Chronos-2 (5-6 Dec) | no | Re-benchmarked in A546 with Chronos-2, TimesFM 2.5, Kronos, LSTM, LightGBM on a clean window. |
| GitHub repos and open source | LightGBM, XGBoost, ExtraTrees (9 Dec) | **yes** (ML tree gate on 4 lower setups) | Kept: ML tree gate; LightGBM is the brain's forecast model. |
| GitHub repos and open source | Open TradingView MSNR scripts (20 Nov) | partly | Kept: basis of src/msnr.py. |
| GitHub repos and open source | awesome-systematic-trading + 8 backtest libraries (5 Dec) | no | Used: tooling only; licence rules (no AGPL / Commons Clause). |
| Papers and books | Lopez de Prado meta-labelling (AFML ch. 3 and 10), Joubert 2022 | partly (A443 gate + A491 brain; A513-A516 not shipped) | Used: forecast gate and scale-in are meta-labelling on v1.9's own signals; purge + embargo in every refit. |
| Papers and books | Bailey & Lopez de Prado PSR, DSR, PBO, False Strategy Theorem | partly (lab gate) | Used: judge rules (PSR/DSR/PBO) in the lab gate. |
| Papers and books | Benjamini-Hochberg 1995, McLeod-Li 1983, Sortino & Price 1994 | partly (lab) | Used: judge rules. |
| Papers and books | Gao, Han, Li & Zhou 2018; Jin 2020; Ma 2025 | no | Out (A507 M). |
| Papers and books | Blose & Gondhalekar 2014, Blose et al. 2018 | no | Out (A363 B3, A507 D). |
| Papers and books | Moskowitz et al. 2012; Szakmary 2010 / Clenow; Holmberg ORB; Connors RSI(2); Moreira & Muir 2017 | no | Out; vol sizing raised drawdown 47% (A507 V). |
| Papers and books | Larry Williams, Andrea Unger (World Cup winners) | **yes** (Williams) / no (Unger) | Kept: Williams setup (only one surviving Bonferroni). Unger out. |
| Papers and books | Wilder 1978 ADX gate | no | Out: not the pick in A421. |
| Papers and books | Longin & Solnik 2001 | no | Out (T0054-55). |
| Papers and books | TradingView FVG/OB placebo studies; Taranto & Khan 2020 martingale | no (banned) | Used: martingale and grids banned in every proposal (risk role). |
| Live gold bots studied (19 Dec; trade lists in `/mnt/project-files/gold-top5/`, 11 CSV files) | Gold Reaper V2 (`gold-reaper-v2-trades.csv`) | no | Out as a strategy (loses 2016-2024 after costs); its level-breakout timing kept as research reference. KalpaGRStyle side-by-side waits on Akhil. |
| Live gold bots studied (19 Dec; trade lists in `/mnt/project-files/gold-top5/`, 11 CSV files) | Goldtrade Pro ICM, Range Breakout EA, Prop Firm Gold EA | no | Out (A507). |
| Live gold bots studied (19 Dec; trade lists in `/mnt/project-files/gold-top5/`, 11 CSV files) | Gold Spike, EdgeTraders, Diamondhill, Algo Mind, Samurai AI | no | Out: copies of Gold Reaper. |
| Live gold bots studied (19 Dec; trade lists in `/mnt/project-files/gold-top5/`, 11 CSV files) | DFway (`dfway-trades.csv`) | no | Queued: rebuild from its trade list, judge only on years before it went live. |
| Live gold bots studied (19 Dec; trade lists in `/mnt/project-files/gold-top5/`, 11 CSV files) | Gold Breakout Low Risk, MSC Gold Fund Pro, Paul's HighProfit LowRisk, UpperX Gold | no | Queued: martingale/copy screen, then rebuild if independent. |
| Live gold bots studied (19 Dec; trade lists in `/mnt/project-files/gold-top5/`, 11 CSV files) | Quantum Queen/Emperor, AI Gold Sniper, Mad Turtle, GoldWave, MSC Gold Stable Pro | no | Queued: never run on XAUUSD (Donchian D1 dropped with 93 trades). |
| Checklists and standards | 20 quant mistakes standard (19 Dec, re-sent 22 Dec) | yes (rails tests on presets) | Kept: standard for every proposal. |
| Other (Drive folder, own designs, friend's EA) | Drive folder, 9 gold EA files (3 Dec) | no | Out: all 7 bots lose over 21 years. |
| Other (Drive folder, own designs, friend's EA) | Akhil's "XAUUSD Institutional EA" design (21 Nov) | no | Input: its H4/H1/M15/M5 filter stack is the A545 top-down check; 3-trade ladder tested again as scale-in (A546 s/qs). |
| Other (Drive folder, own designs, friend's EA) | Akhil's "sell to $3,100, then buy, 9 EMA + MSNR" (21 Nov) | no | Out (A308). |
| Other (Drive folder, own designs, friend's EA) | "Combine MSNR + FVG + OB" (21 Nov) | no | Out: +0.01R on unseen data (A314, A323). |
| Other (Drive folder, own designs, friend's EA) | Akhil's own bot collection (5 Dec) | no | Out: 0 of 13 make money. |
| Other (Drive folder, own designs, friend's EA) | Friend's "A+ SMC/ICT + EMA 9/21" M15 EA (10 Dec) | no | Out: fails the money test on all firms (A468). |

## 4. Not testable on MT5 spot gold

Liquidity heatmaps, CVD, buy share and order-book imbalance need real volume or depth (MT5 gold gives tick counts
only); statistical arbitrage needs a second instrument. These stay out.
