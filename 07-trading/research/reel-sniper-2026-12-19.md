# A502 The reel's "3-step sniper entry" on gold: 1H sweep, 15M sweep, 5M fair value gap (19 Dec 2026)

Research only, not investment advice. Demo bot, server, presets and EA unchanged.

Akhil, 19 Dec 2026 00:03 IST, shared a Facebook reel (standing rule: go through reels frame by frame, pull out every
tool, check it, add what is useful).

## 0. What the reel shows

Reel by the page NiccoFx (verified, public, ~20 s loop, about 1.4K reactions, 301 comments, 170 shares when opened on
18 Dec 2026 18:34 UTC in the cloud browser without a login). Frames seen, every ~3 s over one loop:

| Frame | On screen |
|---|---|
| Title | "Gold entry blueprint: 3-step sniper entry", three columns 1H / 15M / 5M |
| Step 01 (1H) | "PREV HIGH" and "PREV LOW" dashed lines of the previous 1H candle; the next 1H candle's wick goes under PREV LOW and the body closes back inside |
| Step 02 (15M) | "15M liquidity sweep" under the last 15M low, "+ closed inside", "1H target" line above, "Direction confirmed" |
| Step 03 (5M) | "FVG" box, "Buy entry" at the top of the gap, "SL" under it, "TP · 1H high", box labelled "1:4 RR" |
| End | "Free gold playbook PDF, comment SMA" with a progress ring; then a follow prompt |

Caption: "1. 1H sweep: previous 1H low taken, close back inside 2. 15M confirmation: same sweep on the 15M 3. 5M FVG
entry: buy the gap, stop below the sweep, target the 1H high. Sweep. Confirm. Enter. Free gold playbook in the first
comment. Education only, not financial advice. #XAUUSD #GoldTrading #ICT".

**No tool, repo, app, indicator or model is shown or named.** The "playbook PDF" is behind a "comment SMA" reply
(engagement bait); it was not requested, since that needs a Facebook account and posting. Comments need a login and
were not read. The only usable thing is the trade recipe itself, so it is tested here like the earlier reel recipes.

How it differs from what Kalpa already tested: A467 valid FVG on H1 (fails, -0.017R), T0046-T0048 swing-low sweep +
CHoCH + 0.618 entry (fail), ICT sweep EA (-0.15R), three-candle previous-day-low sweep (-0.055R). None used the
**previous hour's** low as the swept level with a 15M then 5M step-down and the previous hour's high as the target.

## 1. Rules (written before any result; trials.csv T0059-T0061, study count was 55 rows; numbered T0056-T0058 when pushed, renamed T0059-T0061 after another reel test took those numbers on main the same night)

Gold 1-minute prices (OANDA, 2009 to today, broker clock via `live_gates.load`), the A408 simulator used by every gold
test (`new_families.trades`: entry at the next minute's open, spread $0.20, stop checked first inside a minute, gates
on, one trade at a time, stop at least $1.50). Bars are built from the minutes (`new_families.AGG`).

**Buy (mirror for sell):**
1. *1H sweep:* an H1 bar whose low goes under the previous H1 bar's low and whose close is back inside the previous
   bar's range (above its low, below its high). L = that bar's low; T = the previous H1 bar's high. Armed at the close.
2. *15M confirmation:* within 4 hours of the arm, the first M15 bar whose low goes under the previous M15 bar's low and
   closes back above it. Cancelled if before it any M15 bar trades under L or reaches T.
3. *5M gap:* within 2 hours after that M15 bar closes, the first bullish 3-bar fair value gap on M5 (high of bar k-2
   below low of bar k) whose first bar starts after the confirmation, with the gap bottom above L. Cancelled if a bar
   trades under L or reaches T first.
4. *Entry:* a buy limit at the gap top (low of bar k): the first minute within 2 hours of the gap forming that trades
   down to it; entry at the next minute's open. Cancelled if a minute trades under L or reaches T first.
5. *Stop* = L - $0.10. *Target* = T. *Time exit* 24 hours. Skip if the target is not beyond the entry.
6. One trade at a time (a new 1H sweep is ignored while a trade is open).

**Trials:** T0059 = rules 1-6 (judged). T0060 = same, only trades whose target is at least 3R (the reel draws 1:4;
info). T0061 = step 1 alone, entry at the next minute after the 1H sweep closes, same stop and target (info: shows
what the 15M and 5M steps add).

**Pass (A401):** at least 200 trades; average R above zero before and after 1 Jan 2018, in the last two years, and at
doubled spread. A pass earns the money test (v1.6 replay with the reel trades as one more member, weight 1.0: more
dollars and drawdown at most 10% higher). A fail changes nothing.

Code: `research/reel_sniper.py`, tests `tests/test_reel_sniper.py` (6 pass), run by `.github/workflows/reel-sniper-replay.yml`
on the research branch.

## 2. Result (run 18 Dec 2026 UTC, workflow run 50362670381; rules pushed first in `be8ac29`)

**Fails: 1,926 trades (2.1 a week), 50.2% wins, -0.063R a trade** (before 2018 -0.080, after -0.048, last two years
-0.021, doubled spread -0.122). Buys -0.066R on 1,026, sells -0.060R on 900: neither side works.

| Trial | Trades | Wins | Avg R | Before / after 2018 | Last 2 years | Doubled spread | Verdict |
|---|---|---|---|---|---|---|---|
| T0059 reel, 3 steps (judged) | 1,926 | 50.2% | -0.063 | -0.080 / -0.048 | -0.021 | -0.122 | fails A401 |
| T0060 only 3R or more (info) | 231 | 23.4% | -0.095 | -0.023 / -0.142 | +0.115 | -0.194 | fails |
| T0061 1H sweep alone (info) | 2,036 | 51.9% | -0.072 | -0.076 / -0.070 | -0.039 | -0.150 | fails |

What it means:
- The 15M and 5M steps add almost nothing: -0.063R against -0.072R for the 1H sweep alone.
- The reel's "1:4" picture is the exception: only 231 of 1,926 trades had a target 3R or more away, and those won
  23.4% for -0.095R.
- Money test (info only, step 1 failed): v1.6 alone $21,926 (max drawdown $8,178); v1.6 plus these trades $13,748
  (max drawdown $7,373). It would cost the bot about $8,200 over the test years.

Nothing changes in the bot. Trade list: `research/validation/reel-sniper-trades-2009-2026.csv`; report:
`reports/reel-sniper-2026-12-19.json`.
