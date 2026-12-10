# A480: final gold bot (v1.2) made production ready for E8 Pro $10K

Asked by Akhil, 11 Dec 2026 01:09 IST: "Enhance the full and final gold bot do debug and ready for production deployment",
then 01:25 IST: install it on the Oracle server (or another free host) and run it 24/7.
Reading taken: "final gold bot" = v1.2 (A472 pick); "production" = his E8 Pro $10K account (C-queue choice of 22 Nov).
Not investment advice. No trade was placed, no account was opened or logged in to.

## 1. E8 Pro rules, read on E8's help centre 10 Dec 2026
- Target 8% closed profit. Daily drawdown 2.5% of the initial balance as a fixed amount ($250 on $10K), from the day's
  starting balance, reset 00:00 server time, breached if equity OR balance touches it (floating losses count).
- Max loss 8% static ($9,200), moves to the start balance after the first payout. Performance stage: only 2% a day counts.
- No consistency rule, no minimum days; place and close a trade at least every 60 days. Metals 1:15. News trading allowed
  (E8 suggests avoiding high-impact releases because of simulated slippage).
- Sources: intercom.help/e8/en/articles/15274219-e8-pro-forex, intercom.help/e8/en/articles/11769446-daily-drawdown.
  Same numbers as the A337 preset (22 Nov), so the rules did not change.

## 2. Bugs found (independent code review of the EA against those rules) and fixed
| # | Severity | What was wrong | Fix |
|---|---|---|---|
| 1 | Critical | `MIX_MAGIC_SPAN` was 20 but the mix has 32 strategies. Strategies 20-31 (Donchian H4/H1/M30, news drift, pullbacks, Williams, volume profile, EMT, strong OB: most of v1.2) were not "ours" to the daily stop, floor close, weekend cut, news cut, the $150 closed-loss cap and the position checks. A daily stop locked new entries but left those trades open. | Span 32; the EA refuses to start if the span is ever smaller than `MIX_N`. |
| 2 | Critical | `Demo_v12_10K.set` carries FTMO 1-Step limits (3%/10%, floor $9,100 < E8's $9,200, target $11,000, no 2% cap). | New `E8_Pro_10K_v12_challenge.set`, `E8_Pro_10K_v12_funded.set`, `Demo_v12_E8rules_10K.set` = v1.2 strategies with E8's rails. |
| 3 | High | Daily stop and floor watched equity only; E8 also breaches on balance (closed loss hidden by an open winner). | Both watch min(balance, equity); the 2% profit cap still banks on equity. |
| 4 | High | No entry check against the day's room: -$149 closed + $200 of open stops could reach -$349 (> $250). | A new trade is placed only if, with every open stop, every pending and the new stop hit x1.25, the balance stays above (day start - $225) and above the EA floor ($9,300). |
| 5 | Medium | The weekend cut ran only on Fridays: Thu 24 and 31 Dec (early close before a 3-day break) were not cut. | Holiday-eve dates (`inp_HolidayCutDates`, default 24 and 31 Dec 2026) get the Friday cut from 16:00 server. Update the list each year. |
| 6 | Medium | Kill switch only by re-loading the EA with an input; alerts were terminal pop-ups nobody sees on a server. | `kalpa_kill.txt` / global variable `KALPA_KILL` (1 = no entries, 2 = close all), read every second; `sudo kalpa-kill stop|close|off` on the server. Phone push (MT5 app) + `kalpa_alerts.log`, forwarded to Telegram by a 1-minute timer (token only in `/etc/kalpa/telegram.env`, mode 600). Heartbeat older than 15 minutes on a weekday also alerts. |

Left as they are (noted, not changed): the mix skips the system-health / prop-firm / equity guards' BLOCK (the fast
floor and day stops above still act on every tick and second); Tier-2 half-size is not applied to the mix; the news
backup list ends 10 Dec 2027.

## 3. Numbers (research/production_e8_v12.py, rules in its docstring, written before the run)
The ML gate needs a predictions file built from broker minute data that is not in the repo, so this run is **v1.2
without the ML gate** (the 14-year tests found the gate helps, so this is the harder test). 9,653 trades 2009-2026.

**Walk-forward:** +0.088R a trade; first half +0.072R, second half +0.104R, last 2 years +0.189R; 16 of 18 years positive.

**E8 Pro $10K, 0.30% risk, 143 monthly starts 2012-2023, 3 years each (closed results):**
| Extra cost per ounce | Avg R | Challenges passed | Failed | Accounts lost | Mean paid |
|---|---|---|---|---|---|
| none (lists pay $0.20 spread) | +0.088 | 128 | 2 | 6 | $151 |
| +$0.20 | +0.038 | 90 | 45 | 65 | $52 |
| +$0.40 | -0.012 | 52 | 79 | 90 | $27 |

**Monte Carlo** (2,000 challenges from 20-day blocks of real daily results, 12 months each): no extra cost 54.5% pass,
14.2% fail, 31% still open, median 115 trading days to pass; +$0.20 cost 39.1% pass, 26.4% fail.

**The one weak member, EMT 5m:** -0.077R over 2,229 trades on its own (failed A460: 17 of 18 years negative) and -0.090R
inside v1.2. It was added on Akhil's word (9 Dec, "don't skip it include in brain"). Without it (ungated): +0.106R, E8 133
passed, 1 failed, 2 lost, mean paid $163; at +$0.20 cost 113 passed, 14 failed, 24 lost. The gated A460 money test showed
the same on E8: $285 and 3 lost without EMT, $185 and 5 lost with it. EMT stays on (his call); switching it off is one
line (`inp_W_EMT=0.0`).

**What decides it is cost.** The lower-timeframe members have $2-3 stops, so each extra $0.20 an ounce takes about
0.05R a trade from the whole bot. E8's real XAUUSD spread and commission are not measured yet (A361 open).

## 4. Gate before real money (unchanged rule from A399)
| Gate | Result |
|---|---|
| EA compiles 0 errors | see the PR's compile run |
| E8 replay: half pass, under a quarter fail | Pass at today's costs (128 / 2 of 143); fails at +$0.20 (45 fail) |
| R > 0 in both halves and the last 2 years | Pass (+0.072, +0.104, +0.189) |
| 2 demo weeks match the simulator, with the real spread measured | Not run: the bot must run on the demo first |

So the E8 presets ship log-only (`inp_DryRun=true`); the demo preset trades the free demo with the exact E8 settings.
Arming the E8 preset is one line and is Akhil's step, after the demo weeks.
