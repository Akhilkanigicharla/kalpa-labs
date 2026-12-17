# Paper research desk (A486)

Idea from Akhil's reel of 12 Dec 2026 (three research agents for 5 names); he said yes the same day. Paper research for
his own use: not advice, no tips to anyone, no orders.

| Step | What | Where |
|---|---|---|
| 1 Facts | 4 times a weekday a GitHub Action writes the fact sheet | `.github/workflows/research-desk.yml` → `desk.py` → `latest.md`, `filings.json` |
| 2 Agents | three free-model agents read only that sheet: figures and filings, bull and bear points, trend facts | `00-hq/agents/recurring.json` keys `desk-*` (weekdays) |
| 3 Check | Vigil checks each note; a Claude sprint accepts or rejects it at the review gate | `python3 00-hq/agents/factory.py review b7` |

**Change the 5 names:** edit `watchlist.txt` (one NSE symbol per line) and push. Start list = the paper Alpha Brain's
last recorded picks (30 Oct 2026).

**Sources (checked 12 Dec 2026).** Prices, company figures and the next results date: Yahoo Finance through yfinance
(worked from GitHub's servers). Company filings: the NSE's own public RSS feeds (announcements 212 items, results 3,
board meetings 0 on a Saturday). Yahoo headlines were refused from GitHub's servers, so news = official filings only.

**Limits.** The NSE feed holds only the latest ~200 filings of all companies, so a filing made between two runs on a busy
day can be missed. No analyst reports, no X/Twitter (login needed, not allowed). GOLDBEES is a fund: no company filings.
The agents may not say buy or sell; the trend agent may not use the failed "momentum reset" rule (A485).
