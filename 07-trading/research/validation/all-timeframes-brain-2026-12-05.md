# A420: the all-timeframes brain: 12h, H4, H1, M30, M15, M5 and news in one bot

Akhil, 5 Dec 2026: "Why only 12hrs session what about lower time frame ... build the final brain where it takes trades in all the time frames".

Why the bot so far trades only 12h, H4 and news: each lower-timeframe rule that is profitable (A413, A414) is the same trend bet as H4, and adding them made the E8 replay worse at the sizes tried (A406, A413, A414). That was a result, and the decision to leave them out was mine. Akhil's instruction is to include them; this item builds that brain and measures what it costs.

## 0. Rules, written before any result (trial 430)

**Members: the best rule found today on each timeframe**
| Timeframe | Rule | Result alone | Risk weight |
|---|---|---|---|
| 12h | MSNR fresh_v buy, all sessions | +0.146R | 1 |
| H4 | Donchian 20/10, Asia + London entries | +0.326R | 1 |
| H1 | Donchian 20/10 with the H4 trend, Asia + London | +0.064R | 0.5 |
| M30 | Donchian 20/10 with the H4 trend, Asia + London | +0.036R | 0.35 |
| M15 | pullback entry with the H4 trend, exit when the H4 trend ends | +0.112R (12% wins) | 0.25 |
| M5 | same on M5 | +0.093R (9% wins; failed at doubled spread) | 0.125 |
| New York | news drift | +0.144R | 1 |

**Why these weights**: on a $10,000 account the smallest trade is 0.01 lot. With 2026 stop sizes (H1 about $39, M30 $25, M15 $16, M5 $9) these are about the smallest weights at which the EA can still place each timeframe's trades at 0.50% base risk; below them the trades are simply skipped. They are not tuned on the result.

**Test**: E8 Pro $10K replay with risk weights (A414), 186 monthly starts, at 0.50% and 0.30% base risk, next to brain v3 and the session brain (A419). Reported: trades a year by timeframe, R a year, worst drop, pass / fail, time to pass.

**What is built whatever the result**: the missing rules go into the EA (off by default), compiled and tested, with a demo preset `Demo_AllTF_10K.set`. **The E8 preset** follows the more-money rule as before: it moves to the all-timeframes brain only if that brain makes more R a year than the session brain and passes no fewer than its 185 of 186 at 0.50%; otherwise the E8 preset stays on the session brain and the report says what the extra timeframes cost.

Research only, not investment advice.

## 1. Results (run 5 Dec 2026; section 0 pushed first in `8c05e71`)

**Short answer: the all-timeframes brain is built, is in the EA and compiles. It trades about ten times a week across 12h, H4, H1, M30, M15, M5 and news, and on paper it earns the most of any brain today: +21.8R a year against +13.2R for the session brain, and +49.0R in 2026. It also has the deepest drop (81.9R against 16.6R), and on E8 rules it is close to a coin flip: 110 of 186 challenges passed and 76 failed at 0.50% risk. So there are now two bots for two jobs: the session brain for an E8 account, the all-timeframes brain for an account with no fixed loss limit.**

### 1a. Members

| Timeframe | Trades | A year | Avg R | Risk weight | Share of 2025–26 trades a $10K account can place at 0.50% |
|---|---|---|---|---|---|
| 12h | 598 | 34 | +0.146 | 1.0 | 79% |
| H4 | 316 | 18 | +0.326 | 1.0 | 68% |
| H1 | 966 | 55 | +0.064 | 0.5 | 70% |
| M30 | 1,835 | 104 | +0.036 | 0.35 | 81% |
| M15 | 2,289 | 129 | +0.112 | 0.25 | 84% |
| M5 | 3,163 | 179 | +0.093 | 0.125 | 72% |
| news | 326 | 18 | +0.144 | 1.0 | 100% |

A trade is skipped when even 0.01 lot would risk more than 1.5 times its budget; that is the last column. On a larger account every timeframe trades in full.

### 1b. The three brains, March 2009–4 Dec 2026 (risk-weighted); E8 Pro $10K replay from 186 monthly starts (pass / fail)

| Brain | Trades a year | R a year | Worst drop | Years up | 2026 | E8 at 0.50% | Median pass | E8 at 0.30% | Median pass |
|---|---|---|---|---|---|---|---|---|---|
| Brain v3 (12h + H4) | 76 | +10.8R | 26.9R | 15 of 18 | +8.0R | 179 / 5 | 1.6 y | 175 / 0 | 2.8 y |
| Session brain (in the E8 preset) | 69 | +13.2R | 16.6R | 15 of 18 | -0.8R | 185 / 0 | 1.0 y | 181 / 0 | 1.9 y |
| **All-timeframes brain** | 531 | +21.8R | 81.9R | 16 of 18 | +49.0R | 110 / 76 | 0.3 y | 133 / 49 | 0.8 y |

- More-money rule against the session brain (more R a year and no fewer than 185 passes): **not met** on the second part. The E8 preset stays on the session brain.
- Why it fails E8 while earning more: every added timeframe is the same trend bet. In a trending year (2025, 2026) they all win together; in a sideways stretch they all lose together, and 82R of drawdown at these weights is far more than an 8% loss limit allows. When it does pass, it passes fast (median 4 months).

### 1c. What was built
- `CMixEngine.mqh`: `H4State()` (the H4 trend state, replayed from the loaded bars), Donchian on H1 and M30 that trade only with it, `MIX_PULL` on M15 and M5 (Bollinger pullback with the H4 trend; stop 2 x ATR(20); closed when the H4 trend ends), one shared `SendMarket()` behind the sizing, risk-room, order and dry-run checks. Four new weight inputs, all 0 by default: no older preset changes.
- Tests: the MQL5 state machine and pullback signal, transcribed line for line, give the same state at every H4 bar and the same entries and stops as the tested Python rules on random data (`tests/test_all_tf_brain.py`).
- `presets/Demo_AllTF_10K.set`: the session brain's demo preset plus H1 0.5, M30 0.35, M15 0.25, M5 0.125. Demo only; its header says it is not for a prop challenge.

### 1d. Limits
- 430 trials to date; every member was found and sized on this data. The M15 and M5 entries win about 1 trade in 8 and 1 in 11 and depend on a few very large winners (A414), so a short demo run will almost certainly show them losing.
- Not in the replay: floating loss, the Friday rule (M15/M5 trades are held for days), the EA's 2% open-risk cap, which will refuse some orders when many trades are open at once.
- `H4State()` is rebuilt from the last 3,000 H4 bars each time it is asked; on a terminal with less H4 history it starts from "no trend" and can differ until the next breakout.

Run again: `cd 07-trading && python3 research/all_tf_brain.py /tmp/gold_m1_stitched_srv.parquet` (about 6 minutes). Every trade: `all-timeframes-brain-trades-2009-2026.csv`. Research only, not investment advice.
