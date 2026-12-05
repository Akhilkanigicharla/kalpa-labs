# A388: backtest on the broker's own data, 2004–2026 (5 Dec 2026)

Akhil (5 Dec 2026): "Do real data back testing."
Reading taken: run the bot that came out of A386/A387 on price bars that come from his own broker's server
(MetaQuotes-Demo) and nothing else, for as long a history as that server has, with every setting frozen.
Other reading (MT5's own Strategy Tester on the server) cannot be done from here: there is no MT5 terminal in
this cloud workspace. It stays the final check and is noted as the next step.

## 0. What is run, fixed before any result
Data: Hugging Face `bnq-ii/MT5_MetaQuotes-Demo_XAUUSD`, 5-minute bars exported from the MetaQuotes-Demo server,
June 2004 to 4 Dec 2026 (no licence stated; analysis only, not redistributed). Its 2026 one-minute bars already
reproduced Akhil's 9 live trades to the cent (A384). Checked first: bars per year, and its clock against our
other source in one summer and one winter month.
Simulator: `research/live_gates.py` unchanged, fed 5-minute bars instead of 1-minute (fine for a 12-hour
strategy: entries and exits are timed to 5 minutes). Live gate rules, $0.20 spread, no commission; stress cost
$0.40 spread + $0.20 a trade. News: our event file starts in 2009, so 2004–2008 has only the ISM/ADP rule dates.
Settings, all frozen from A386/A387: fresh_v long 12h, live-EA order handling, targets 2R, 1R and 0.75R.
Reported: whole period; 2004–2008 (data no test here has used: the holdout); 2009–2017; 2018–2026; every year;
the worst peak-to-valley drop in R; and 2009–2026 beside the earlier source's result for the same years.
No tuning and no new trials (3 settings already counted). Read-out agreed beforehand: a holdout above zero
supports the strategy; a holdout below zero weakens it, and the report says so plainly.
Research only, not investment advice.
