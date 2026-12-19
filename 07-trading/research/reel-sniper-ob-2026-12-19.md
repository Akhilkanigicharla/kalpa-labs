# A503 The same "3-step sniper entry" with a 5M order block instead of a 5M gap (19 Dec 2026)

Research only, not investment advice. Demo bot, server, presets and EA unchanged.

Akhil, 19 Dec 2026 01:44 IST, shared a second Facebook reel of the same recipe (standing rule: go through reels frame by
frame, pull out every tool, check it, add what is useful).

## 0. What the reel shows

Reel by the page Xauusd.gang (public, about 4K reactions, 5 comments, 194 shares when opened on 18 Dec 2026 20:15 UTC in
the cloud browser without a login; a login pop-up covered part of one loop, so the page was reloaded and the rest
watched). Frames seen, every ~3 s over a full loop:

| Frame | On screen |
|---|---|
| Title | "Multi-timeframe blueprint: 3-step sniper entry", columns 1H "Sweep", 15M "Confirm", 5M "OB -> TP"; footer "1H sweep -> 15M confirm -> 5M OB entry" |
| Step 01 (1H) | "PREV HIGH" / "PREV LOW" of the previous 1H candle; the next candle's wick goes under PREV LOW ("Liquidity grab"), body "Closed inside", "Setup ready" |
| Step 02 (15M) | "15M liquidity sweep" under the last 15M low, "Closed inside", "1H target" line above, "Direction confirmed" |
| Step 03 (5M) | a box on the last red 5M candle before the up move (the order block), price comes back to its top: "Buy entry", "SL" just under the box, "Main target (1H high)", box labelled "1:4 R:R" |
| Recap | "1H liquidity sweep and close inside, mark the unswept high/low as final target; 15M repeat sweep confirmation; 5M clean order block entry, set generous R:R straight to main target" |
| End | "Follow for more @XAUUSD.gang" |

Caption: the same three steps ("5M: clean, solid order block + entry = sniper entry with big risk-to-reward"; "No 1H sweep,
no trade"), hashtags #sniperentry #liquiditysweep #orderblock #ict #daytrading. No links.

**No tool, repo, app, indicator or model is shown or named.** It is the same recipe as the NiccoFx reel tested in A502
(`reel-sniper-2026-12-19.md`, PR 124: fails, -0.063R on 1,926 trades), with one change: step 3 enters on a **5M order
block** with the stop **under the order block**, where A502 entered on a 5M fair value gap with the stop under the 1H
sweep. That one change is what is tested here. Earlier order-block work: A462 strong order block alone on H1 (+0.211R,
failed the last two years; it is bot setup 30), T0041 strong OB as a filter (hurts), A456 PDL sweep + OB (-0.055R).

## 1. Rules (written before any result; trials.csv T0062-T0064)

Same data, simulator, bars, steps 1 and 2, one-trade-at-a-time and 24 h time exit as A502 section 1 (code reused from
`research/reel_sniper.py`). Simulator minimum stop $1.50 (`new_families.MIN_RISK`): a setup with a smaller stop is
skipped before it can block later setups.

**Step 3, buy (mirror for sell):** within 2 hours after the 15M confirmation bar closes, the first M5 bar k whose bar
k-1 is a down bar (close below open) and whose close is above bar k-1's high (the move that leaves the block). Bar k-1
must start at or after the 15M confirmation bar starts (so the down candle at the 15M sweep counts). Order block = bar
k-1: top = its high, bottom = its low. Cancelled if any M5 bar trades under L (the 1H sweep low) or reaches T (the
previous 1H high) first.

**Entry:** a buy limit at the block top: the first minute within 2 hours after bar k closes (and not before the 15M
bar closes) that trades down to it; entry at the next minute's open. Cancelled if a minute trades under the stop side
(block bottom; for T0063 the 1H sweep low) or reaches T first; in the same minute the stop side counts first.

**Trials:**
- T0062 (judged): stop = block bottom - $0.10 (the reel's picture), target T.
- T0063 (info): same entries, stop = 1H sweep low - $0.10 (A502's stop), target T.
- T0064 (info): T0062, only trades whose target is at least 3R away (the reel draws 1:4).

**Pass (A401):** at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at
doubled spread. A pass earns the A502 money test (v1.6 replay with the trades as one more member, weight 1.0: more
dollars and drawdown at most 10% higher). A fail changes nothing.

Code: `research/reel_sniper_ob.py`, tests `tests/test_reel_sniper_ob.py`, run by `.github/workflows/reel-sniper-ob-replay.yml`
on the research branch.

## 2. Result (run 18 Dec 2026 UTC, workflow run 50380446670; rules pushed first in `e4f66c7`)

**Fails: 615 trades (0.7 a week), 29.1% wins, -0.061R a trade** (before 2018 -0.215, after 2018 -0.001, last two
years +0.009, doubled spread -0.122). Buys -0.009R on 352, sells -0.130R on 263. Swapping the 5M gap for the 5M order
block does not rescue the recipe: A502's gap version was -0.063R.

| Trial | Trades | Wins | Avg R | Before / after 2018 | Last 2 years | Doubled spread | Verdict |
|---|---|---|---|---|---|---|---|
| T0062 OB, stop under the block (judged) | 615 | 29.1% | -0.061 | -0.215 / -0.001 | +0.009 | -0.122 | fails A401 |
| T0063 OB, stop under the 1H sweep (info) | 2,280 | 49.4% | -0.068 | -0.085 / -0.051 | -0.069 | -0.130 | fails |
| T0064 OB, only 3R or more (info) | 383 | 17.2% | -0.141 | -0.332 / -0.089 | -0.127 | -0.195 | fails |

What it means:
- The tight stop under the block gives the reel's big ratios, but price comes back through the block far more often:
  29% wins do not pay for them. With the wider A502 stop the win rate is 49% and it still loses (-0.068R).
- The "1:4" trades the reel draws are the worst group: -0.141R, 17% wins.
- 840 setups passed the rules (stops under the $1.50 minimum were already dropped, as pre-registered); the simulator
  took 615 of them, the rest fell in closed-gate times (news, rollover, weekend) or overlapped an open trade.
- Money test (info only, step 1 failed, so it cannot count): v1.6 alone $21,926 (max drawdown $8,178); v1.6 plus these
  trades $23,813 (max drawdown $8,246). The reel trades themselves made only $314 of that; the rest is other members
  shifting (M15 +$2,559 because day-loss stops fell on different days), it is worse in 8 of 11 years and all of the gain
  sits in 2024 and 2026. That is path noise, not an edge, which is why the A401 step comes first.

Nothing changes in the bot. Trade list: `research/validation/reel-sniper-ob-trades-2009-2026.csv`; report:
`reports/reel-sniper-ob-2026-12-19.json`.
