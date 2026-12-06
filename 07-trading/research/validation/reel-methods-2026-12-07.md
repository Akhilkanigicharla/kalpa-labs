# A437: methods from Akhil's reels, 7 Dec 2026 (rules written before any result)

Akhil sent 8 reel screenshots (00:31-00:50 IST) and asked for one final real-money bot using every best method. Research only, not investment advice.

## 0. What the reels show, and what can be tested

1. **Bir Strategy, "15min CRT + 1min MSS + 1min OB + ENTRY"** (XAU/USD): a 15-minute candle range, wait for a 1-minute market structure shift, then an order-block retest, target the other side of the CRT range. **Testable** (rules below).
2. **Tactical Data Desk, "Footprint #7 Seller exhaustion"**: footprint bars (traded volume at bid and ask per price). **Not testable on spot gold**: there is no traded volume or aggressor side for spot XAU/USD (A436). It would need COMEX futures data.
3. **Order Flow Trading, "Market profile 4 shapes" (D, P, b, thin) and "context matters"**: profile shapes from volume at price. Spot gold has no traded volume, but the classic Market Profile uses *time* at price (TPO), which M1 data does give. **Testable** for the one shape the reel gives a trading instruction for: D = balance, "trade range, wait for breakout". P and b are described as "often short covering" / "often long liquidation" with "context matters", which does not fix a direction, so they are not tested.

## 1. Rules (fixed now; trials 559 and 560)

**Trial 559, CRT (quantified like the published "CRT Quantified" approach: entry at the next candle's open, no imagined limit fills):**
- C1 = a completed 15-minute candle; C2 = the next 15-minute candle. Bullish setup: C2's low is below C1's low and C2 closes back inside C1's range (above C1's low). Bearish: mirror with the high.
- During C3 (the 15 minutes after C2), the first 1-minute close above the highest high of the 1-minute bars from C2's low to that minute is the MSS (bearish: close below the lowest low since C2's high).
- Entry at the next 1-minute open; stop at C2's low (bearish: C2's high) beyond by the spread; target C1's high (bearish: C1's low); exit at 23:45 server if neither is hit.
- Skip if the stop is under $1.50 or the target is not beyond the entry.
- Gates, spread $0.20, one trade at a time (A408 simulator).

**Trial 560, Market-profile D-shape breakout:**
- Profile of each server day from M1 closes in $1 bins (time at price). POC = the bin with most minutes; value area = the bins nearest the POC holding 70% of the minutes.
- A day is D-shaped when the POC lies in the middle third of the day's range.
- Next day, the first 5-minute close above the value-area high is a buy (below the value-area low a sell), entry at the next minute's open; stop at the POC; target 2R; exit at 23:45 server. One trade a day.

**Pass rule (A401):** at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread ($0.40). A pass earns the step-2 funded test of A433/A435 in a new item; nothing changes in the EA in this item.

## 2. Results (run 7 Dec 2026; rules pushed first in `e57994b`)

**Short answer: neither passes. CRT wins 63% of its trades but loses 0.095R a trade on average after the $0.20 spread, in every period; the D-shape breakout is about zero (+0.008R) and negative at doubled spread. Nothing changes in the bot.**

| Method | Trades | A week | Wins | Avg R | Before / after 2018 | Last two years | At $0.40 spread | Sides | Pass |
|---|---|---|---|---|---|---|---|---|---|
| CRT 15m + 1m MSS | 26,260 | 28.4 | 63% | -0.095 | -0.107 / -0.087 | -0.060 | -0.169 | buys -0.091, sells -0.099 | no |
| Market-profile D-shape breakout | 1,272 | 1.4 | 37% | +0.008 | +0.032 / -0.007 | +0.030 | -0.042 | buys +0.058, sells -0.052 | no |

- CRT is the clearest example of a high win rate that loses: the target (the other side of a 15-minute range) is usually reached, but the stop beyond the sweep is often wider than the target, and the spread is a large share of a 15-minute range on gold.
- 560 trials to date. Research only, not investment advice.

Run again: `cd 07-trading && python3 research/reel_methods.py /tmp/gold_m1_stitched_srv.parquet` (about 5 minutes).
