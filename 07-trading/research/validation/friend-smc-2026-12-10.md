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
