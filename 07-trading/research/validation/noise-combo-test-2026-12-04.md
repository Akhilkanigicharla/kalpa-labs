# A368: noise-area momentum combined with our bot, all check timeframes (4 Dec 2026)

Akhil (4 Dec 2026): use noise-area momentum, combine it with our strategy, enhance it and retest it in all
timeframes so the bot makes more money. Follows A367, where Q1 (noise area, 30-min checks) earned +$0.245/oz
before cost and −$0.155 after $0.40.

## 0. Pass rules (written before any result)
Data, costs and Sharpe as A367. Bot = the 21-year harness trades inside the M1 window (2009-03 to 2025-09),
r x w, 0.30% of $10K per R. Halves: 2009–2017 and 2018–2026.

24-hour noise area (for the filters): trading day starts 18:00 New York; open = price at 18:00; σ_m = mean over
the previous 14 days of |price at minute m / open − 1|; upper = max(open, previous day's 17:00 price) x (1 + σ_m),
lower = min(open, previous 17:00) x (1 − σ_m). State at a bot entry = +1 above upper, −1 below lower, 0 inside,
read at the last closed minute before the entry (first 15 minutes of the day = 0).

A. As a filter on the bot (bot rules otherwise unchanged)
- N1a: skip bot trades whose side is opposite to a non-zero state.
- N1b: bot trades whose side agrees with a non-zero state get weight x1.5.
PASS N1a: daily Sharpe higher than the bot in both halves and total R ≥ 95% of the bot's.
PASS N1b: total R higher than the bot in both halves and worst drawdown (R) no more than 10% worse.

B. As an extra strategy next to the bot (COMEX session 08:20–13:30 NY, as in A367 Q1)
- N2-5, N2-15, N2-60: Q1 with checks every 5, 15 or 60 minutes (Q1 = 30, already tested, shown for reference).
- N3-30, N3-15: Q1 with 30- or 15-minute checks, taking only breakouts in the direction of the H4 EMA9 trend
  (closed H4 bar close above / below its EMA9).
PASS: as A367 (≥ 300 trades, Sharpe ≥ 0.8 in both halves, > 0 at 2x cost, deflated Sharpe ≥ 0.95,
50/50 volatility-matched mix with the bot beats the bot's Sharpe). Also reported, not used for the verdict:
results at $0.20/oz cost.
New trials: 7. Trials count: 95.

### Follow-up written after seeing N1a/N1b, before running it (disclosed: chosen because of those results)
Bot trades agreeing with the noise state averaged +0.240R against +0.151R inside and +0.146R opposite.
- N1c (same total risk): weight x1.5 when agree, x0.5 when opposite, x1 inside, then every weight scaled so the
  sum of weights equals the bot's.
PASS: daily Sharpe and total R both higher than the bot in BOTH halves, worst drawdown no more than 10% worse.
Trials count: 96.

## 1. Results (`reports/noise-combo-2026-12-04.json`)
Bot alone (2009-03 to 2025-09): 20,622 trades, +3,122R (1,640 / 1,483 by half), worst drop −47.3R, daily Sharpe 3.03 (3.49 / 2.70).
Noise state at bot entries: agree 4,915 trades (avg +0.240R), opposite 859 (+0.146R), inside 14,848 (+0.151R).

| Filter | Total R | 2009–17 | 2018–26 | Worst drop | Sharpe | 2009–17 | 2018–26 | Pass |
|---|---|---|---|---|---|---|---|---|
| N1a skip opposite | 3,007 | 1,533 | 1,474 | −47.3 | 2.93 | 3.28 | 2.69 | no |
| N1b x1.5 when agree | 3,625 | 1,850 | 1,774 | −57.2 (21% worse) | 2.77 | 3.42 | 2.41 | no |
| N1c same total risk (follow-up) | 3,233 | 1,629 | 1,604 | −51.3 | 2.73 | 3.33 | 2.40 | no |
Agreeing trades win more per trade in both halves (+0.20/+0.28R vs +0.16/+0.14R), but they bunch on the same
trending days, so more weight on them raises swings faster than profit: Sharpe falls in every version.
N1b is the same as raising risk on a third of trades; raising risk on all trades is the cleaner way to get it.

| Extra strategy | Trades | Before cost $/oz | After $0.40 | Sharpe | 2009–17 | 2018–26 | At $0.20 cost (info) | Pass |
|---|---|---|---|---|---|---|---|---|
| N2-5 (5-min checks) | 7,659 | +0.163 | −0.237 | −0.89 | −1.55 | −0.41 | −0.04, Sharpe −0.14 | no |
| N2-15 | 4,378 | +0.202 | −0.198 | −0.45 | −0.96 | −0.08 | +0.00, Sharpe 0.00 | no |
| Q1-30 (A367 reference) | 3,165 | +0.245 | −0.155 | −0.27 | −0.56 | −0.07 | +0.05, Sharpe 0.08 | (no) |
| N2-60 | 2,292 | +0.285 | −0.115 | −0.16 | −0.43 | +0.04 | +0.09, Sharpe 0.12 | no |
| N3-30 + H4 trend | 2,594 | +0.294 | −0.106 | −0.18 | −0.40 | −0.02 | +0.09, Sharpe 0.16 | no |
| N3-15 + H4 trend | 3,491 | +0.224 | −0.176 | −0.37 | −0.73 | −0.12 | +0.02, Sharpe 0.05 | no |
Slower checks and our H4 trend filter both improve the edge, but even at half the cost ($0.20) the best Sharpe is 0.16.
Every volatility-matched 50/50 mix with the bot has a lower Sharpe than the bot alone (1.51 to 2.01 against 3.10).

## 2. Verdict
All 8 fail (7 planned + 1 disclosed follow-up). EA unchanged. Trials count: 96.
