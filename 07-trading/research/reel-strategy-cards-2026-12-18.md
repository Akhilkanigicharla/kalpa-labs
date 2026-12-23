# Reel check 18 Dec 2026: "Not a single weak strategy" (8 strategy cards) (A590, T0901-T0902)

Asked by Akhil 18 Dec 2026 (Instagram reel DhAw1aUzi96, creator trade_with_ritz, verified, tagged "AI content" by
Instagram, posted 16 Dec, about 800 likes and 41,500 plays on 18 Dec). Research only, not investment advice; the demo
bot, its presets and the EA are unchanged.

## 0. What the reel is

An 8.4-second clip: the creator holds up eight printed strategy cards, one about every 0.8 s, under the caption
"Not a single weak strategy" and the tags #trading #fyp. Read frame by frame in the cloud browser (logged out; the
video file host is closed to this session, so frames came from replays of the page). No tool, app, repo, indicator code
or link is shown. Comments: emoji, one "All this setups never work", one asking for "the pdf". The cards:

1. Opening Range (ORB): "trade the open", enter on the break of the opening range.
2. Trend Following / Momentum: identify the trend, wait for a pullback, enter on momentum.
3. Order Flow Imbalance (OFI): trade in the direction of the buying or selling imbalance.
4. Liquidity Sweep + Reclaim: sweep the lows, reclaim, then rise.
5. VWAP Mean Reversion: price moves away from VWAP, look for reversion.
6. ICT Methodology: Asian session range, liquidity sweep, retest, liquidity target.
7. Candle Range Theory (CRT): previous range, range break, retest, entry on rejection.
8. Statistical Mean Reversion / Pairs Trading: price returns to its average; trade a correlated pair when the spread is abnormal.

None of the cards gives numbers (no win rate, no back-test), so "not a single weak strategy" is a claim with nothing
behind it in the reel.

## 1. The eight cards against what the lab already has (each checked three ways: research note, result file, code)

| Card | Already in Kalpa? | Proof in the repo | Verdict |
|---|---|---|---|
| 1 ORB | Tested on gold, **fails** | `research/validation/new-families-2026-12-05.md` rows 1-2: London 4,222 trades -0.010R, New York 3,350 trades -0.026R; rules in `research/new_families.py` `orb`; also Nifty A275 (-Rs 212/day) | Nothing new |
| 2 Trend / momentum pullback | **In the bot** | `CMixEngine.mqh` setups Donchian H1/H4/M30, Pullback M15/M5, EMA9 H2/H4; Donchian H4 passed A401 (+0.141R, 753 trades) | Nothing new |
| 3 Order flow imbalance | **Cannot be built honestly** | `07-trading/CLAUDE.md` gotcha and `research/order-block-terminal-2026-12-10.md`: spot gold CFDs give tick volume only, no real traded volume or order book, so OFI/CVD for XAUUSD would be made up | Skip |
| 4 Liquidity sweep + reclaim | Tested, **fails**; nearby SMC setups in the bot | A456 PDL sweep (-0.055R); T0046 reel OTE sweep + CHoCH (-0.010R, 5,014 trades, `reel-ote-2026-12-17.md`); bot has MSNR, Friend SMC M15, Order block strong; `CLiquidityEngine.mqh` tracks PDH/PDL and sweeps | Nothing new |
| 5 VWAP mean reversion | **In the bot, switched off** | `CMixEngine.mqh` setup "VWAP fail M5" (A491, `inp_W_VwapFail = 0`); `brain-all-2026-12-12.md`: -0.075R on the MetaQuotes list, "It stays off" | Nothing new |
| 6 ICT Asian range sweep | **Partly**: one Asia variant tested, the London sweep of the Asian range is not | A466 `validation/asia-eq-2026-12-10.md`: sweep inside the Asia session back to yesterday's midpoint, -0.158R, 393 trades, fails; `CLiquidityEngine.mqh` already computes Asian high/low | **The one gap: tested below (T0901)** |
| 7 CRT | Tested on gold, **fails** | `reports/reel-methods-2026-12-07.json`: CRT 15m + 1m MSS 26,260 trades, -0.095R, both halves negative; code `research/reel_methods.py` `crt` | Nothing new |
| 8 Stat mean reversion / pairs | Mean reversion tested, **fails**; pairs skipped | Bollinger M5/M15 rows 5-7 of `new-families-2026-12-05.md` (-0.022R to -0.048R); pairs skipped in `reel-quant-checklist-2026-12-18.md` (the bot trades one symbol) | Nothing new |

Other Kalpa worlds (exam kits, Tab Lifeboat, deals, agents, micro-apps, marketing): nothing in the reel applies; it is
trading content only. A content angle for the kits was considered and dropped: SEBI rule in root `CLAUDE.md` rule 4
(no tips or signals for others).

## 2. Rules for the one gap, written before any result (T0901 judged, T0902 info; study count before: 49 rows)

Gold M1 2009-2026 (public OANDA 1-minute file, the same download as the reel-OTE replay), server time = New York + 7 h.

- **Asian range** = high and low of the 1-minute bars from 03:00 to 06:59 server (20:00-00:00 New York); skip the day if
  it has fewer than 120 bars.
- **London killzone** = 5-minute bars from 09:00 to 11:59 server (02:00-05:00 New York).
- **Sweep and reclaim**: the first bar in the window that trades above the Asian high (or below the Asian low) is the
  sweep; only that side is traded that day. The trigger is the first 5-minute bar from the sweep on that closes back
  inside the range (below the Asian high for a short, above the Asian low for a long). Same-bar wick sweeps count.
- **Order**: enter at the next minute's open; stop = the sweep extreme (highest high from sweep to trigger for a short,
  lowest low for a long) +/- $0.10; **T0901 target = the other side of the Asian range** (the card's "liquidity
  target"); exit at 23:45 server if neither is hit. Skip if the stop is under $1.50 (as every lab test) or the target
  is not beyond the entry. One trade at a time, the live news/session gates, spread $0.20 (A408 simulator).
- **T0902 (info only)**: the same entries with a fixed 2R target.
- **Pass (A401)**: at least 200 trades; average R above zero before and after 1 Jan 2018, over the last two years, and
  with the spread doubled to $0.40. A pass earns the money test against v1.6 and then Akhil's yes before anything
  touches the bot; a fail changes nothing.

Code: `research/reel_ict_asia.py` (day rule unit-tested in `tests/test_reel_ict_asia.py`); run in GitHub Actions by
`.github/workflows/reel-ict-asia-replay.yml` on branch `research/reel-ict-asia`.

## 3. Result

Numbering note (18 Dec, later): these trials were run as T0050-T0051 and appear under those names in the replay run's log; another reel test took T0050-T0055 on main first, and later numbers up to T0136 were taken on main while this PR waited, so they are renumbered T0901-T0902 here (a number well clear of the running sequence). Rules and results are unchanged.

Run 18 Dec 2026 (GitHub Actions run 50202778520; rules pushed first in `6a68805`, report committed back in `dfefb64`).

**Fails, clearly. T0901: 1,321 trades (1.4 a week), 32.2% wins, -0.112R a trade** (before 2018 -0.086, after -0.132,
last two years -0.349, doubled spread -0.201; buys 645 at -0.118, sells 676 at -0.107; -$804 at 0.01 lot).
T0902 (fixed 2R, info): -0.086R, last two years -0.296R, also fails.

Every slice is negative and the last two years are the worst, so this is not a near miss to tune. On gold, a London
move through the Asian high or low that closes back inside is more often a real break than a "Judas" fake-out: the
reversal back to the far side of the range is reached too rarely to pay for the stops. This agrees with A466 (the Asia
sweep back to EQ, -0.158R).

**Bottom line for the reel:** none of the eight cards adds anything to the gold bot. Two of its ideas are already in
the bot (trend pullback, and VWAP reversion switched off); five fail on 17 years of gold; one (OFI) cannot be built on
gold CFD prices. Bot unchanged. Trade list: `research/validation/reel-ict-asia-trades-2009-2026.csv`.
