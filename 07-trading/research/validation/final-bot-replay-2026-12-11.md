# A472: "combine all, give me the best": the four demo bots replayed 1 Nov to 11 Dec 2026

Asked by Akhil, 11 Dec 2026 00:50 IST.

## 1. Rules, written before the run

**What is replayed.** Trades entered from 1 Nov 2026 to the end of the data (10 Dec 21:12 server time = 11 Dec 00:42 IST),
one lower-timeframe trade at a time, spread $0.20, open trades marked at the last price. Money at $100K and $10K, 0.30% risk.
Prices: broker spot to 4 Dec, then Yahoo GC=F 1-minute bars minus the measured futures-spot gap (`research/stitch_recent.py`).

| Bot | What is on |
|---|---|
| v1.2 | brain + volume profile + EMT + strong order blocks + ML gate (23 inputs, the EA's exported model) |
| v1.3 | v1.2 + the friend's M15 entry (24 h exit, 2 a day) |
| v1.4 | v1.2 with the news-tone ML gate (26 inputs, the EA's exported model) |
| All | v1.3 + the news-tone ML gate: every idea that is in the EA, switched on |

**How the best is chosen: not from this replay.** Six weeks is about 30 to 60 trades; the order of four bots over so
few trades is mostly luck, and picking the winner of it would be curve fitting. The final bot is the one the long
tests chose (2009/2012 to 2026, rules written first): the ML gate passed on five firms (A442), volume profile passed on
four (A451), strong order blocks did no harm (A462); the friend's entry failed three of five firms (A468), the news tone
failed (A471), the selector brain failed (A469). So **final = v1.2**, unless this replay shows a bug.
The replay is a report of what each bot would have done, nothing more. No setting is changed after seeing it.

**"Combine all".** A preset `Demo_v15_All_10K/100K` (= v1.3 preset + `inp_MixMLNews=true`) is added so the
all-on bot can be run on a demo. No EA code changes. Trial count stays 619 (no new idea is tested).

## 2. Results

(filled after the run)
