# Gold learning loop (A630)

Akhil, 25 Dec 2026: "Does our gold quant and brain continuously develop them selves by reading books and white papers and
quant strategies ... if not prepare that whole setup". It runs on free GitHub machines, without Claude, for the demo only.

**Read → build → judge → shadow → demo → learn**, every run (`.github/workflows/gold-learn.yml`, six starts a day):
1. `reader.py` reads new arXiv papers, public-domain trading books (before 1929, a stretch at a time), MIT/Apache/BSD GitHub projects and openly
   licensed Hugging Face pages. Text is never run, never kept: only title, link, licence and the rules drawn from it.
2. `builder.py` asks a free model for up to 3 rules a text in the fixed template of `spec.py`. A model can only pick from the menu.
3. `judge.py` tests each rule minute by minute (`rules.py`, `sim.py`, `market.py`) with double costs and Akhil's rule. The machine also mixes
   about 1,500 rules of its own a run. All are counted.
4. `ladder.py` moves rules by fixed limits; `report.py` writes the day's page.

Results live on the branch `gold-learn` (`latest.md`, `days/`, `trials.csv`, `sources.csv`, `ladder.json`, `shadow-trades.csv`, `mistakes.csv`), not in main.

## Limits (fixed before any result; `locked.json` holds the fingerprint of `judge.py` and `ladder.py`)
| Step | To move up | To be dropped |
|---|---|---|
| Learning years 2010-2017 | 150+ trades, profit factor 1.10+, 5 of 8 years up, beats 95 of 100 random copies, 60% of the rules one step away also win, weekly t 2.0 (read) or 4.0 (machine's own mix) | anything missing |
| Unseen years 2018-2024, ONE look a rule, 5 looks a day | 100+ trades, profit factor 1.10+, 5 of 7 years up, worst stretch under 25R, 2025-26 not losing, random copies and neighbours again, chance of luck under 10% ÷ number of looks so far | anything missing; luck under 5% but over the mark = shadow run only ("watch") |
| Shadow run on live prices, no orders | passed: 20 trades, not losing. Watch: 60 trades, +5R, t 2.0 | -6R, or 120 days without proof |
| Demo, 0.01 lot, at most 3 learned rules, 0.50% open risk together | stays | -5R; or losing after 20 trades; or one loss over 1.5R |
| Real money | never from here: only Akhil's own new ask | |

A dropped rule never comes back. Dropping a rule stops new trades only; an open trade still ends by Akhil's rule (its stop, or a close in profit).

## Hand-over to the EA (gold bot task)
`demo-candidates.json` (format 1) lists the rules to run now: `key`, `lot`, `spec`, `stage`, and `dropped` keys to stop. The EA names such a setup
`learn <key>`, so its closed trades come back through the log into `learned.json` and the limits above act on real demo results.
Clock: New York + 7 h. Signals on closed bars, entry at the next minute, one open trade a rule. Until the EA reads the file, nothing here trades.

## Known limits
- Live prices for the shadow run are COMEX futures moved onto spot by the usual gap: close, not the broker's own.
- The unseen years were used by earlier hand-made tests of other rules; the shadow run is the only truly new data.
- `sim.manage` is a copy of `research/gq_sim.py` (branch gold-quant-brain); when that merges, import it instead.
- `mistakes.csv` (every closed demo trade with its result and the facts at entry) is the file the final brain's weekly retrain can read. The branch is public, so the book stands there locked, as `mistakes.csv.enc`; a job that holds the server's key opens it with `ops/private_file.sh open`.
- To move the loop to an own server: the same five commands from `loop.py`'s header in a timer.
