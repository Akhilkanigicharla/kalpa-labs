# Ledger Peaks app spec (rebuild, 23-24 Dec 2026)

Source: `06-finops/app/` (shipped at `https://kalpalabs.dpdns.org/ledger-peaks/` by `00-hq/launch/stage_apps.sh`, only with
`LEDGERPEAKS_LIVE=1` after Akhil's go). Server: `00-hq/site/netlify/functions/lp-prices.mjs`, `lp-pack.mjs` (+ `_ledgerpeaks/core.mjs`).
Research: `research/ledger-peaks-research-2026-12-23.md`. Local copy as served: `python3 06-finops/site/build.py` -> `site/_dist/`.

## What a paying buyer gets
- **Free, instant X-ray (no sign-up, no upload):** drop up to 20 usage exports (50 MB each). A module Web Worker parses them
  in the browser (9 formats auto-detected: OpenAI, Anthropic API + Console CSV, Azure OpenAI cost export, AWS Bedrock CUR and
  invocation logs, Google Vertex/Gemini billing, OpenRouter, LiteLLM, Langfuse, generic CSV/JSON) and shows: total, cost per
  request (with other monthly AI costs if entered), unattributed share, month-end forecast with range (low confidence under
  30 days); daily cost chart with spike days (robust z-score) and what drove each spike; cost by model, feature and customer
  (sortable, top 10% share); what-ifs from their own rows and live list prices: same tokens on another model, batch share,
  prompt-cache hit rate (only rows that reach the provider's minimum prefix); personal-data risk scan (counts and columns
  only); data quality (skipped rows with reasons, unpriced models, bill vs list reconciliation). Exports: FOCUS-style usage
  CSV, summary CSV, PDF through the browser's print. Sample data button (45 days of a made-up SaaS).
- **Audit pack, ₹4,999 India (Razorpay) / $299 abroad (PayPal; Akhil's 22 Dec price, $149 proposed):** off sale in
  `catalog.json` until Akhil's go. After payment the pay page saves the signed unlock; the page sends it to
  `/ledger-peaks/api/pack`, which checks it (signature, not refunded) and returns the pack text. The browser fills it with the
  buyer's own numbers, company, owner and budget (autosaved): 18 controls mapped to NIST AI RMF 1.0 and ISO/IEC 42001:2023
  with the X-ray evidence for each, five guardrail policies, EU AI Act dates after the AI Omnibus, and a 30-day monitoring
  setup with free self-hosted LiteLLM or Langfuse. "Not a certification" on every page. Download as Markdown or save as PDF.
  Optional review call: an e-mail to support (no calendar account needed). Restore on any device with the payment ID.

## Real-time integrations
1. Live prices: `GET /ledger-peaks/api/prices` fetches LiteLLM's MIT price file and OpenRouter's public models API on the
   server, normalises them (`src/feed/normalise.mjs`), caches 12 h in Netlify Blobs; a broken source never wipes prices.
   The page shows the bundled dated `data/prices.json` at once ("Dated prices ... as of"), then swaps in the live table ("Live").
2. Daily snapshot: `.github/workflows/lp-prices.yml` writes the dated `prices.json` (commits only when a price moved, or weekly).
3. Live progress per file (reading, parsing %, recognising columns, PII scan), results update with every file; filters,
   currency, sliders and model picks recompute in the worker at once.
4. Autosave: settings and pack fields in localStorage ("Settings saved on this device"); usage data only in memory.
5. Server-verified unlock and restore through the existing app checkout (`_apps/pay-core.mjs`); a refund closes the pack.
6. Online/offline banner; leaving the page with an X-ray on screen asks first.

## Screens and states
Hero + privacy promise · Drop zone (empty with sample button, drag-over, reading with progress bar, per-file error with what
to do, done) · Skeleton while the first file runs · Dashboard: filters toolbar, KPI row, chart (hover/tap/arrow keys),
spikes, model/feature/customer tables, what-ifs, PII, data quality, exports · Remove file / Clear all with 6 s Undo ·
Pack: locked (price, contents, pay buttons by region, restore form with validation), checking (skeleton), open, refunded,
paused, busy, offline, failed (each with a next step) · FAQ · Footer (Privacy, Terms, Refunds, Cookies, support e-mail, city
only). Light and dark (toggle, saved). 44 px taps, tap ripple (`/tap.js`), motion off under prefers-reduced-motion.

## Rules
- Never claim "compliant" or "certified"; never show a savings % not computed from the buyer's rows (tests check both).
- textContent only (no innerHTML anywhere in the app); `/ledger-peaks/*` CSP: script, style, worker and connect 'self' only.
- Caps: 50 MB per file, 20 files, 2,000,000 rows; prompt text is read only by the PII scan, which keeps no value.
- Customer IDs masked by default on screen and in exports (HMAC under a key made fresh in each tab).
- Admin: no customer accounts; sales, refunds and restores live in the existing app checkout. Off switches: catalog
  `on_sale`, env `LP_PACK_ON=no`, repo variable `LP_PRICES=off`, and `LEDGERPEAKS_LIVE` for the whole page.
- When the pack goes on sale, also remove the "Opens for sale soon" line in `app/index.html` (it is static).
- Deliberate exception to anti-clone row 1: the free X-ray runs in the browser because "your data never leaves your
  device" is the product; the paid pack text stays on the server.

## Tests
`node --test 06-finops/tests/js/*.test.mjs` (engine, feed, PII, view) · `node 06-finops/tests/js/dom_smoke.mjs` (whole page in
jsdom) · `node --test 00-hq/site/tests/ledgerpeaks.test.mjs` (server) · `pytest 06-finops/tests/test_site.py test_app_ui.py`
(SEO, CSP, wording; Playwright at 390 px light + dark, CI) · `eng_check.py b6`, `launch20.py`, `polishcheck.mjs`, `vibecheck.mjs`.
