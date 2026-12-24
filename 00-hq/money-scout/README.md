# Money scout (A583)

Kalpa's own loop for finding ways to earn, worldwide, and getting better at it from real results.
Akhil, 23–24 Dec 2026: "our agent need to come up with ideas like this to earn money … for self improving",
"not real time users needs all the things use all the agents", "What about existing one".

## The loop (every 30 minutes, free tools and free models only)

1. **Read** public sources through their own APIs: GitHub (new repos with fast stars), Hacker News (Show HN, revenue posts), dev.to,
   Reddit (SaaS / side-project subs; it refuses GitHub runners, so it is a note until a free route is found), Hugging Face Spaces, arXiv, and Akhil's reel notes (`00-hq/research/reels*.md`).
   A source that refuses is a note, never a crash. Reading time per source follows what it has produced (`score.budgets`).
2. **Name** each find as an idea card with the Trend scout and Idea generator roles (free models via `agents/runner.py`).
   The model only names the idea; numbers, prices and links from a model are thrown away (`cards.py`).
3. **Check** every link in code: placeholders, internal hosts (the old backlog cited `internal.kalpa.com`, which does not exist),
   addresses that don't resolve and dead pages never count (`score.link_ok`).
4. **Score** in code, 0–100: demand, quoted revenue, competition, cost (paid APIs score 0), fit to a Kalpa world, proof
   (3 sources that open). Kalpa rules block an idea outright (trading signals, gambling, adult, scraping private data …);
   copyleft code is "idea only" (`score.py`, weights in `config.json`).
5. **Research** (Market validator): ideas that score well but stand on fewer than 3 independent sites get a search for
   more (GitHub + Hacker News, only results that share most of the idea's words, links opened in code), once a day each.
6. **Hand off** ideas with proof and score ≥ 55 to the stage-gate pipeline (`agents/org/pipeline.py`): G0 signed by the R&D gate,
   G1 by the fact-checker with the links, then five tasks: Revenue modeller, FP&A (Ganit), Legal (Vidhi), Experiment designer
   and the world's product manager. Score ≥ 70 also sends a card to Akhil's private Telegram chat with **Build** / **Skip**.
7. **Build** only on his tap: G2 is signed, the Prototype engineer (Forge) gets the build task, and the world's 30-day sales
   are recorded as the baseline.
8. **Measure** after 14 days: sales went up = won, otherwise lost. The result is stored as a lesson every agent reads
   (`agents/memory.py`), and the score weights learn from it (`score.learn`, bounded and normalised).

Nothing is posted, bought, signed up for or sent to anyone outside. New products, public posts, spending, accounts and legal
sign-off stay with Akhil.

## Existing ideas and products

- `scout.py recheck` goes through every idea already in `agents/org/ideas.json`: fake links are removed, items promoted on
  them are put on hold in the pipeline, process/reliability items go to an internal list, money ideas without sources are
  searched for real evidence and rescored. It prints the counts: kept, fixed, dropped.
- `scout.py products` writes `products.md`: each product's sales in 30 days, buy page, grade, blockers and the best
  outside ideas that fit it (fed to the product rebuild work).

## Files

| File | What |
|---|---|
| `scout.py` | the loop (`run`, `recheck`, `products`; `--dry-run` saves and sends nothing) |
| `sources.py`, `cards.py`, `score.py` | reading, naming, link checks, scoring and learning |
| `existing.py` | old ideas and product scores |
| `ms_taps.py`, `taps.json` | Build / Skip taps (saved by the marketing autopilot's Telegram poll) |
| `board.py` → `board.html` | the white board page from `00-hq/status/money-scout.json` |
| `report.py` | the ranked list as markdown (job summary) |
| `test_scout.py` | 44 offline checks |

Clock: `n8n-oracle/kalpa_timer.py` starts `money-scout.yml` at :15 and :45; a new reel note starts it at once.
