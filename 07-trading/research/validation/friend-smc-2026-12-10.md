# A468 Friend's "A+ SMC/ICT + EMA 9/21" XAUUSD M15 EA (Akhil 10 Dec 19:11)

Research only, not investment advice. Files: `research/friend/APlus_SMC_EMA_M15.mq5` and `.pine` (the third upload is the same .mq5). The fourth upload is only a link to the Udyam registration print page; nothing to test.

## 0. What it does (read from the code)

M15. A swing low/high = 2-bar fractal. **Sweep**: a bar's low goes below the last swing low and closes back above it (arms a long; target level = last swing high). While armed (max 12 bars, cancelled if the sweep low is broken): note any bullish 3-bar FVG. **CHoCH**: a close above the target level, one shot. Take it only if M15 EMA9 > EMA21, H1 EMA9 > EMA21 (last closed H1 bar), an FVG appeared, and the new bar starts 13:00-19:00 UTC. Entry at market on the next bar, stop = lowest low since the sweep - 0.1 x ATR(14), target 5R, no time exit. One position, max 2 trades a day, 0.5% risk. Shorts mirror.
Its own header claims: 308 trades, 37.0% wins, +0.348R, PF 1.56, Jan 2021 - Oct 2026 (the Pine copy says 203 trades, +0.366R).

## 1. Rules (pushed before any result; trial 611; count was 610)

- The EA's OnTick logic transcribed line for line in `research/friend_smc.py` (MT5 EMA and SMA-ATR; UTC from server time via New York time).
- Our data and simulator: gold M1 2009-2026, spread $0.20, entry next minute's open after the M15 close, stop/target as the EA, gates as A408, one position, the EA's 2-trades-a-day cap.
- Pass (A401): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. Also reported: the friend's own window (Jan 2021 - Oct 2026) next to his claim.
- A pass earns the money test inside the v1.2 brain; a fail changes nothing.

## 2. Result (run 10 Dec 2026; rules pushed first in `6fab2e0`)

**Step 1 (alone): passes A401.** 379 trades 2009-2026 (0.4 a week), **18.7% wins, +0.117R a trade**; before 2018 +0.045, after +0.176, last two years +0.451, doubled spread +0.089. Buys +0.277R (200), sells -0.063R (179).
His own window (Jan 2021 - Oct 2026) on our data: 137 trades, 20.4% wins, +0.208R, PF 1.26; by year 2021 +0.20, 2022 +0.50, 2023 -1.00, 2024 +0.25, 2025 -0.01, 2026 +1.32. His header claims 308 trades, 37.0% wins, +0.348R, PF 1.56, 6/6 years positive: on our spot data with a $0.20 spread it trades half as often and wins about half as often.

**Step 2 (money test inside the v1.2 brain): fails on all five firms** (`research/friend_smc_money.py`, `reports/friend-smc-money-2026-12-10.json`):

| Firm | v1.2 brain | v1.2 + friend's EA |
|---|---|---|
| FTMO 1-Step | $1,284, 0 lost | $1,167, **37 lost** |
| FTMO 2-Step | $724, 0 | $800, 7 lost |
| The5ers High Stakes | $839, 0 | $869, 5 lost |
| The5ers Hyper Growth | $620, 12 | $565, 52 lost |
| E8 Pro | $228, 1 | $137, 29 lost |

Read: 1-in-5 winners at 5R with no time exit means long losing streaks and trades held for days on top of the brain's trades; prop-firm drawdown limits break. It stays out of the brain by the pre-set rule. Trials now 611.

## 3. Enhancement to fit our brain (Akhil 10 Dec 19:15: "enhance it ... according to ours ... add to our brain and ml"). Rules pushed before any result; trials 612-614 (count was 611)

The money test failed because the EA holds 5R trades for days with no time exit, on top of the brain's trades. Three enhancements, each one a rule our brain already uses (none picked by looking at his results by side or year):
- **F1 (trial 612):** his entry and stop unchanged, 5R target, plus a **24-hour time exit**, and it becomes a **lower-timeframe member** ("one lower-timeframe trade at a time" with H1/M30/M15/M5/EMT).
- **F2 (613):** F1 + **H4 trend agreement** (scalp_trend.h4_state equals the trade side at entry), as our own M15/M5 entries require.
- **F3 (614):** F2 at **half size** (weight 0.5).
- Test: added to the v1.2 brain, five firms, $10K at 0.30%, starts 2012-2023. Pass per firm: mean paid higher and no more lost accounts than v1.2. The variant passing on the most firms is the pick (ties: higher FTMO 1-Step mean paid); it goes into the EA, on only for the firms where it passed. No pass = not added.
- ML: the ML gate was trained on four members; 379 trades of a new member are too few to train or validate a gate for it honestly, so the friend's entries are not ML-gated. If it ships, its closed trades feed the ML's track-record inputs like every other strategy.

## 4. Enhancement results (run 10 Dec 2026; rules pushed first in `7944e61`)

Alone: F1 436 trades, 39.0% wins, +0.087R (last two years +0.204); F2/F3 233 trades, 38.2%, +0.047R. The 24 h exit doubles the win rate (many trades now close in profit before 5R).

Added to the v1.2 brain (mean paid, accounts lost; v1.2 first):

| Firm | v1.2 | F1 24 h exit + lower-TF member | F2 + H4 trend | F3 half size |
|---|---|---|---|---|
| FTMO 2-Step | $724, 0 | **$746, 0 pass** | $713, 0 | $733, 0 pass |
| The5ers High Stakes | $839, 0 | **$847, 0 pass** | $825, 0 | $832, 0 |
| FTMO 1-Step | $1,284, 0 | $1,239, 9 | $1,234, 0 | $1,270, 0 |
| The5ers Hyper Growth | $620, 12 | $580, 27 | $556, 27 | $594, 20 |
| E8 Pro | $228, 1 | $210, 8 | $153, 2 | $195, 0 |

- Pick by the rule: **F1**, on for FTMO 2-Step and The5ers High Stakes only. The gains are small (+3% and +1%): inside what luck alone could give after 614 trials. Off for FTMO 1-Step, Hyper Growth and E8, where it costs money or accounts.
- EA: `MIX_SMC` in CMixEngine.mqh (own code written from the rules; the friend's file is kept only as reference in research/friend/), input `inp_W_FriendSMC` (default 0), presets `Demo_v13_FTMO2Step_10K/100K`. Parity test `tests/test_ea_friend_smc.py`.
- Difference noted: the EA applies the 2-a-day cap and the one-at-a-time rule at signal time; the research applies the cap after simulating. Not ML-gated (see section 3).
