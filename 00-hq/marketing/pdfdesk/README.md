# PDF desk (Stirling PDF for the marketing team)

From Akhil's 22 Dec 2026 reel of free GitHub repos. Why Stirling PDF and not the others: `00-hq/research/reels-2026-12-22-dialbridge-five-repos.md`.

| Job | Who uses it | What comes out |
|---|---|---|
| `carousel` | Chitra/Rekha slides | one PDF, a page per slide, "Kalpa Labs n/total" numbers, compressed: a LinkedIn document post |
| `sample` | lead magnets for kits and guides | first N pages (1-20) with a "FREE SAMPLE · kalpalabs" watermark, compressed |
| `stamp` | sold PDFs (kits, notes) | "Licensed to <buyer> · <order>" on every page, so a shared copy shows whose it was |

```bash
docker run -d -p 8080:8080 -e SECURITY_ENABLELOGIN=false stirlingtools/stirling-pdf:latest-ultra-lite   # or the Oracle box
STIRLING_URL=http://localhost:8080 python3 00-hq/marketing/pdfdesk/pdfdesk.py sample kit.pdf --pages 3 --out out/sample.pdf
python3 00-hq/marketing/pdfdesk/test_pdfdesk.py      # offline; live checks too when STIRLING_URL is set
```

- Free runner: `pdf-desk.yml` (pull requests run the tests; a manual run makes a sample or carousel artifact). The repo is
  public, so artifacts are seen by signed-in GitHub users: only public material, and **never `stamp`** there (buyer data).
  `stamp` runs on the private Oracle box.
- Client: standard library only, retries 429/5xx with backoff, 120 s timeout, 50 MB cap, checks every answer is a PDF,
  cleans watermark text (one line, 80 characters). Only Stirling's open-source endpoints; no Pro/Enterprise features.
- Stirling PDF: open-core, MIT core (keep its notices if we ever ship its code). Image pinned by digest in the workflow
  (3.6.2-ultra-lite, about 1 GB). Nothing here posts anything; posts still go through the swarm's legal check and Akhil's tap.
