# Reel check 19 Dec 2026: "Rebuild any EA" (Instagram) and "20 trading mistakes quants never make" (Facebook) (A506, T0070)

Asked by Akhil 19 Dec 2026 08:30 IST (Instagram link) and 08:31 IST (Facebook reel screenshot). Research only; the running bot, its presets and its account are unchanged.

## 1. Rules (pushed before any result)

The running bot is v1.7 (`ea/phase5/presets/Demo_v17_stack_10K.set`, deployed 18 Dec). Its replay is `research/min_lot_v17.py` at the 2x min-lot budget (A499). `research/quant_mistakes_v17.py` describes that replay; it searches no parameter, so it adds one trial (T0070) and changes nothing.

- D1 averaging down (mistake 5): a stacked trade (same setup, same side, while another is open) is "add to loser" when its entry is at a worse price than the open one, else "add to winner". Flag: "add to loser" has at least 30 trades and a mean R below zero.
- D2 revenge trading / gambler's fallacy (2, 7): each trade labelled by the last trade that closed before it: first, after win, after loss, after 2+ losses in a row. Flag: "after 2+ losses" has at least 30 trades and a mean R below zero.
- D3 small samples (11): trades per setup; under 30 = too few to judge, under 100 = thin.
- D4 recency and regime blindness (13, 17): R per setup in calm / normal / wild gold (20-day volatility ranked against the past 500 days) and up / down trend (close against its 200-day average), both known the day before; and the last 12 months. Flag: any cell with at least 30 trades and a mean R below zero.
- D5 tail risk (20): worst day, worst 5 days, CVaR 95% and 99% of days with a closed trade, longest losing run, and 10,000 bootstrapped years (5-day blocks, seed 7): chance of an $800 fall from a peak (E8 8% static loss) and of a -$250 day (E8 day line). Realised P&L only; open-trade dips are deeper.
- D6 ignoring costs (8): one more spread of $0.20 per oz on every trade, plus a swap of $0.13 per oz a night (the top of what the live demo paid, `research/validation/live-match-2026-12-05.md`), Wednesday night x3, same lots.
- D7 all-in on one (19): share of profit by setup, and the share of multi-trade days whose trades all point the same way.
- D8: the v1.7 trade list from 1 Sep 2026, for the daily demo check, which still compares the demo with the v1.4 replay.
- Preset rails (`tests/test_quant_mistakes_rails.py`, no data): every deployable and prop-firm preset keeps a day loss stop and trade cap (2), no streak sizing (5, 7), at most 0.5% risk a trade and 0.10 lot per $10K (6), a minimum stop (10), an open-risk cap that fits the firm's day line with the EA's 1.25x stop-slip allowance (19, 20), a weekend gap budget (20) and the kill switch.

Added after the first run (19 Dec, 08:53 IST, run 50435971973) and before the second, measurement only: D5b repeats D5 with every trade's $ scaled to a $10K balance at its entry (the replay compounds, so later years' dollars come from a balance up to about $36K and the first D5 overstates a $10K year), and D6 splits the extra cost into spread and swap and gives it per setup. D9 (trial T0071, added at the same time): the first run flagged EMT M5 as losing in every volatility and trend cell and over the last 12 months while it runs at weight 1.0; D9 replays the same v1.7 account once with every EMT M5 trade removed (trades, $, worst drawdown, worst day, last 12 months, each year). One config, no search. The first run's numbers are kept in section 4 next to the second's. The run also commits its report and the v1.7 trade list (from 1 Sep 2026) to the branch, because the sandbox cannot download run artifacts.

A flag is a question for Akhil, not a change: any rule that would come from it is a new pre-registered trial, and nothing reaches the bot without his yes.

## 2. Reel 1 (Instagram, @wickcheck, posted 15 Dec 2026): "Replicate any MT5 trading bot using AI"

Opened logged out in the cloud browser on 19 Dec (instagram.com/reel/Dg9wygZv3H7, verified account, about 717 likes and 337 comments). Frames read one by one:

- The MT5 Market tab (Vantage Markets live account) with paid gold EAs: Scraper Gold $125, Kaito $449, The Invincible $399.95, Gold Beaver $549, MoonDog EA $250, The Range Reaper $499, The Gold Reaper $949, Quantum Titan $999.99, CryonX EA $559, Arasaka $249, OTS Ultimate $499, Big Gold Crown $245, Allylla Pullback $349, The Gold Legacy $349, Hydra X15 $99. A caption reads "MT5 No.1 Algo bot".
- A web page "MT5 Expert Advisors. Rebuild any EA. Six steps from the MQL5 Market to your own tested version": step 2 Prompt (paste the product description, ask the AI to question you first), step 3 Test (run the free demo in the Strategy Tester, save the report), step 4 Share (give the AI your settings, report and price bars), step 5 Build (paste the code into MetaEditor, compile). Footer: "Same settings. Same data. Your own version to test and improve. Backtests aren't live results."
- The Strategy Tester running "Scraper EA Replica.ex5" on XAUUSD+ M1, 1 Jan to 7 Dec 2026, modelling "1 minute OHLC", delays "Zero latency, ideal execution", $10,000, 1:500, and a rising equity curve. The navigator also lists "Currency pro Replica".
- No site address, repo, AI product or price is shown; the comments ask for "the prompt" and one says brokers, slippage and live markets will break it. The caption and comments name nothing more.

What I checked:

| Claim or tool | Finding | Source (read 19 Dec 2026) |
|---|---|---|
| The method | MetaQuotes publishes the same idea itself: "Reverse Engineering of Strategy Using AI with MetaTrader" (15 prompts, e.g. "create and compile a prototype MQL5 EA, then run a six-month backtest and compare it with my history"), user fully responsible, no accuracy claim. The reel's page is a different, unnamed page. | metatrader5.com/en/terminal/help/practical_examples/strategy_reverse_engineering |
| AI inside MT5 | Real: built-in AI Assistant (free MQL5 lite model, MQL5 account sign-in) and MCP for outside agents (Claude Code, Codex named). Already recorded in `00-hq/research/reel-repos-2026-12-17.md` section 4 (build 6380, 3 Dec 2026). | metatrader5.com/en/terminal/help/mcp_and_ai |
| Copying a Market EA | MQL5 Market customer terms bar "creation of similar products, decompiling, disassembling" (section IV.1) and deriving source code (III.13.1), unless the seller's licence says otherwise. Rebuilding a paid product from its demo is at best grey; selling it would break these terms. | mql5.com/en/market/terms/customer |
| The reel's test | "1 minute OHLC" generates only 4 prices a minute; MetaQuotes calls real-tick testing "as close to real conditions as possible". An MQL5 blog test (14 Dec 2026, 14 EAs, EURUSD M15): 9 of 14 profitable on 1-minute OHLC, 2 of 14 on real ticks; median profit factor 1.18 to 0.45. Zero latency hides slippage. So the reel's curve proves nothing. | metatrader5.com/en/terminal/help/algotrading/tick_generation; mql5.com/en/blogs/post/784669 |

Verdict: **reference only, nothing added.** Kalpa does not copy other sellers' EAs (Market terms) and never sells trading bots or signals (SEBI rule, root CLAUDE.md rule 4). The one useful idea, "compare the bot's own live trades with its own replay", is what `research/demo_vs_replay.py` does, and this PR points it at the version that actually runs (section 4). The reel's test settings are a live example of mistakes 3 and 8 below: our replays already use 1-minute bars with a fill after the signal bar, a spread on every trade and a doubled-spread test (A401).

## 3. Reel 2 (Facebook, "QuantFinance AI", marked "AI content"): "20 trading mistakes quants never make"

From Akhil's screenshot (the reel itself was not opened; the screenshot shows the whole card). The card names the 20 mistakes with one small chart each and no tool, repo or source; the brand line reads quantfinance.ai. It is a checklist, not a claim to test, so it was turned into the check below.

### The 20 mistakes against the gold bot and its research lab

"Guarded" means code or a written rule in this repo stops it, with the place named; "partly" means a gap remains, said in the row.

| # | Mistake | Gold bot / lab | Evidence |
|---|---|---|---|
| 1 | Overfitting | Guarded | Pre-registered A401 rule for every idea (enough trades, positive before and after 2018, last two years, doubled spread) then the money test on firm rules; `src/gate.py` walk-forward, PBO (CSCV), DSR. 13 of 14 chart patterns failed it on 18 Dec (A494). |
| 2 | Revenge trading | Partly | A bot does not get angry, but rules can still trade on after losses. The EA stops for the day at 1.5% ($150) of closed losses and skips any entry that could break the firm's day line (`CMixEngine.mqh` RoomFor, A480); rails test. The live setups have no cooldown or losing-streak pause on purpose (A347: the pause was never in their backtests and cut tested trades); the 1-hour pause in `Guards/CDailyDrawdownGuard.mqh` only guards the main sleeve, which is off. D2 measures trades taken after losses. |
| 3 | Look-ahead bias | Guarded, one gap closed | `src/causal.py` truncation and future-scramble tests in the gate; replays fill after the signal bar; MSNR and pattern inputs have no-look-ahead tests. New: `test_lower_signals_have_no_look_ahead` for Donchian H1/M30 (two of the four stacking setups). The pullback M15/M5 signals still have no such test. |
| 4 | FOMO entries | Guarded | Entries only from a closed-bar signal; the live setups pass the spread guard, circuit breaker (price spike), news guard and a 2-hour block around CPI, jobs and FOMC (`CMixEngine.mqh` gate); the paper Risk Warden blocks any order the signal did not make (`src/risk.py` "override"). |
| 5 | Averaging down | Partly | No martingale or grid; streak sizing off in every preset (rails test). But v1.7 lets Donchian H1/M30 and pullback M15/M5 hold 2 trades of the same setup (A497), so a second buy can open below a losing first one. D1 below measures it. |
| 6 | Over-leverage | Guarded | 0.30% risk a trade, 0.10 lot cap per $10K, min-lot overshoot at most 2x (A499), 2% total open risk; rails test on all 12 presets. |
| 7 | Gambler's fallacy | Guarded | No size change after wins or losses in any preset (`inp_MixStreakSizing=false`; the main sleeve's `inp_StreakSizing=true` default is inert because its weight is 0 everywhere, and the rails test now fails if both are ever on). D2 checks the data. |
| 8 | Ignoring costs | Partly | $0.20 per oz on every trade, doubled-spread test in A401, cost rates dated and stale-checked (`src/costs.py` for India). Swap is not in the gold replays; the live demo paid $0.05-0.13 a night per 0.01 lot. D6 adds it with one more spread. |
| 9 | Survivorship bias | Guarded where it applies | Gold is one market, so no dead symbols; the Nifty stock work uses point-in-time index lists (A290, `src/index_membership.py`). The MT5 Market list in reel 1 is itself survivor-only (top-rated shown). |
| 10 | No stop-loss | Guarded | Every mix order needs a stop of at least $1.50 (`inp_MinStopUsd`) and the EA's SL range 30-80 pips; prop-firm hard floor; kill switch; rails test. |
| 11 | Small samples | Guarded, checked | Gate needs 30+ out-of-sample trades; A401 rejects thin results (Donchian D1 with 93 trades). D3 lists trades per setup in v1.7. |
| 12 | Confirmation bias | Partly | Rules pushed before results, every failed trial kept in `research/trials.csv` (70 rows), fresh-reviewer (Goldfish) reviews. Gap: the daily demo check still compared v1.7's trades with the v1.4 replay, so a drift could be read as normal. Fixed in this PR (section 4). |
| 13 | Recency bias | Guarded, checked | A401 needs both halves (before/after 2018) and the last two years; D4 adds the last 12 months per setup. |
| 14 | Anchoring | Guarded | Exits are rule-based (stop, target, trail, opposite channel); no manual moves; loss limits are fixed to the firm's static start balance on purpose (E8 counts from the start). |
| 15 | Sunk cost | Partly | Failed sleeves are switched off with the reason in the code (e.g. MSNR H1/H2 "lost in EA order", M5 scalps "lose 0.08R"). No written rule yet for retiring a running setup on demo results; proposed below. |
| 16 | Correlation is not causation | Partly | The ML tree gate (1,000 trees, 23 inputs) is a correlation model; its walk-forward twin passed (A442), but the final model has no out-of-sample score of its own (`validation/ml-gate-ea-2026-12-09.md`). Kept as is; the demo check is its live test. |
| 17 | Regime blindness | Partly | H4 trend filter on the lower setups, regime tools in `src/strategies.py`, circuit breaker on ATR spikes. D4 measures each setup in calm, normal and wild gold and in up and down trends. |
| 18 | Data snooping | Guarded | Trial registry feeds DSR; Benjamini-Hochberg and Bonferroni (A498, 18 Dec): only 16 of 80 setups survive BH. |
| 19 | All-in on one | Partly | One market (gold) by design, many setups, 2% open-risk cap; the Nifty ETF track is separate money. D7 measures how much profit rests on one setup and how often all trades point one way. |
| 20 | Ignoring tail risk | Partly | Weekend gap budget (3.75% gap, worst seen 3.56%), holiday cut, news de-risk, circuit breaker, Monte Carlo ruin (`src/smc.py`). Residual: the 2% open-risk cap fits the E8 $250 day line only with the EA's 1.25x slip allowance; a 2x gap through every stop costs $400 (rails test pins this). D5 measures the replay's tails. |

## 4. Results (T0070 run 50437420688 and T0071, 19 Dec 2026; the first run 50435971973 gave the same D1-D7 numbers)

v1.7 replay, 2016 to 11 Dec 2026 (the end of the public OANDA data): 14,828 trades, +$26,365 on a compounding $10K, the same total as `min_lot_v17.py` at 2x (check passed). Full numbers: `reports/quant-mistakes-v17-2026-12-19.json`.

- **D1 averaging down:** 2,231 stacked trades opened at a worse price than an open trade of the same setup: +0.217R a trade, 11.8% wins, +$2,583. Adding to a winner: 3,170 trades, +0.147R. Single: 5,568, +0.091R. No flag: in these trend setups the second, cheaper entry has paid. It stays a rule to watch, because a 12% win rate means long losing runs.
- **D2 after losses:** after one loss 1,720 trades at -0.128R ($-1,281); after 2+ losses in a row 9,179 trades at +0.178R; after a win 3,926 at +0.087R. No flag by the pre-set rule (2+ losses). The one-loss dip is a finding only; a pause after one loss would be a new test, and the A347 note says pauses cut tested trades.
- **D3 samples:** every setup has 100+ trades (Order block strong 183, News drift 105 the thinnest). No setup is judged on too few.
- **D4 regimes (flags):** EMT M5 loses in every cell and over the last 12 months (727 trades, -0.069R, -$1,420). Wild gold hurts Donchian H1 (523 trades, -0.205R) and Pullback M15 (1,001, -0.057R); smaller dips: Donchian M30 normal (-0.041R), Donchian H1 normal (-0.007R), Donchian H4 wild (81, -0.018R), News drift wild (34, -0.032R). Every setup except EMT M5 is positive in up and in down trends. Last 12 months: News drift (11 trades, -0.59R), Order block strong (15, -0.15R) and MSNR H12 (24, -0.06R) are negative but too few to read.
- **D5 tail (on a $10K basis, D5b):** worst day -$188, worst 5 days -$412, CVaR 95% -$106 and 99% -$137 of days with a close, longest losing run 49 trades, no realised day at or below -$250. Bootstrapped years: median +$1,239, 5% worst -$1,268; in 79% of years the equity falls $800 or more from a peak at some point. That is a fall from a peak, not from the start balance that E8 counts, so it overstates the E8 breach chance; the firm tests (`research/all_tf_firms.py`) remain the judge. In compounding dollars (D5): worst day -$376 and 12 days below -$250, because later years trade a larger balance.
- **D6 costs:** one more spread costs $7,979 and a swap of $0.13 per oz a night $4,554 (1.14 nights a trade on average): profit $26,365 becomes $13,833, still positive. Per trade: -0.128R Pullback M5, -0.109R Pullback M15, about -0.05R the rest. Donchian H1 (+0.045R) ends near zero under both, the setup with the least margin, as A413 said.
- **D7 concentration:** no setup carries more than 21% of the profit (Williams 20.7%, Pullback M15 16.9%, Pullback M5 13.3%); EMT M5 is -5.1%. On 2,230 days with 2+ trades, 57% had every trade on the same side, so the book is often one bet on gold's direction; the 2% open-risk cap is what limits it.
- **D8:** 391 v1.7 trades from 1 Sep to 11 Dec 2026 saved as `research/validation/v17-replay-trades-2026-09-01.csv`. Refitted to $10K at the v1.7 weights and the 2x min-lot rule, 196 of them fit 0.01 lot, about 2.6 a trading day at +0.32R. The compounding replay's 5.2 trades a day are not what a $10K demo can take.
- **D9 (T0071) v1.7 without EMT M5:** 14,091 trades, +$27,998 (vs +$26,365), worst drawdown $4,813 (vs $4,492), worst day -$429 (vs -$376), last 12 months +$10,437 (vs +$10,443). Removing EMT gives a bit more money and deeper falls, because its open risk goes to other trades. Not a clear win, so no change is suggested.
- **Preset rails:** all 12 deployable and prop-firm presets pass (`tests/test_quant_mistakes_rails.py`).
- **Look-ahead:** Donchian H1/M30 signals do not change when later bars arrive (new test). Pullback M15/M5 still lack a truncation test.

### What changed in this PR (no bot change)
1. `research/demo_vs_replay.py` and `gold-demo-daily.yml`: the 22:00 IST demo check now compares the demo with the v1.7 replay (from 18 Dec, $10K refit at the v1.7 weights and 2x min-lot) instead of v1.4's. It was comparing v1.7's trades with the v1.4 replay since 18 Dec (mistake 12).
2. `tests/test_quant_mistakes_rails.py`: the 20-mistakes rails as a test on every deployable and prop-firm preset.
3. `tests/test_quant_mistakes_v17.py`: tests for the diagnostics and a no-look-ahead test for Donchian H1/M30.
4. `research/quant_mistakes_v17.py` + `quant-mistakes-replay.yml`: the diagnostics, re-runnable on any new version.

### Questions for Akhil (each needs his yes; nothing changed)
- Test "skip Donchian H1 and Pullback M15 entries when gold is wild" as a new pre-registered trial with a held-out period (the cells were found on all the data, so the same data cannot confirm them).
- Write a retirement rule for running setups (mistake 15), e.g. switch a setup off after N demo trades below its replay's lower band; EMT M5 would be its first case.

## 5. Re-check on v1.8 (22 Dec 2026, Akhil re-sent the screenshot)

Asked 22 Dec 2026 14:02 IST ("go through them add to whole kalpalabs"). The demo switched from v1.7 to v1.8 today on Akhil's "Switch to v1.8" (07:40 UTC). v1.8 = v1.7 with EMT M5 off (`inp_W_EMT=0.0` in `ea/phase5/presets/Demo_v18_noemt_10K.set`, A500); every other input is the same, so the rows in section 3 that rest on presets, gates and rails hold unchanged. No search, no new trial; the bot is unchanged.

What v1.8 changes in the 20 rows:
- **15 Sunk cost:** EMT M5 is the first running setup retired on the data (loss audit: 78.5% wins but +$6.46 a win vs -$32.74 a loss, profit factor 0.72, 0.50 at double costs; `research/validation/loss-audit-2026-12-19.md`). Still no written rule for the next one (question below stands).
- **17 Regime blindness:** the setup that lost in every volatility and trend cell (D4) is gone. Still open: wild gold hurts Donchian H1 (523 trades, -0.205R) and Pullback M15 (1,001, -0.057R).
- **19 All-in on one:** EMT's -5.1% share of profit is gone; the same-side share of multi-trade days (57%) was measured on v1.7 and is not re-run.
- **8 Ignoring costs:** v1.8 replay on a fixed $10K: +$14,504, profit factor 1.17, 1.11 at double costs, worst drawdown $2,987, 13,348 trades (v1.7: +$13,484, 1.15 / 1.08, $3,018); preset header, from the A500 replay. Swap is still not in the replay.
- **12 Confirmation bias:** the daily demo check moves to a v1.8 yardstick in PR 152 (open).
- **3 Look-ahead bias:** gap closed. New test `test_v17_v18_lower_signals_with_trend_have_no_look_ahead` builds all four stacking setups the way the replay does (H4 trend filter included, so Pullback M15/M5 too) and checks 40 cut points: entries and closed exits before each cut never change when later bars arrive. A planted one-H4-bar look-ahead in the pullback trend lookup makes it fail, so the test can see the bug it guards against.
- **Rails:** `tests/test_quant_mistakes_rails.py` already reads the v1.8 preset (13 presets, 15 passed on 22 Dec).

Still partly (unchanged from section 3): 2 (no pause after a loss, on purpose, A347), 5 (stacking can add to a loser; it paid in D1), 16 (ML gate has no out-of-sample score of its own), 20 (2% open-risk cap fits the $250 E8 day line only with the 1.25x slip allowance).

## Sources (read 19 Dec 2026)
- Reel 1: https://www.instagram.com/reel/Dg9wygZv3H7/ (logged out). Reel 2: Akhil's screenshot (Facebook, QuantFinance AI).
- MetaQuotes, Reverse Engineering of Strategy Using AI: https://www.metatrader5.com/en/terminal/help/practical_examples/strategy_reverse_engineering
- MetaQuotes, MCP and AI: https://www.metatrader5.com/en/terminal/help/mcp_and_ai
- MQL5 Market customer terms: https://www.mql5.com/en/market/terms/customer
- MetaQuotes, real and generated ticks: https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation
- MQL5 blog, "1 minute OHLC and real ticks on EURUSD M15: 14 EAs compared" (14 Dec 2026): https://www.mql5.com/en/blogs/post/784669
- In repo: `research/validation/live-match-2026-12-05.md` (demo swap), `00-hq/research/reel-repos-2026-12-17.md` (MT5 build 6380), `research/validation/ml-gate-ea-2026-12-09.md`, `research/reel-quant-checklist-2026-12-18.md`.
