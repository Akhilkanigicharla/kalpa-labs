# Crypto practice bot (world b7)

Akhil, 24 Dec 2026: "Can you create a seperate crypto bot along with our gold bot on that instance", then "Start practice run".

**Practice only.** Pretend money, no exchange account, no API key, no order. `practice_bot.py` has no trading code.
Opening an exchange account, accepting its terms and any real-money switch are Akhil's alone.

- `practice_bot.py`: once a day reads free public Bitcoin and Ether daily prices and keeps two pretend $1,000 ledgers:
  the breakout trend rule and the 28-day momentum rule. Standard library only. Files in `/var/lib/kalpa-crypto`:
  `state.json`, `trades.csv`, `equity.csv`, `status.txt` (the daily line, also sent to Telegram).
- One clock: everything is UTC, the same daily candles (00:00 to 24:00 UTC) the backtest used; the timer fires at
  00:10 UTC (5:40 AM IST) and the files store UTC. Only the line a person reads is in IST (fixed +5:30).
- `cloud/`: the service, the daily timer (00:10 UTC) and the installer. Caps: 150 MB memory, a quarter of one processor,
  low priority, no access to `/home`. The gold bot is never stopped, restarted or edited by this.
- Daily line: workflow `crypto-practice-daily.yml` reads `status.txt` (read-only) and sends it to Akhil's private Telegram at about 9 AM IST;
  the Telegram token stays in GitHub. It warns if nothing was recorded for 36 hours.
- Deploy: workflow `crypto-practice-deploy.yml`. Rollback: `sudo systemctl disable --now kalpa-crypto.timer`.
- Tests: `python3 -m pytest -q 07-trading/tests/test_crypto_practice.py` (signals and balances match the backtest engine).
- Research, rules and simulated results: `07-trading/research/crypto/` (`crypto-backtest-2026-12-24.md`).
