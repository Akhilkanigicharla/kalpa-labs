# Run the gold EA 24/5 for free (Oracle Cloud Always Free)

Akhil chose the free route on 21 Nov 2026. The bot runs on a free Oracle Cloud server, so his PC can stay off.

## What was checked (21 Nov 2026; Oracle limits, idle rule and download links checked again 26 Nov 2026)

| Fact | Source |
|---|---|
| Free ARM server (A1) is now 2 OCPU and 12 GB RAM in total; the free AMD micro is 1/8 OCPU, 1 GB RAM, 2 of them | docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm |
| Idle rule: an instance can be stopped if, over 7 days, CPU (95th percentile) < 20% **and** network < 20% **and**, on A1 only, memory < 20% | same page |
| Oracle asks for a card to verify identity at sign-up (no charge on Always Free) | cpanelfree.com 2026 guide + Oracle sign-up page |
| MT5 has no ARM version. On ARM, Box64 + Wine is detected by MT5 as a debugger; Hangover 11.4 (a Wine fork for ARM) did run MT5 on Oracle A1. No multi-day uptime report. | medium.com/@altbozon "Running MT5 on a Free Oracle ARM64 VPS"; MQL5 forum 455005 |
| gmag11/MetaTrader5-Docker-Image (MIT, 124★) supports x86 only and is about 4 GB, too big for a 1 GB micro | its README |
| MetaTrader's own VPS costs $10–15 a month (the paid fallback) | mql5.com/en/vps |

The setup script could not be test-run here: this build workspace cannot install MT5 behind its network proxy. It passes `bash -n`, shellcheck and a dry run (`07-trading/tests/test_cloud_setup.sh`). The first real run on the server is the test, and the script prints OK or FAIL at every step.

## Which free server

1. **First choice: Ampere A1, 1 OCPU, 6 GB RAM, Ubuntu 24.04.** MT5 under Hangover uses more than 1.2 GB (20% of 6 GB), so the server is not idle by Oracle's rule. Do not pick 12 GB: MT5 would use under 20% of it, and the server could count as idle.
2. **If A1 says "out of capacity":** retry later or try another availability domain. Otherwise use **E2.1.Micro (AMD, 1 GB)**. The script adds 4 GB of swap. The idle check there uses CPU and network only, so a quiet MT5 could get the server stopped. Oracle emails a week before; the server can be started again from the console.

If the server is ever stopped, every open trade still has its stop-loss and target with the broker, so a trade can't run without limits.

## Steps (Akhil, on the Windows PC, about 60 minutes)

1. **Unzip the kit:** right-click the kit zip → Extract All. The folder has 3 files: `EA_XAUUSD_E8.zip` (do not unzip this one), `setup_mt5_free_cloud.sh` and this `README.md`.
2. **Free demo account first** (the setup asks for it): open https://web.metatrader.app/terminal?mode=demo (MetaQuotes's own page), open a demo account with a 10000 deposit, and write down the **login number, password and server** (usually `MetaQuotes-Demo`). The E8 free trial can't be used: it runs on MatchTrader or E8 Terminal, not MT5.
3. **Oracle account:** go to oracle.com/cloud/free and sign up yourself (Oracle asks for a card to check identity). Pick **India South (Hyderabad)** or **India West (Mumbai)** as the home region; it can't be changed later. Never click "Upgrade" afterwards.
4. **Create the server:** Compute → Instances → Create instance.
   - Image: click **Change image** → **Canonical Ubuntu 24.04**.
   - Shape: click **Change shape** → **Ampere** → **VM.Standard.A1.Flex**, 1 OCPU, 6 GB memory.
   - Networking: keep the defaults ("Assign a public IPv4 address" on).
   - SSH keys: **Generate a key pair for me** → **Save private key**. Move the file (named like `ssh-key-2026-11-26.key`) into the kit folder and rename it to `ssh-key.key`.
   - Create. When it says Running, copy the **Public IP address**.
5. **Open PowerShell in the kit folder** (in File Explorer type `powershell` in the address bar and press Enter). Lock the key file first, or ssh refuses it with "UNPROTECTED PRIVATE KEY FILE":
   ```
   icacls .\ssh-key.key /inheritance:r
   icacls .\ssh-key.key /grant:r "${env:USERNAME}:(R)"
   ```
6. **Send the files and log in** (replace PUBLIC_IP; the first time, type `yes` when asked about the fingerprint):
   ```
   scp -i ssh-key.key setup_mt5_free_cloud.sh EA_XAUUSD_E8.zip ubuntu@PUBLIC_IP:~
   ssh -i ssh-key.key ubuntu@PUBLIC_IP
   ```
7. **Run the setup on the server** (20–40 minutes):
   ```
   sudo PRESET=E8_Pro_10K_challenge.set bash setup_mt5_free_cloud.sh EA_XAUUSD_E8.zip
   ```
   - `PRESET` picks the settings file: `E8_Pro_10K_challenge.set` (demo and E8 challenge), `E8_Pro_10K_funded.set` (after passing), or `The5ers_HighStakes_10K_step1.set`. If the broker names gold differently (for example `XAUUSD.` or `GOLD`), add `SYMBOL=<that name>` before `bash`.
   - **If step 5 (compile) says FAIL:** nothing is broken and nothing trades. Copy the last lines it printed (the full log is in `/home/mt5/compile.log`; show it with `sudo tail -n 40 /home/mt5/compile.log`) and send them to Claude. Claude sends a fixed zip; copy it with step 6 and run step 7 again.
   - Step 6 asks for the MT5 login, server and password. Type them there yourself; never send the password to Claude.
8. **Check it works:**
   - `systemctl status kalpa-mt5` should say **active (running)**; the script itself ends with `OK MT5 is running with the EA`.
   - Login + EA loaded (wait 2 minutes after the setup ends):
     ```
     sudo sh -c 'cd "/home/mt5/.wine/drive_c/Program Files/MetaTrader 5"; for f in $(ls -t Logs/*.log | head -1) $(ls -t MQL5/Logs/*.log | head -1); do iconv -f UTF-16 -t UTF-8 "$f" | grep -aiE "authorized|loaded|FATAL|INIT|DryRun" | tail -n 8; done'
     ```
     You want a line with **authorized on** your server and one with **EA_XAUUSD (XAUUSD,H1) loaded successfully**. A `FATAL` line, `not found`, `invalid account` or `NETTING` means stop and send those lines to Claude.
   - Trades: on the MT5 phone app, log in with the same login and server (Manage accounts → + → log in to an existing account → search the server name). Trades appear when the EA finds a setup; some days have none.
9. **Go live on E8 (after the demo has run for a few days):**
   1. Buy **E8 Pro, $10K, platform MT5** on e8markets.com (you pay; Claude never does).
   2. Open the E8X dashboard (https://e8x.e8markets.com), go to the account overview, point at the new account and click the **key symbol**. Write down the **login number**, the **server** (E8's MT5 server is named `E8Markets-Server`) and the **master password** (not the investor/read-only password: with that one the EA cannot trade).
   3. ssh in (step 6, second command only) and run the setup again with the challenge preset, typing the E8 login, server and master password when step 6 asks:
      ```
      sudo PRESET=E8_Pro_10K_challenge.set bash setup_mt5_free_cloud.sh EA_XAUUSD_E8.zip
      ```
      The script sees the new login, moves the demo's EA memory aside (so a demo target or loss lock can't block E8) and restarts MT5 on E8.
   4. Run the step 8 checks. The line must say **authorized on E8Markets-Server**.
   5. After you **pass**, E8 gives a new funded login: repeat 2–4 with `PRESET=E8_Pro_10K_funded.set`.

### Go-live checklist (tick each one on the first live day)
- [ ] **Server clock:** `timedatectl` shows `System clock synchronized: yes` (the EA's sessions and news times use this clock).
- [ ] **First trades:** on the phone app, every new trade has a **stop-loss** and its size is small (about 0.01–0.10 lot for $10K). A trade with no stop-loss or a bigger size: run `sudo systemctl stop kalpa-mt5`, close it on the phone and send Claude a screenshot.
- [ ] **One account only:** the EA runs only on this server and only on this one E8 account. Don't attach it in MT5 on your PC too, don't run it on a second E8 account, and don't trade this account by hand.
- [ ] **Real orders:** the presets set `inp_DryRun=false`, so it really trades. To pause it: `sudo systemctl stop kalpa-mt5` (open trades keep their stop-loss).

## Daily commands (on the server)

- `systemctl status kalpa-mt5`: is it running
- `journalctl -u kalpa-mt5 -n 50`: last 50 log lines
- `sudo systemctl stop kalpa-mt5`: stop the bot (open trades keep their stop-loss)
- `sudo PRESET=E8_Pro_10K_challenge.set bash setup_mt5_free_cloud.sh NEW_ZIP`: install a new EA version (asks for the login again, then restarts MT5)
- **Rebuilt EA (A376, 5 Dec 2026), demo only:** `sudo PRESET=Demo_Rebuild_10K.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`. It runs one strategy (buy limits on the 12-hour chart, about 3 trades a month). The E8 and The5ers presets are log-only now: do not use them on a paid account (`07-trading/research/validation/rebuild-ea-order-2026-12-05.md`).
- 54%-win variant (A387, same strategy with a 1R target, demo only): `sudo PRESET=Demo_Rebuild_10K_win54.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`
- 61%-win variant (A391, 0.7R target, demo only; lost about $50 at 0.01 lot over Dec 2024–Dec 2026): `sudo PRESET=Demo_Rebuild_10K_win60.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`
- Quant brain (A394, second demo account on its own server, demo only): `sudo PRESET=Demo_Brain_10K.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`. 19 strategies including M5/M15 scalping (A395). About 64 trades a week; backtest 46.8% wins, losing 0.066R a trade.
- Same brain at a 60% win rate (A396, demo only, not production grade): `sudo PRESET=Demo_Brain_10K_win60.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`. Target 0.5R: backtest 61.4% wins and still losing 0.069R a trade.
- Same brain at a 67%+ win rate (A398, demo only, not production grade): `sudo PRESET=Demo_Brain_10K_win67.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`. Target 0.3R: backtest 70.7% wins and still losing 0.072R a trade (break-even is 76.9%).
- **Session brain (A419, demo only):** `sudo PRESET=Demo_SessionBrain_10K.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`. Donchian H4 in Asia + London, 12h buy in all sessions, news drift in New York; 0.01 lot.
- **All-timeframes brain (A420, demo only, not for a prop challenge):** `sudo PRESET=Demo_AllTF_10K.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`. 12h, H4, H1, M30, M15, M5 and news; about 10 trades a week; backtest +21.8R a year with an 82R worst drop.
- **Final release v1.0.1 (A427, A431):** `Kalpa_Gold_EA_v1.0.1.zip` holds the EA and four presets: the E8 $10K and $100K presets (log-only) and their demo-check twins (`Demo_E8_10K_check.set`, `Demo_E8_100K_check.set`, same settings, sending orders on a demo opened with that balance). What it does and every number: `07-trading/ea/release/README-v1.0.1.md`.
- **"Everything" bot (A438, demo only):** `sudo PRESET=Demo_Everything_100K.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_everything_demo.zip` on a demo opened with $100,000 (on $10,000 at 0.30% most of today's signals are too wide to place; A439). `Demo_Everything_10K.set` is the $10,000 version.
- E8 rules with the session brain (A419, A422): `PRESET=E8_Pro_10K_brain.set`, or `PRESET=E8_Pro_100K_brain.set` on a $100K account. Both log-only (`inp_DryRun=true`) until two demo weeks match the simulator. Withdrawal simulation: `research/validation/funded-withdrawals-2026-12-06.md`.
- **Brain v3, the benchmark (A402/A403, demo only):** `sudo PRESET=Demo_BrainV3_10K.set bash setup_mt5_free_cloud.sh EA_XAUUSD_brain_2026-12-06b.zip`. 12h buy + Donchian H4 trend breakout, 0.01 lot. Backtest: about 76 trades a year, 36.8% wins, +0.143R a trade.

- **v1.1 demo (A463, 9 Dec 2026):** brain + volume profile + EMT + strong order blocks (ML gate not yet in the EA). Kit `Kalpa_Gold_Bot_v11_Kit.zip`: `sudo PRESET=Demo_v11_100K.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v11_demo.zip` (demo account only).
- **v1.2 demo (A443, 9 Dec 2026):** v1.1 + the ML gate inside the EA. Kit `Kalpa_Gold_Bot_v12_Kit.zip`: `sudo PRESET=Demo_v12_100K.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v12_demo.zip` (demo account only).
- **v1.3 FTMO 2-Step demo (A468, 10 Dec 2026):** v1.2 + the friend's enhanced M15 entry. Kit `Kalpa_Gold_Bot_v13_Kit.zip`: `sudo PRESET=Demo_v13_FTMO2Step_100K.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v13_demo.zip` (demo only; `Demo_v12_100K.set` in the same zip keeps the friend's entry off).
- **v1.4 news demo (A471, 11 Dec 2026):** v1.2 + 3 gold-news tone inputs for the ML gate (free GDELT feed, fetched on the server every 30 minutes by `kalpa-news.timer`; credit: The GDELT Project, https://www.gdeltproject.org/). Kit `Kalpa_Gold_Bot_v14_Kit.zip`: `sudo PRESET=Demo_v14_100K.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v14_demo.zip` (keep `news_tone.py` next to the script). Demo only. Trial 619 found no gain: the gate with news kept +187.7 R against +473.3 R for v1.2 (2017-2026), so `Demo_v12_100K.set` in the same zip stays the recommended one. Check the feed: `systemctl status kalpa-news.timer` and `tail -3 "/home/mt5/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Files/kalpa_news_tone.csv"`; without a fresh file the EA logs `news file not ready: 23 inputs` and behaves like v1.2.
- **Final kit (A472, 11 Dec 2026):** `Kalpa_Gold_Bot_Final_Kit.zip` holds one EA zip with three demo presets: `Demo_v12_100K.set` (**the final bot**: brain + volume profile + EMT + strong order blocks + ML gate), `Demo_v14_100K.set` (+ news tone) and `Demo_v15_All_100K.set` (everything on: + the friend's entry + news tone, FTMO 2-Step guards). Install the final: `sudo PRESET=Demo_v12_100K.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_final_demo.zip`. Replay 1 Nov-10 Dec 2026 at $100K, 0.30%: v1.2 +$1,052 (58 trades, 24 wins), v1.4 +$981, all-on +$690 (`research/validation/final-bot-replay-2026-12-11.md`). Demo only; not a promise of profit.

## A480 (10 Dec 2026): final v1.2 bot with E8 rails, kill switch and alerts

**Update the server without typing anything** (after the first manual run saved the MT5 login):
GitHub > Actions > `gold-bot-deploy` > Run workflow > preset `Demo_v12_E8rules_10K.set`. It builds the kit from the repo,
copies it over SSH and runs `sudo KEEP_LOGIN=1 PRESET=... bash setup_mt5_free_cloud.sh kit.zip`, then prints the status.
Needs, once: repository variable `ORACLE_HOST` (the server IP) and secret `ORACLE_SSH_KEY` (the private key file's text),
the same two the n8n deploy uses. The MT5 password never passes through GitHub.

**By hand** (PC, same as before): `scp -i ssh-key.key setup_mt5_free_cloud.sh Kalpa_Gold_EA_v12_E8.zip ubuntu@IP:~`, then
`ssh -i ssh-key.key ubuntu@IP` and `sudo PRESET=Demo_v12_E8rules_10K.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v12_E8.zip`.
Add `KEEP_LOGIN=1` to keep the saved login.

| Preset | Account | Orders |
|---|---|---|
| `Demo_v12_E8rules_10K.set` | free MetaQuotes demo, $10,000 | real demo orders, exact E8 settings |
| `E8_Pro_10K_v12_challenge.set` | E8 Pro $10K challenge | log-only until `inp_DryRun=false` (Akhil's step) |
| `E8_Pro_10K_v12_funded.set` | E8 Pro $10K funded | log-only until `inp_DryRun=false` (Akhil's step) |

**Kill switch:** `sudo kalpa-kill stop` (no new trades, pendings cancelled), `sudo kalpa-kill close` (also closes every bot
trade), `sudo kalpa-kill off`. The EA reads it every second. In MT5 itself: Tools > Global Variables, `KALPA_KILL` = 1 or 2.

**Alerts:** daily stop, floor hit, profit cap, suspensions, fatal errors, kill switch changes, 60-day idle warning.
They go to the MT5 phone app (Tools > Options > Notifications, your MetaQuotes ID) and to `MQL5/Files/kalpa_alerts.log`.
For Telegram: `sudo nano /etc/kalpa/telegram.env`, fill `TG_TOKEN=` and `TG_CHAT=`; a 1-minute timer sends new lines and
warns if the EA's heartbeat is older than 15 minutes on a weekday.
