# Handover, 19 Dec 2026

Each team adds its own section. Not legal advice; Akhil decides anything public.

## Marketing (swarm, 19 Dec 2026)

Runs on its own, with no Claude: `agents.yml` (free models: the queue run, Vigil, `swarm.py advance`, `team_watch.py` legal) and
`promo-autopilot.yml` (Post/Skip cards and posting after Akhil taps). Nothing posts without his Post tap.

Done and merged on 18-19 Dec:
- PR 117: 26-agent team v3 plus ML (hook scorer, timing bandit, trend radar, A/B).
- PR 121: campaign cards so the judge sees the product facts.
- PR 136: legal reads only whole packs, and a failed legal review is retried once.
- PR 142: Map Story and PinVeil launch campaigns (`"prelaunch": true` in products.json, facts in `00-hq/marketing/launch/`).
  Launch posts write LINK_HERE, name no prices and wait until each product passes the production-grade check.
  Lens now runs the queue's own lint before legal.
- PR 145: legal checks the site-wide details once per pack (SITE-WIDE block pointing to /terms), not in every post.
  Sources are in `00-hq/research/legal-social-posts-2026-12-19.md`. Also adds the autopilot `bio` action.

State at 10:35 UTC, 19 Dec:
- Tips campaign M-tips-b3-2026w51 stopped after 2 legal reviews (the old per-post rule). Leave it; w51b covers the same topics.
- M-tips-b3-2026w51b gets a queue-lint rewrite (copy-r3), then legal.
- M-b3-tracker-2026w51 round 2 is being written, then legal under the new scope.
- M-b8-map-story-launch and M-b8-pinveil-launch start on the next agents run after PR 142.
- Telegram channel description: the `bio` action was dispatched at 10:3x UTC (promo-autopilot run 50476410106).
  Check that the run printed "added the terms page link". If it says the bot can't change the description, the bot
  needs the "change channel info" admin right (Akhil, in Telegram).

Left to do (no Claude needed unless something fails):
1. Watch for packs reaching Akhil's Post/Skip queue: autopilot status, or the outbox in `00-hq/knowledge/marketing/outbox.json`.
2. When Map Story or PinVeil goes live: set `link`, `grade: pass`, `checked_at` and `evidence` in products.json after the
   production-grade check. The queue then fills in LINK_HERE and offers the launch posts.
3. PinVeil prices are not approved: launch posts name none. Map Story prices sit only on its page (PR 139, open).
4. Legal cap is 4 reviews a day (IST). On 19 Dec legal.json shows 6 tasks with that day's date; worth a look.
5. Working notes: `/mnt/project-files/.task-notes/cmsg_01RnpDjgRqoxNGUMzd4qz4rQURnf5zbC8ijMApkD6Aq5Kq/working-notes.md`.

## Gold bot

**State (19 Dec, 10:30 UTC).** v1.7 runs on the MetaQuotes demo on the Oracle VM (129.225.86.248, service `kalpa-mt5`,
one terminal, one chart, preset `Demo_v17_stack_10K.set`). Nothing on the server or the demo account was changed today.
All research is on branch `research/best-gold-bots`, PR 133 (all checks green, mergeable):
- Gold Reaper rebuilt from its public trades as **KalpaGRStyle** (`07-trading/ea/kalpa_gr_style/KalpaGRStyle.mq5` + `.ex5`,
  compiled 0 errors 0 warnings, demo-only by default, 0.30% risk, magics 770100-770106). It matches Gold Reaper's live
  weeks (PF 2.03) but loses after costs 2016-2024 (PF 1.07 then 0.98).
- ML brains with every finding (A513, A514, A514b): none beats v1.8 out of sample 2017 to Oct 2024 at double costs.
  v1.8 $4,062; best brain $1,222 (0.8 trades a day). Write-up: `07-trading/research/validation/best-bots-ideas-2026-12-19.md`.
- Akhil said "Run it on demo" for KalpaGRStyle (4 weeks). Open question to him: same account or a separate demo
  account. **Do not attach until he picks.** Gold is closed until Monday.

**Why the choice matters.** v1.7's day stop (`CGuardCoordinator.mqh` ~line 507) closes all its trades and stops for the
day when the whole account's equity or balance is 1.5% below the day base (about $147). KalpaGRStyle's losses on the
same account count toward it. v1.7's own magics are 20260522 + mix range, so it never touches 770100-770106.

### Option 1: same account (suggested)
1. KalpaGRStyle inputs for this option: `InpRiskPct=0.30`, `InpDayLossPct=0.5` ($50), `InpOpenRiskCapPct=0.6`,
   `InpDemoOnly=true`. Worst KalpaGRStyle-only day is then about $110, under v1.7's $147 stop.
2. Copy `KalpaGRStyle.mq5` and `.ex5` to `MQL5/Experts/KalpaGRStyle/` on the server (owner `mt5`) and compile with
   MetaEditor as `setup_mt5_free_cloud.sh` does for EA_XAUUSD (lines ~170-200).
3. Make the second chart: copy `MQL5/Profiles/Charts/Default/chart01.chr` (MT5's own file for the v1.7 chart) to
   `chart02.chr`, give it a new `id`, keep `symbol=XAUUSD` and H1, and replace its `<expert>` block with
   `name=KalpaGRStyle`, `path=Experts\KalpaGRStyle\KalpaGRStyle.ex5`, the same `expertmode` as chart01, and an
   `<inputs>` block with the values in step 1. Do not edit chart01.chr or `C:\kalpa_start.ini`.
4. Restart only on a weekend or when v1.7 has no open trade: `sudo systemctl restart kalpa-mt5`.
5. Check: the EA log in `MQL5/Logs` shows `KalpaGRStyle` initialised on XAUUSD,H1 with no "real account" refusal, and
   v1.7's `EA_XAUUSD_log.txt` shows its normal INIT line.
6. Keep it after redeploys: `setup_mt5_free_cloud.sh` deletes `Profiles/Charts/*/chart*.chr` on every deploy
   (line ~365). Add a step after that line that puts chart02.chr back, or the next v1.7 deploy removes KalpaGRStyle.

### Option 2: separate demo account
1. Akhil opens a free MetaQuotes demo account ($10K, same server as now) and logs in on his laptop (logins don't
   work on his phone). The password is typed only on the server.
2. Second portable MT5 copy in its own folder (for example `C:\MT5-GR`), its own ini with that login and
   `[StartUp] Expert=KalpaGRStyle\KalpaGRStyle`, `Symbol=XAUUSD`, `Period=H1`, and its own systemd unit
   (`kalpa-mt5-gr`), on Xvfb :99.
3. Memory risk: the VM has 952 MB and was already using 547 MB of swap on 19 Dec. Watch `free -m` for a day. If v1.7
   slows down, stop `kalpa-mt5-gr` first.
4. KalpaGRStyle keeps its tested limits here (1.5% day stop, 2% open risk), since it can't affect v1.7.

### Weekly comparison (either option)
Extend `.github/workflows/gold-demo-daily.yml` (read-only, Fridays go to Telegram): read deals for magics
770100-770106 (KalpaGRStyle) beside v1.7's, and report per week trades, win rate, profit, PF and worst drawdown for
each, plus KalpaGRStyle against its replay (`07-trading/research/validation/final-bot-*`). Stop after 4 weeks.
Option 1 note: v1.7's numbers can change on days KalpaGRStyle loses, because they share the day stop.

### Rules that still hold
Demo only, no real money. Nothing goes on the demo without Akhil's yes (he gave it for KalpaGRStyle; the account
choice is still his). Don't change v1.7's preset or settings.

**ML brain retrain through Dec 2026 (19 Dec, 10:35 UTC).** The size-weighted brains (A514b, `meta_brain_v2.py`) already
retrain every quarter on all data up to 11 Dec 2026, scored only on later trades. 2017 to Dec 2026 at double costs:
v1.8 $9,111, 4.65 trades a day, drawdown $2,987; best brain (v1.8 + LightGBM return) $3,043, 0.75 trades a day,
drawdown $1,287; all strategies + weighted logistic $2,964, 1.98 a day, drawdown $1,612. The brains cut drawdown but
earn about a third as much, so the rule "ship only if it beats v1.8 on profit and drawdown" fails: nothing shipped,
demo unchanged. Next idea if wanted: use the brain only to size trades (0.5x-1.5x), never to skip, so the trade
count stays at v1.8's.
