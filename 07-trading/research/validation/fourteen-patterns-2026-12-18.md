# A494: the 14 chart patterns from Akhil's screenshot (18 Dec 2026 02:37, reel by Bitsoftrade). Trials 620-633

The picture lists 7 buy and 7 sell patterns and says "no pattern works alone". It gives names only, no rules, so the
rules below are the usual textbook shapes, fixed here before any result. Hammer and shooting star were tested once
before with another teacher's rules (A454, failed); this is a fresh, separate test of all 14.

## 1. Rules, written before any result

**Data and bars.** Gold 1-minute history 2009-2026 built into 1-hour bars (same as A454). ATR = 14-bar average true
range. PAD = $0.10. Every sell pattern is the exact mirror of a buy pattern (prices negated), so one code path makes both.

**"Not alone" (context).** Candle patterns count only after a move against them: the close before the pattern is at
least 1 ATR below the close 10 bars earlier (buy) or above it (sell). Chart patterns carry their own context.

**Candle patterns** (enter at the next bar's open, stop PAD beyond the pattern's extreme, target 2R, out after 24 h):
- 620 Hammer / 627 Shooting star: range >= 0.5 ATR, long wick >= 2 x body, other wick <= 25% of the range.
- 621 Bullish / 628 Bearish engulfing: a bar against, then a bar whose body covers the first body and is >= 0.5 ATR.
- 626 Morning / 632 Evening star: bar 1 body >= 0.7 ATR against; bar 2 body <= 30% of bar 1's and at its far end
  (within 10% of bar 1's body past its close); bar 3 closes beyond the middle of bar 1's body.

**Chart patterns** use swing points: a low (high) that is the lowest (highest) of the 3 bars each side, known only 3
bars later; two swings of the same kind in a row keep the more extreme. "Equal" = within 0.5 ATR.
- 622 Double bottom: low, high, equal low; height (high - lower low) >= 2 ATR. Trigger: the high.
- 623 Inverse head and shoulders / 629 Head and shoulders: three lows, the middle >= 0.5 ATR beyond both others, the
  outer two within 1 ATR of each other. Trigger: the higher of the two highs between them (flat neckline).
- 630 Triple top: three highs all within 0.5 ATR; height >= 2 ATR. Trigger: the lower of the two lows between.
- 631 Descending triangle: two equal lows with the second high >= 0.5 ATR below the first. Trigger: the lows.
- 625 Bull flag / 633 Bear flag: a swing high that ends a rise of >= 3 ATR within 12 bars (the pole), then prices
  give back no more than half the pole. Trigger: the swing high.
- 624 Wolfe wave (buy): swings low1, high2, low3, high4, low5 with low3 < low1, high4 < high2, high4 > low1 and
  low5 below the low1-low3 line. No trigger: enter at the next open once low5 is known; target = the low1-high4 line.
Trigger patterns: enter at the next open after the first hourly close beyond the trigger, within 24 bars; cancelled if
price first breaks the pattern's far side. Stop PAD beyond the last swing (flag: beyond the flag's extreme). Target =
the pattern's height added from the trigger (flag: the pole). Skipped if the target is already nearly reached at the
trigger (less than a quarter of the risk left). Out after 24 h.

**Engine and pass rule (A401, same as every reel test).** `volume_profile.test`: spread $0.20, session gates as the
brain's, minimum risk $1.50. A pattern passes only with >= 200 trades and average R > 0 before 2018, from 2018,
in the last two years, and at double spread ($0.40). 14 patterns = 14 trials (count 619 -> 633): by luck alone about
one pattern could look good on a single measure, which is why all four are required.

**What a pass changes.** A passing pattern goes to the money test on five firms (must raise the brain's mean payout
without more lost accounts) before any EA code. A fail adds nothing. The demo bot is not touched by this item.

## 2. Results

(filled after the run)
