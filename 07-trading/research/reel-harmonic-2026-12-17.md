# Reel "GPT-6.3 Astra vs Claude Fable 5.2" (SpikeCharting) and harmonic patterns as a gold bot filter (17 Dec 2026)

Research only, not investment advice. Demo bot unchanged; nothing on the server, presets or EA touched.

## 0. What the reel shows (watched frame by frame, 17 Dec 2026)

Account: spikecharting ("SpikeCharting | AI Trading Platform"), posted 14 Dec 2026, about 12 seconds, 3,062 likes.
Caption: "Who will dominate trading? Astra 6.3 vs. Claude Fable 5.2. Comment your winner."
Frames: two copies of the SpikeCharting chart app side by side (BTC, 15-minute candles). Both get the same Spanish
prompt in its assistant "Aura": "Analiza este mercado y traza la mejor oportunidad" (analyse this market and draw the best
trade). A race clock runs (00:02.93, 00:09.13). The GPT side ticks off 11 drawing tools; the Claude side is still on
"Estructura, Soporte" at 9 s. Last frame: the GPT chart with a trophy, showing an X-A-B-C-D harmonic, Fibonacci levels
(0, 0.236, 0.382, 0.5, 0.786, 1), FVG, BOS, CHoCH, HH/LH labels, POC, "Entrada 46.868", "SL 46.560", "TP 47.667", "2,6R".

| # | Shown in the reel (frame) | Free? | Already in Kalpa Labs? | Verdict |
|---|---|---|---|---|
| 1 | SpikeCharting app + Aura assistant (all frames) | Free plan US$0 (Aura 12 analyses per 5 h); PRO US$14.99, ULTRA US$29.99, MAX US$55, PREMIUM US$110 a month (spikecharting.com/planes, fetched 17 Dec 2026) | No | Skip. A chart app, not code we can add; the strong models are paid plans. Selling AI trade calls to others is ruled out for b7 (SEBI, CLAUDE.md rule 4). |
| 2 | "GPT-6.3 Astra" and "Claude Fable 5.2" (labels, caption) | Paid frontier models | No | Skip. Kalpa agents stay on free OpenRouter / Groq / Gemini models. A 12-second race on one chart is an ad, not a test. |
| 3 | Estructura, HH/LH labels (market structure, swings) | Free | Yes: `src/smc.py` swings | Done before |
| 4 | CHoCH, BOS | Free | Yes: friend SMC EA (`validation/friend-smc-2026-12-10.md`: passes alone, fails the money test) | Done before |
| 5 | Liquidez (liquidity) | Free | Yes: `src/quant_brain.py`, PDL-sweep reel A456 (fails) | Done before |
| 6 | Order Block | Free | Yes: setup 30 "Order block strong" (A462) | In the bot |
| 7 | FVG | Free | Yes: `validation/valid-fvg-2026-12-10.md` (fails, -0.017R) | Done before |
| 8 | Fibonacci | Free | Yes: `src/smc.py`, STRATEGY.md | Done before |
| 9 | Oferta / Demanda (supply and demand zones) | Free | Same zones as order blocks (A462 demand/supply zones) | Done before |
| 10 | Armónico (harmonic X-A-B-C-D, last frame) | Free (rules are public; reference code djoffrey/HarmonicPatterns, MIT, 142 stars, last push 26 Jun 2026) | **No: never tested on gold** | **New: tested below (T0045)** |
| 11 | Heatmap (liquidity heatmap) | Needs an order-book depth feed | No | Skip. Spot gold on MT5 has tick volume only, no depth (same reason as `order-block-terminal-2026-12-10.md`). |
| 12 | Order Flow | Needs real traded volume | Partly: `research/order_flow_gate.py` (A-order-flow, 7 Dec) | Done before, as far as tick data allows |
| 13 | POC (volume profile) | Free | Yes: setup "Volume profile H1" (A450/A451) | In the bot |
| 14 | Entrada / SL / TP with R (2.6R) | Free | Yes: every bot trade has entry, stop, target and R | In the bot |
| 15 | Kronos (on SpikeCharting's plan page, not in the reel) | Free, open model | Yes: `vendor/kronos`, `research/kronos-2026-11-13.md`, Brier check | Done before |

Library cross-check for rows 3-8: joshyattridge/smart-money-concepts (PyPI `smartmoneyconcepts` 0.0.27, MIT, 2,347 stars,
last push 3 Apr 2026) has fvg, swing_highs_lows, bos_choch, ob, liquidity, retracements. Its swing points need
`swing_length` future candles, so used live they look ahead; our own `src/smc.py` and the A462 zones already cover the
same ideas without that problem. Not added.

So 13 of the 15 items are either already in the bot or already tested; the 2 left are paid or need data gold does not
have. The one new idea is the harmonic pattern.

## 1. Rules (written before any result; trials.csv T0045, study count was 620)

Same frame as `reel-patterns-ob-2026-12-17.md` (T0040-T0044): the pattern never trades alone; it is an **agree filter**
that keeps a bot trade only when a same-direction harmonic finished just before the bot's entry.

**Bot trades:** B1 "v1.5 core" (12h buy, Donchian H4, Williams breakout, Volume profile H1, Order block strong), the
repo's own trade lists, exactly as T0040-T0044 (`reel_patterns_ob.bot_trades`).

**Bars and pivots:** H1 bars from OANDA 1-minute gold 2009-2026 on the broker clock (`live_gates.load`), ATR 14.
Pivots as T0043: a bar whose high (low) beats the 3 bars on each side; a pivot at bar j is known only at the close of
bar j + 3. Pivots are merged in time order into a zigzag; two pivots of the same kind in a row keep the more extreme one.

**Pattern:** five zigzag points in a row X, A, B, C, D. Bullish (buy): X low, A high, B low, C high, D low. Bearish
(sell): the mirror. With XA = |A - X|, AB = |A - B|, BC = |C - B|, CD = |C - D|, AD = |A - D|:
b = AB / XA, c = BC / AB, d1 = CD / BC, d2 = AD / XA. All four patterns need c in [0.382, 0.886].

| Pattern | b | d1 (CD / BC) | d2 (AD / XA) |
|---|---|---|---|
| Gartley | 0.588-0.648 | 1.272-1.618 | 0.756-0.816 |
| Bat | 0.382-0.500 | 1.618-2.618 | 0.856-0.916 |
| Butterfly | 0.756-0.816 | 1.618-2.240 | 1.270-1.618 |
| Crab | 0.382-0.618 | 2.240-3.618 | 1.588-1.648 |

(Carney's ratios; single target ratios get +/- 0.03.) Also: XA at least 2 ATR (ATR at D), and X to D within 120 H1 bars.
**Event time** = close of bar D + 3 (when D is a confirmed pivot), direction +1 for bullish, -1 for bearish.

**Agree rule:** keep a bot trade when a same-direction harmonic event finished in [entry - W, entry] (no look-ahead).
**W = 24 hours is judged** (as T0043 for chart patterns); 4 h and 1 h are reported only.

**Configs (5):** the judged one is "any harmonic" (all four patterns pooled); Gartley, Bat, Butterfly and Crab alone are
reported, not judged.

**Verdict (judged on B1, any harmonic, 24 h), same bar as T0040-T0044:**
- **helps** = at least 200 kept trades; average R above zero before 2018, after 2018, last two years and at doubled spread
  (A401); at least +0.05R a trade over B1; and better than 95% of random B1 subsets of the same size (2,000 draws).
- **not enough trades** = under 200 kept trades. **hurts** = average R a trade below B1's. Otherwise **no clear gain**.

A "helps" earns the A442 money test on the firm rule sets; anything else changes nothing.

Script: `research/reel_harmonic.py` (needs `/tmp/oanda_m1.parquet`); in GitHub's cloud: workflow
`.github/workflows/reel-harmonic-replay.yml` (read-only research, no secrets, no server, no orders).

## 2. Result (run 17 Dec 2026 in GitHub's cloud, workflow run 50104231340; rules committed first in `675b363`)

**Harmonic patterns do not help the gold bot. They are far too rare on H1 gold, and the few bot trades that line up with
one do worse, not better.**

OANDA gold 1-minute prices 2009-01-01 to 2026-12-11 (6,269,640 minutes, 108,881 H1 bars). B1 baseline as T0040:
4,806 trades, +0.109R a trade, +$15,785 at $10K / 0.30%.

| Set (B1 kept within the window) | Events | Kept | Win | PF | Avg R | $10K net | Before 2018 | After 2018 | Doubled spread | Beats random | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Any harmonic, 24 h (judged)** | 32 (13 buys) | 20 | 35.0% | 0.56 | -0.284 | -170 | -0.871 | +0.107 | -0.312 | 9% | not enough trades, lower R |
| Any harmonic, 4 h (info) | 32 | 4 | 50.0% | 1.19 | +0.095 | +11 | -1.000 | +0.460 | +0.068 | 54% | not enough trades, lower R |
| Any harmonic, 1 h (info) | 32 | 2 | 50.0% | 1.54 | +0.269 | +16 | -1.000 | +1.539 | +0.249 | 59% | not enough trades |
| Gartley, 24 h (info) | 15 | 7 | 28.6% | 0.74 | -0.187 | -39 | -1.000 | +0.423 | -0.210 | 29% | not enough trades, lower R |
| Bat, 24 h (info) | 7 | 6 | 33.3% | 0.37 | -0.419 | -75 | -1.000 | +0.163 | -0.454 | 17% | not enough trades, lower R |
| Butterfly, 24 h (info) | 10 | 7 | 42.9% | 0.53 | -0.266 | -56 | -0.482 | -0.180 | -0.292 | 23% | not enough trades, lower R |
| Crab, 24 h (info) | 0 | 0 | | | | | | | | | none found |

Read:
- With Carney's ratios and confirmed H1 pivots there were only 32 complete harmonics in 17 years of gold (about two a
  year). A filter that keeps 20 of 4,806 bot trades cannot change the bot, whatever its score.
- The 20 kept trades (14 Williams breakout, 5 Volume profile, 1 12h buy) average -0.28R against +0.11R for all bot
  trades, and do worse than 91% of random picks of the same size.
- The reel's drawing is on a 15-minute bitcoin chart and is hand-picked for an ad; one chart shows nothing about how
  often the pattern works.
- Nothing passed, so no money test on the firm rule sets. **Bot unchanged.** Trials T0045 run (5 configs; study count 625).

Files: `reports/reel-harmonic-2026-12-17.json`, `research/reel_harmonic.py`, `tests/test_reel_harmonic.py`,
`.github/workflows/reel-harmonic-replay.yml`.
