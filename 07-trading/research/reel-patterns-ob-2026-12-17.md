# Reel patterns and order-block strength as entry filters on the gold bot (17 Dec 2026)

Research only, not investment advice. Demo bot unchanged; nothing on the server, presets or EA touched.

Two reels from Akhil: (1) "14 candlestick patterns" (buy: hammer, bullish engulfing, double bottom, inverse head and shoulders, Wolfe wave, bullish flag, morning star; sell: shooting star, bearish engulfing, head and shoulders, triple top, descending triangle, evening star, bearish flag; headline "No pattern works alone"); (2) "Order block strength levels" (weak +, normal ++, strong +++ by the impulse leaving the zone).

Question: used as an optional **agree filter** (keep a bot trade only when a pattern / a strong order block points the same way), do they make the bot better? "No pattern works alone" is tested literally: the pattern is never traded alone here, only as confluence with a bot entry.

## 0. What was already done (read first)

- A462 (9 Dec, `ob-strength-2026-12-09.md`): the same order-block image, traded **alone** on H1 gold 2009-2026. Strong +0.211R (277 trades), normal +0.047R, weak -0.027R; strong failed only the last-two-years check (-0.037R, 39 trades). The strong tier is in the bot anyway as setup 30 "Order block strong".
- A454 (8 Dec, `candle-group-2026-12-08.md`): hammer / shooting star after 3 trend closes + confirmation, traded alone on H1 gold: -0.207R, fails.
- A456 (`three-candle-2026-12-09.md`): a PDL-sweep + order-block reel, fails (-0.055R).
- A249 (6 Dec, `reports/a249-*`): engulfing and harami/piercing on daily NSE ETFs, alone: fail. Not gold, not a filter.

None of these tested a pattern **as a filter on the bot's own entries**. That is the new part.

## 1. Rules (written before any result; trials.csv T0040-T0044, study count was 618)

**Bot trades** (the repo's own trade lists in `research/validation`, same setups and files as `research/brain_all.py`; costs as in each list, spread $0.20):
- **B1 "v1.5 core" (judged):** 12h buy, Donchian H4, Williams breakout, Volume profile H1, Order block strong. These five run in v1.5 with no brain block, so these are exactly v1.5's trades for those setups.
- **B2 (reported, not judged):** all 11 v1.5 members with no gates (B1 + News drift + EMT M5 + Donchian H1/M30 + pullback M15/M5). v1.5's brain gate (News drift, EMT) and the A443 tree gate (lower-timeframe members) need price inputs to rebuild.

**Agree rule:** keep a bot trade when a same-direction pattern event finished at a time in [entry - W, entry] (no look-ahead). W = 4 hours is judged; 1 h and 24 h are reported only (24 h is the judged window for chart patterns, which form over days).

**Filters**
- T0040 F1: hammer / shooting star + confirmation, H1 (events = the A454 saved trade list, event time = its entry).
- T0041 F2: strong order-block retest, H1 (events = the A462 saved list, event time = the touch entry). Applied to B1 without setup 30 itself (it would match itself).
- T0042 (needs 1-minute prices): candlestick families on H1 bars, 3 configs: hammer / shooting star (no confirmation; 3 lower closes before, A454 shape), engulfing (body engulfs the previous opposite body, previous close below / above SMA 20), morning / evening star (big body >= 0.6 ATR, small middle body <= 0.3 of it, third bar closes past the first body's midpoint).
- T0043 (needs prices): chart patterns on H1 pivots (3 bars each side, used only once confirmed), 4 configs: double bottom / triple top (lows / highs within 0.5 ATR, break of the middle pivot), inverse head and shoulders / head and shoulders (head beyond both shoulders by >= 0.5 ATR, shoulders within 1 ATR, neckline break), bull / bear flag (pole >= 3 ATR in <= 8 bars, 5-20 bar flag holding <= 50% of the pole, break of the flag), descending triangle (sell only: two lows within 0.3 ATR, two falling highs, close below support). **Wolfe wave: not tested**: the repo has no sound rule for it and a five-point fit has too many free choices to pre-register honestly.
- T0044 (needs prices): order-block tiers as a filter: keep a bot trade when it enters while price is inside a live same-side zone of that tier (A462 grading: strong >= 2 ATR move in 3 bars, all closing with the move; normal 1-2 ATR; weak the rest), zone alive for 48 H1 bars after it forms and until an H1 close beyond its far side. 3 configs (weak / normal / strong).

**Scores:** trades, win rate, profit factor, average R, net $ at $10K and 0.30% risk ($30 a 1R, no lot rounding, same as `brain_all.py`), max drawdown $, average R before / after 1 Jan 2018 and since 5 Dec 2024 (last two years), doubled spread (each trade pays $0.20 more against its stop distance).

**Verdict per filter (judged on B1, W as above):**
- **helps** = at least 200 kept trades; average R above zero before 2018, after 2018, last two years and at doubled spread (A401); at least +0.05R a trade over B1; and better than 95% of random B1 subsets of the same size (2,000 draws).
- **not enough trades** = under 200 kept trades (numbers still shown).
- **hurts** = average R a trade below B1's.
- otherwise **no clear gain**.
A "helps" earns the A442 money test on the firm rule sets; anything else changes nothing.

Script: `research/reel_patterns_ob.py` (saved-list mode runs on the repo files; price mode needs `/tmp/oanda_m1.parquet` from the quick-wins workflow's download step).

## 2. Result (run 17 Dec 2026; rules committed first in `c600b44` on branch research/reel-patterns-ob)

**Neither reel helps the bot. Both are too rare to pass, and the strong order block makes the bot's trades worse, not better.**

Saved-list mode (T0040, T0041). Bot trades from the repo lists, 2009-03 to 2026-12-04. Doubled spread is approximated (r minus $0.20 / stop distance; for setup 30 it gives +0.151 against the simulator's +0.141).

| Set | Trades | Win | PF | Avg R | $10K net | Max DD | Before 2018 | After 2018 | Last 2 yrs | Doubled spread | Beats random | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 v1.5 core (baseline) | 4,806 | 46.4% | 1.22 | +0.109 | +15,785 | 1,109 | +0.115 | +0.105 | +0.149 (559) | +0.084 | | |
| T0040 hammer/star agrees, 4 h (judged) | 17 | 29.4% | 1.31 | +0.222 | +113 | 270 | +0.122 | +0.365 | 2 trades | +0.196 | 66% | not enough trades |
| hammer/star agrees, 24 h (info) | 148 | 43.9% | 1.21 | +0.113 | +501 | 509 | +0.238 | -0.042 | +0.249 (16) | +0.088 | 53% | not enough trades |
| B1 without setup 30 (baseline for OB) | 4,529 | 46.6% | 1.21 | +0.103 | +14,029 | 1,106 | +0.107 | +0.100 | +0.163 (520) | +0.080 | | |
| T0041 strong OB agrees, 4 h (judged) | 6 | 33.3% | 0.29 | -0.474 | -85 | 74 | -0.460 | -0.488 | 3 trades | -0.482 | 14% | not enough trades, lower R |
| strong OB agrees, 24 h (info) | 77 | 39.0% | 0.87 | -0.076 | -177 | 416 | -0.272 | +0.104 | -0.023 (12) | -0.095 | 13% | not enough trades, lower R |
| hammer/star or strong OB, 24 h (info) | 218 | 42.7% | 1.13 | +0.068 | +443 | 311 | +0.098 | +0.033 | +0.175 (27) | +0.046 | 36% | lower R |

On B2 (all 11 members, no gates; info only) the 24 h hammer/star filter keeps 456 trades at -0.143R a trade (B2 baseline +0.069R) and the 24 h strong-OB filter 467 at +0.085R: no gain either.

Read:
- **"No pattern works alone" holds, and here the pattern does not help as a partner either.** A filter has to keep enough trades to mean anything: 337 hammer/star events and 277 strong-OB retests in 17 years leave 6 to 148 bot trades, against 4,806. The few kept trades are no better than random picks of the same size (13-66%, the bar is 95%).
- **Strong order blocks point the wrong way as a filter.** Bot trades that line up with a recent strong-OB retest average -0.47R (4 h) and -0.08R (24 h), against +0.10R for the rest. The OB strength stays useful as its own setup (setup 30, A462), not as a gate on the others.
- Info only, not a rule: bot trades taken against a fresh hammer/star (opposite direction, 4 h) made +0.49R on 36 trades. That fits A454 (the confirmed hammer itself loses), but 36 trades found after looking is not evidence; it would need its own pre-registered test.
- Nothing passed, so no money test on the firm rule sets. **Bot unchanged.**

**Not run in this session (T0042 engulfing, morning/evening star, hammer/star from bars; T0043 double bottom/triple top, H&S, flags, descending triangle; T0044 OB weak/normal/strong zones):** they need the OANDA 1-minute prices, and this session's network does not reach the price hosts. The code and its tests are in `research/reel_patterns_ob.py`; `python3 research/reel_patterns_ob.py /tmp/oanda_m1.parquet` after the quick-wins workflow's download step fills `price_mode` in the report. They stay pre-registered; the rules above do not change. Wolfe wave: not tested (no sound rule).

Files: `reports/reel-patterns-ob-2026-12-17.json`, `research/reel_patterns_ob.py`, `tests/test_reel_patterns_ob.py`. Trials T0040-T0041 run (study count 620), T0042-T0044 pre-registered, not yet run.
