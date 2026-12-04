# Gold bot (b7) handoff, 4 Dec 2026

Read this first in a new chat. No passwords or keys are written here; Akhil types the MT5 password himself.

## 1. What runs now
- **Bot:** MQL5 EA `07-trading/ea/phase5/EA_XAUUSD/EA_XAUUSD.mq5`, magic 20260522, trades XAUUSD only.
- **Account:** MetaQuotes-Demo, login 116328906, $10,000, hedging. This is a demo account (free, no real money).
- **Server:** Oracle Cloud free tier.
  - Shape E2.1.Micro (x86, 1 GB RAM plus 4 GB swap), Ubuntu 24.04, Hyderabad region.
  - Public IP 129.225.86.248, user `ubuntu`. SSH with Akhil's key file only.
  - Runs 24/5 and survives reboots.
- **Services (systemd):**
  - `kalpa-xvfb`: virtual screen.
  - `kalpa-mt5`: MT5 terminal. `KillMode=process` and `RestartSec=120` stop the LiveUpdate restart loop.
  - `kalpa-watchdog.timer`.
- **Wine:** use **wine-staging 11.22**. wine-stable 10.0 and 11.0 trigger MT5's "debugger found" check.
- **Start config:** `C:\kalpa_start.ini`. MT5 splits paths at spaces and at "/", so keep the path short and use backslashes.
- **Compile:** MetaEditor `/compile` is silent under Wine. The .ex5 is built by the terminal's start-up compile, and the .ex5 appearing proves zero errors.
- **Setup script:** `07-trading/ea/cloud/setup_mt5_free_cloud.sh`. Status script: `07-trading/ea/cloud/kalpa-status.sh` (read-only).
- **Log line that proves it is live:** `dry_run=0 size_ok=1`, `MSNR ready=1 levels=403`, "trading has been enabled".

## 2. Strategy and risk (live settings)
- 13-strategy mix: MSNR fresh_v / qm on 1h, 2h and 4h, EMA9, and EA+MSNR, with the Scenario G weights.
- **Risk per trade 0.30%** (about $30). Open risk cap 2%. Lot cap 0.10. Minimum stop $1.50.
- **Targets:** take-profit is about 2x the stop. The bot does not close early on purpose.
- **Daily stop:** −1.5%, plus a `inp_DailyLossLimit=150` preset.
- **Equity floor:** $9,300. **Profit cap:** 2%.
- **Other guards:** leverage 1:15, news blackout and news de-risk, one entry attempt per M15 bar, a netting check that only runs after login is confirmed.
- **Order comment format:** `m<strategy>|<risk $>|<bar time>`, for example `m4|23.84|1796263200`.

## 3. Backtest proof (honest numbers)
- **Final E8 test, about 2 years of gold H1** (`07-trading/reports/final-e8-2026-11-26.json`):

  | Trades | Profit on $10K | Worst day | Worst drop | Months positive | Win rate |
  |---|---|---|---|---|---|
  | 2,201 | **+$8,696** | −$174 | −$503 | 26/29 | about 42% |

- **The edge is the payoff:** an average win is +1.93R and an average loss is −1.08R. The fresh_v strategies make about $8,240 of the profit.
- **Over 21 years (2004–2025):** +0.187R per trade, with all 22 years positive. **BTC:** +0.141R, 10/10 years.
- **Warning (A360):** with **double costs** the bot hits its $9,300 floor (−$705). Real spread and commission must be measured before buying a paid E8 account (task **A361**, still open).
- **What a normal losing run looks like:** 4 or more losses in 7 trades happens about 67% of the time. Expect a run of about 7 losses most months, sometimes 9 or more. The worst seen is 11 (2 years) and 16 (21 years).

## 4. Live demo results so far (from Akhil's MT5 screenshots)
| # | Trade | Result |
|---|---|---|
| 1 | Sell | +60.25 |
| 2 | Sell | −26.67 |
| 3 | Sell | −29.04 |
| 4 | Sell | −22.87 |
| 5 | Sell | −11.19 |
| 6 | Buy | +47.29 |
| 7 | Buy | +20.04 |

- Net **+$37.81**, balance **$10,037.71** (3 wins, 4 losses). Commission 0, swap −0.10. This matches the backtest: 43% wins, average win $42.53 against $44.47 tested, average loss $22.44 against $25.59 tested.
- **Open on 4 Dec:** a buy at 3,743.50, SL 3,714.49, TP 3,801.51 (risk about $29, target about $58).
- **Plan:** leave it untouched until 31 Dec (100+ trades), then judge. Check once a week.

## 5. Tests that did NOT change the bot (all pass rules were written before testing)
- **A360**, Drive ideas added to our bot (Marubozu trail, H4 regime gate, sweep): all failed. Report: `07-trading/research/validation/drive-ideas-test-2026-12-03.md`.
- **Each Drive bot on its own** (GoldTrend, ICT Sweep, Hybrid v8.1, RAJA, Fib618, Architecture doc, WakaWaka): none beat ours; all lose over 21 years. WakaWaka is a no-stop martingale grid, so never run it. Report: `drive-bots-standalone-2026-12-03.md`. The Drive code has no licence, so only ideas were tested.
- **A362**, why winners win: nothing passed; no filter separates winners from losers. Report: `winner-anatomy-2026-12-03.md`.
- **A363**, 6 ideas from books and papers (12-month momentum, 50-day breakout, overnight long, NY opening range, RSI(2), volatility sizing): none passed. Report: `book-ideas-2026-12-03.md`. Trials counted for the deflated Sharpe check: 58.
- `07-trading` tests: 428 pass (`cd 07-trading && python3 -m pytest -q`).

## 6. E8 Markets plan (real money, later)
- **E8 Pro, $10K.** At checkout pick: Static Drawdown 8%, Classic Markets, MT5.
- **Rules:** 8% target, 2.5% daily loss, 8% static max loss.
- **Before buying:**
  1. A361: measure the real cost, rerun the final test at that cost, and add a max-spread guard if needed.
  2. Make the GitHub repo private, because the bot-status logs would otherwise be public.
  3. Akhil decides.

## 7. Open items
- **A361:** real cost check (most important before the paid account).
- **Bot-status from the cloud (Akhil's one-time setup, not done):** install `kalpa-status` on the server, make a forced-command SSH key, then add the GitHub secrets `ORACLE_HOST` and `ORACLE_STATUS_KEY`. After that, `.github/workflows/bot-status.yml` can read status from the cloud. The exact commands are in the 3 Dec log (`00-hq/log/2026-12-03.md`).
- **The weekly History screenshot** from the MT5 app is still the quickest check.

## 8. Rules that always apply
- Never ask for or handle passwords, keys or OTPs.
- No copying of unlicensed code.
- Every change is tested on the demo before it goes live, with a pass rule decided before testing.
- Commit as `Akhilkanigicharla <84580207+Akhilkanigicharla@users.noreply.github.com>`.
