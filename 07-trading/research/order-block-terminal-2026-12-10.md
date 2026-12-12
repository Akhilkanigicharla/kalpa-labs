# Order Block Terminal (reel, 10 Dec 2026): what it adds to the gold research

Research only, not investment advice. **The live/demo gold bot is not changed by this note.** Anything here reaches the EA only through a pre-registered test that passes (A401 pass rule), then the money test, then Akhil's yes.

## 0. Source

Reel by Bhupesh Thukral, sent by Akhil 10 Dec 2026: "Order Block Terminal, a free, local alternative to a paid order-block web app", repo `rohitprasad-code/tredye-noti`. Repo facts read 10 Dec 2026 (GitHub search API; README copy dated 3 Dec 2026):

- Watches **218 NSE F&O stocks** in NSE hours (09:15-15:30 IST). Not gold, not MT5.
- Needs an Upstox broker token for live data and a Tredye email + password, or a cookie copied from the browser, for order flow. We don't use it: rule 1 (no handling of passwords) and rule 12 (no logged-in sessions).
- "Never places orders and is not financial advice." Licence: README and reel say MIT; GitHub does not detect a standard licence file. No code is copied, only the idea below (an idea is not covered by copyright, but we name the source).

## 1. Its order-block rule vs ours

| | Order Block Terminal (README) | Kalpa A462 strong order block (`validation/ob-strength-2026-12-09.md`) |
|---|---|---|
| Zone candle | Last down candle before the move up (mirror for supply) | Bar k closes down, bar k+1 closes up above bar k's high |
| What makes it valid | The impulse **breaks the high of the previous 7 candles** (break of structure) | No structure check |
| Strength | Impulse size vs average candle range; only closed candles | Move over k+1..k+3 vs ATR(14): strong >= 2.0 ATR and all three close up |
| Ranking | Status, quality, distance from price | Strong / normal / weak tiers |
| Extra filter | 5-signal order-flow score: price vs VWAP, price vs POC, buy share > 50%, CVD > 0, order-book imbalance > 0 | None for OB (volume profile exists separately, A450/A451) |

**The one new, testable idea:** require the impulse to break the last 7 closed candles' high (low for supply). A462's strong tier made +0.211R over 2009-2026 but failed only on the last two years (39 trades, -0.037R). A break-of-structure filter is a natural way to keep the better zones; it must be tested, not assumed.

**What does not port:** CVD, buy share and order-book imbalance need real traded volume and a depth feed. Spot gold CFDs on MT5 give tick volume only, so those three signals cannot be built honestly for XAUUSD. VWAP and POC can (POC already exists in the A450/A451 volume-profile work).

## 2. Pre-registered test (A476; push these rules before running)

- Data and simulator exactly as A462: H1 gold 2009-2026, ATR(14) of H1, M1 entries, spread $0.20, one trade at a time (A408 simulator), same entry, stop, 2R target, 24 h exit, 48-bar return window, $1.50 minimum stop.
- Change only the zone filter: a demand zone counts only if, within bars k+1..k+3, a close is above the highest high of bars k-7..k-1 (the 7 closed candles before the zone candle). Supply: mirror.
- Report two arms: **BOS alone** (any strength) and **BOS + strong tier**.
- Pass (A401): at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at doubled spread. A pass earns the money test on the five firm rule sets; a fail changes nothing and is written down as a fail.
- Log it as a new trial in `07-trading/research/trials.csv` before it runs (it is one more look at the same data).

## 3. For the Indian track

The app itself is built for NSE stocks. If the Nifty/NSE track (A-items for NIFTYBEES) ever wants order blocks, the same pre-registered BOS rule can be tested on NIFTYBEES daily/hourly data from a free source; real CVD would need a paid NSE order-flow feed, which is out of scope (free tools only).
