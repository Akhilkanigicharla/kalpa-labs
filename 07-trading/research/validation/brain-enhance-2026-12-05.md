# A421: three enhancements to the all-timeframes brain (rules written before any result)

Akhil, 5 Dec 2026: "Do enhancement to brain". Research only, not investment advice.

## 0. Rules (pushed before the code is run)

**Reading of the request (assumption, logged):** the brain to enhance is the all-timeframes brain (A420). Its weakness is measured: it earns the most (+21.8R a year) but its worst drop is 81.9R and it fails 76 of 186 E8 replays. So "enhancement" here means: keep the extra profit of the lower timeframes, cut the drop, pass E8 as often as the session brain. Other reading (more new strategies) is not taken: 430 trials say the edge on small charts is thin and adding rules has not helped.

**Three known techniques, each fixed in advance (no tuning):**

1. **Earned size (Kelly 1956, Thorp):** a rule is sized by its own past record, mean R divided by the variance of R. Each 1 January, for each lower-timeframe member (H1, M30, M15, M5), using only its trades closed before that date: weight = min(1, its mean/variance divided by the 12h member's mean/variance). Weight 0 until both it and the 12h member have 100 closed trades, and 0 in any year its past mean is not above zero. The session-brain members (12h, H4, news) stay at weight 1.
2. **Trend-strength gate (Wilder 1978):** the lower-timeframe members are all trend bets, so they may enter only when the last completed daily bar has ADX(14) above 25, Wilder's own threshold for "trending". Session-brain members are not gated.
3. **Cushion sizing (CPPI, Black and Perold 1987; Grossman and Zhou 1993):** in the account, risk per trade = set risk x (balance - loss limit) / (start balance - loss limit), never above the set risk. On E8 $10K: x (balance - 9,200) / 800. The closer the account is to the limit, the smaller every trade.

**Trials:** all seven combinations of the three (1, 2, 3, 1+2, 1+3, 2+3, 1+2+3) = trials 431 to 437. Nothing else is tried in this item.

**Data and method:** the A420 trade list (`all-timeframes-brain-trades-2009-2026.csv`, R rounded to 3 places, so totals can differ from A420 by 0.1R), daily bars from the same M1 file in server time, the same E8 Pro $10K replay from the same 186 monthly starts, at 0.50% and 0.30% risk.

**Pass rule (the more-money rule, unchanged since A406):** a combination wins only if it has more risk-weighted R a year than the session brain (+13.2R) AND no fewer E8 passes at 0.50% than the session brain (185 of 186). If several win, the pick is the one with the most R a year. For technique 3 alone the session brain is also replayed with cushion sizing, so the comparison is like for like.

**What ships:**
- A winner: its rules go into the EA (off by default), compile must be green, and `E8_Pro_10K_brain.set` moves to it, still log-only (`inp_DryRun=true`).
- No winner: the E8 preset does not move. The combination with the most E8 passes at 0.50% replaces the weights/switches in `Demo_AllTF_10K.set` only if it beats the A420 brain on both E8 passes and worst drop; the report says plainly that the rule was not met.
- Either way every number is reported, including the ones that got worse.

**Known limits, stated now:** all members were found on this data; technique 1 is walk-forward (no future data) but 2 and 3 are single fixed settings judged on the same history; the replay has no floating loss; a $10K account cannot place very small weights (0.01 lot minimum), so technique 1 will skip trades there that a larger account would take.
