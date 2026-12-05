# A389: debug audit of the rebuilt gold bot: code, settings and strategy (5 Dec 2026)

Akhil (5 Dec 2026): "Do debugging of bot strategy and everything."
Reading taken: go through the rebuilt EA and its demo settings and find every place where the bot would not do
what the backtests (A386, A388) assume, fix what can be fixed without changing the tested strategy, and list the rest.

## What was checked and what was found
| # | Check | Result |
|---|---|---|
| 1 | Every line changed in `CMixEngine.mqh` since the old live version (A376, A387), read for compile and logic errors | No error found by reading. The array index in `CancelPendings` is bounds-checked; no leftover hard-coded 12 after `MIX_N` went to 13. Still not compiled: no MetaEditor here. |
| 2 | **Sizing rule against today's stops** | **Bug in the demo setting.** The 12-hour stop is 1 ATR and has grown with gold: median $16 in 2023, $32 in 2025, $74 in 2026 (widest $172). At 0.45% risk the EA refuses any stop above $67.50, so it would have skipped 64% of the 2026 setups the backtest took. |
| 3 | **Friday weekend rule against today's price** | **Bug in the demo setting.** With the weekend budget at 1.5% ($150) the EA closes any position on Friday night once 3.75% × gold price × 0.01 lot is above $150, i.e. whenever gold is above $4,000. 56% of 2026 trades were held over a weekend; 52% of them would have been closed early. The backtest holds them. |
| 4 | **Order handling for the 12-hour strategy** | **Mismatch.** A376 made 12h orders survive rollover, news and spike gates. The live-matched backtests cancel on every gate, and that version tested better (A386: +0.159R against +0.122R). The EA now has `inp_MixKeepSlow`, off by default, so it does what was backtested. |
| 5 | Target input from A387 | Works as intended by reading: default 2R, clamped to 0.25–5R, used only for the limit-order strategies. |
| 6 | Risk multipliers (`StageRiskMult`, streak sizing) | Both are 1.0 with the demo presets (`inp_MinProfitDays=0`, streak sizing off). |
| 7 | Daily limits against one trade's loss | A full stop-out at the new cap ($120) is inside the daily stop ($150) and the daily loss limit ($250). |
| 8 | History the EA needs | It rebuilds setups from 3,000 closed 12-hour bars (about 5.8 years). If the demo terminal holds fewer, levels can differ from the backtest. Cannot be checked from here; the EA log shows the bar count at start. |
| 9 | Swap | The live account paid $0.05–$0.13 a night per 0.01 lot; a 12-hour trade is held about 2–3 days, so under 0.01R a trade. Not in the backtest, too small to change it. |
| 10 | Clock of the data (found in A388) | Fixed there: the broker export is server time − 2h, not UTC; all affected tests re-run. |
| 11 | Test suite and engineering checks | 481 tests pass; `eng_check.py b7`: 3 pass, 0 warn, 0 fail. |

## Year by year: why checks 2 and 3 only bite now
| Year | Trades | Median stop | Widest stop | Skipped at 0.45% | Skipped at 0.80% | Held over a weekend | Friday-closed at 1.5% | Friday-closed at 2.5% |
|---|---|---|---|---|---|---|---|---|
| 2019 | 36 | $8 | $20 | 0% | 0% | 39% | 0% | 0% |
| 2021 | 42 | $16 | $22 | 0% | 0% | 36% | 0% | 0% |
| 2023 | 40 | $16 | $29 | 0% | 0% | 32% | 0% | 0% |
| 2024 | 30 | $21 | $36 | 0% | 0% | 40% | 0% | 0% |
| 2025 | 33 | $32 | $79 | 6% | 0% | 39% | 3% | 0% |
| 2026 | 25 | $74 | $172 | 64% | 4% | 56% | 52% | 0% |
From `research/debug_checks.py` on the A388 trade list (2R setting).

## What was changed
- `CMixEngine.mqh`: `input bool inp_MixKeepSlow = false;` and the keep rule now needs it.
- `Demo_Rebuild_10K.set` and `Demo_Rebuild_10K_win54.set`: `inp_MixRiskPct=0.80`, `inp_MixMaxLot=0.01`,
  `inp_WeekendLossBudgetPct=2.5`. The lot is always 0.01; the money at risk in a trade is its stop distance.
- Tests: `tests/test_ea_the5ers_rules.py` (two tests updated or added), `tests/test_debug_checks.py`.

## What this means for the account, stated plainly
- **Risk per trade is not $40 any more.** That figure was right for 2025. In 2026 a 12-hour trade at the smallest
  lot risks about $74 at the median and up to $120 with the new cap: 0.7% to 1.2% of $10K. The yearly dollar
  figures given earlier (about $220 a year at 2R) used $40 a trade; at $74 both the gains and the losses scale up
  by about 1.8, the worst losing run of 22R included (about $1,600).
- **The E8 rule set and this strategy do not fit at $10K while gold is above $4,000**: E8's weekend exposure limit
  is what check 3 enforces. One more reason not to buy that challenge.
- **Not fixable from here:** compiling the EA, the terminal's history depth, and MT5's own Strategy Tester.
Research only, not investment advice.

## Second pass, same day (A392): every rule that can close an open trade
Question: apart from stop, target and time limit, what in the EA can close or cut an open trade, and does the
backtest have it? Found by reading every `ClosePositionByTicket`, `CloseOpenPositionSafely` and
`EmergencyCloseAll` call (17 calls in 5 files).
| Rule in the EA | What it does | In the backtest? | Demo presets now |
|---|---|---|---|
| News de-risk (A346, `inp_NewsDeriskMin=120`) | 2 hours before CPI / jobs / Fed and other high-impact US news it closes positions if a sudden 3% move would cost more than $200 minus the day's loss. One 0.01-lot trade is closed when it is already down about $88 or more that day | No | Off (`inp_NewsDeriskMin=0`) |
| Daily profit cap (E8, 2% = $200) | Closes everything when equity is $200 above the day's start balance. A 2R trade with a stop over $100 would be closed at +$200, before its target | No | Off (`inp_DailyProfitCapPct=0`) |
| Daily loss buffer (1.5% = $150 below the day's base) and daily loss limit ($150) | Closes everything and pauses for the day. A trade that falls from a floating profit back toward its stop can lose more than $150 in a day and would be closed early | No | $400 (`inp_PropDailyStopPct=4.0`, `inp_FirmDailyLossPct=5.0`, `inp_DailyLossLimit=400`) |
| Friday weekend cut | Fixed in the first pass (budget 2.5%) | No | 2.5% |
| Profit target reached (`inp_ProfitTarget=10850`) | Closes and stops trading when the balance reaches $10,850 | No | Unchanged: far away; raise it if the demo ever gets near |
| Account-level stops (max loss 8%, fatal guards) | Close everything | No, and not wanted in a strategy test | Unchanged: they are the last safety net |
| Time limit of the strategy (20 bars) | Closes the trade | Yes | Unchanged |
These day rules exist for a prop-firm challenge. They are right for that and wrong for a test of whether the
strategy behaves like its backtest, so the three `Demo_Rebuild_10K*` presets no longer use them. The E8 and
The5ers presets are untouched and stay in dry-run.
Not found in this pass: any trailing stop, break-even move or partial close acting on the mix strategies (the
`Trail*` settings belong to the main engine, which is off with `inp_MainWeight=0`).
Still open after two passes: the EA has not been compiled, and MT5's Strategy Tester has not been run.
