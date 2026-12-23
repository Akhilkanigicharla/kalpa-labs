# Gold bot handover (22 Dec 2026, from the "Learn from the best gold bots" thread)

## Live now
- Demo account (MetaQuotes-Demo, Oracle VM 129.225.86.248) runs **v1.9** since 22 Dec 09:51 UTC (3:21 PM IST),
  preset `Demo_v19_wildgold_10K.set`. Before that: v1.8 from 08:20 UTC, v1.7 before that.
- v1.9 = v1.8 + wild-gold skip: Donchian H1 and Pullback M15 are skipped when D1 ATR14 / its 100-day median > 1.5
  (`inp_WildGoldCut`, `CMixEngine.mqh` `WildPass`). Compiled on the server 09:31 UTC, 0 errors.
- **v1.9 code is only on branch `research/best-gold-bots` (PR 133), not on main.** It was deployed with
  `gold-bot-deploy.yml` run from that branch. A deploy from main today would put v1.8 code back. Merge PR 133 (needs
  Akhil's yes) before the next deploy from main.
- Roll back to v1.8: run `gold-bot-deploy.yml` with preset `Demo_v18_noemt_10K.set`.
- First v1.9 trades, 22 Dec 10:00 UTC: Donchian H4, Donchian H1 and Volume profile H1 SELL (0.01 lot each); H1 and
  VP closed at 11:15 UTC for -$2.96 and -$3.06. Donchian M30 skipped twice by the min-lot rule (its $23 stop at 0.01 lot
  risks more than 2x its $10.32 budget). The spread gate closed 24 times. Balance $9,830.51 before these trades.
- Read-only server check: `.github/workflows/gold-grstyle-check.yml` (on the branch; dispatch it with
  `--ref research/best-gold-bots`): preset, today's signals, skip reasons, terminal journal.

## Research results (all in `07-trading/research/validation/best-bots-ideas-2026-12-19.md`, sections 1-11)
2017 to Dec 2026, fixed $10K, double costs, walk-forward:
- v1.8 $9,111, worst drop $2,987, 4.65 trades/day, 38.1% green days, worst day -$188.
- v1.9 $9,498, same drop, 4.52/day, 38.5% green days. Random skips of the same size matched it 1 time in 20.
- Ensemble brain (competition-winner methods) 40.6% green days, drop $2,341, but $6,259.
- Every ML brain that skips or sizes trades (A513-A518) earned less than v1.8. Gold Reaper rebuild (KalpaGRStyle)
  matches its live weeks but loses 2016-2024 after costs.
- 23 Dec, A552: the reel's 4H/1H/15M/5M top-down check as ML-brain inputs and filters (draft PR 214,
  `research/topdown-brain-2026-12-23.md`): nothing beats v1.9; the 4H EMA50 switch is the one to re-check with 2027 data.
- Inventory of all 66 resources Akhil shared: `gold-resources-inventory-2026-12-22.md`.
- Competition winners' methods: `competition-winners-2026-12-22.md`.

## Open
1. Merge PR 133 (Akhil's yes). Its failing checks (engineering CVE scan, kit-addons, site-taps, hygiene secret scan)
   come from files it does not touch; comments on the PR explain each.
2. Weekly v1.9 vs replay comparison: `gold-demo-daily.yml` uses the v1.7 replay as yardstick; switch it to v1.9.
3. KalpaGRStyle stays off the demo (Akhil chose to improve the brain instead, 22 Dec).
4. Ideas not yet tested: market-context inputs (DXY, US yields, silver) from the competition research; the ensemble
   brain only as a sizing input; MSNR session models; Turtle rules on XAUUSD.
