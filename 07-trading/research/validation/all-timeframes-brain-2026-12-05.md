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
