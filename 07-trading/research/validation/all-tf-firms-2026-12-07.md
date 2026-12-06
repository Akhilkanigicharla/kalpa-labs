# A438: the all-timeframes brain on every prop firm, with a one-at-a-time rule (rules written before any result)

Akhil, 7 Dec 2026 (01:19): "fix all the time frames and fix the brain and ml and quantitative final bot". Research only, not investment advice.

## 0. Rules

**The gap this closes:** A435 compared firms for v1.0.1, v1.0.1 + Williams and the trailing 12h buy, but not for the all-timeframes brain (A420: 12h, H4, H1, M30, M15, M5, news). The lower timeframes failed on E8 (A420, A422), largely through E8's 2% daily profit cap and clustered losses; FTMO and The5ers have no daily profit cap.

**The fix tested (aimed at clustered losses):** "one lower-timeframe trade at a time": an H1, M30, M15 or M5 signal is skipped while another H1/M30/M15/M5 trade is open (any side). 12h, H4 and news trades are unaffected. Applied to the trade list before the simulator, so the simulator itself is unchanged.

**Brains:** all-timeframes brain (A420 weights) with and without the one-at-a-time rule; also v1.0.1 + Williams + the lower timeframes with the rule ("everything") as the combination Akhil asked for.
**Firms and risks:** the A435 simulator and firms (E8 Pro, FTMO 2-Step, FTMO 1-Step, The5ers Hyper Growth, The5ers High Stakes), 0.30% and 0.50%, $10K, starts monthly Jan 2010 to Nov 2023, 3 years. 3 brains x 5 firms x 2 risks = 30 settings, trials 561 to 590.

**Pass rule:** a setting passes if it loses at most 10% of starts with nothing paid AND pays more on average than the best A435 setting on the same firm and risk with no more than 10% lost (the bar for that firm and risk). The overall pick is the passing setting with the highest mean paid.

**What ships:** the EA already trades every member (and the Williams breakout). A pick earns one demo preset with exactly its members, weights and risk (demo only), and its firm noted in the header; a firm preset waits for demo weeks. No pick: nothing changes.
