# Ledger Peaks app spec (rebuild, 23 Dec 2026)

Source: `06-finops/app/` (shipped at `https://kalpalabs.dpdns.org/ledger-peaks/` by `00-hq/launch/stage_apps.sh`).
Server: `00-hq/site/netlify/functions/lp-prices.mjs`, `lp-pack.mjs` (+ `_ledgerpeaks/`). Research: `research/ledger-peaks-research-2026-12-23.md`.

## What a paying buyer gets
- **Free, instant X-ray (no sign-up, no upload):** drop one or more AI usage exports; a Web Worker parses them in the
  browser and shows cost per model, feature and customer, a daily trend, anomaly flags, a month-end forecast, what-if
  model switch, batch and prompt-cache savings computed from their own rows and live public prices, and a PII risk scan.
  Export CSV (FOCUS-style columns) and a printable PDF report.
- **Audit pack, ₹4,999 India (Razorpay) / $299 abroad (PayPal; Akhil's 22 Dec price, $149 proposed):** unlocks in the same
  page after payment. The pack text comes from the server only after the signed unlock is checked; the browser fills it
  with the buyer's own numbers: guardrails policy set (AI use, model change, spend budget and alert, prompt and PII
  handling, incident), evidence pack mapped to NIST AI RMF 1.0 functions and ISO/IEC 42001:2023 clauses with "not a
  certification" on every page, EU AI Act date table, and a 30-day monitoring setup guide using free self-hosted LiteLLM
  or Langfuse. Optional review call: an email to support (no calendar account needed).

## Real-time integrations
1. Live prices: `GET /ledger-peaks/api/prices` fetches LiteLLM's MIT price file and OpenRouter's public models API on the
   server, normalises them (`06-finops/src/feed/normalise.mjs`), caches 12 h in Netlify Blobs, and returns the table with
   `as_of`. The app shows the bundled dated `data/prices.json` at once, then swaps in the live table when it arrives.
2. Daily price snapshot: `.github/workflows/lp-prices.yml` runs the same normaliser and commits a dated `prices.json`
   (the fallback and the record of what prices a report used).
3. Live preview as files are added: progress per file (rows read, %), each file's detected format shown, results update
   with every file; filters and what-if sliders recompute instantly in the worker.
4. Autosave: settings (currency, harness cost, masking, filters, what-if targets) persist in localStorage; the parsed
   dataset is kept only in memory (privacy), with a "Clear all" that has Undo for 6 s.
5. Server-verified unlock: `/apps/api/unlock` (existing checkout) and `/ledger-peaks/api/pack`; restore by payment ID.

## Screens and states
Hero + privacy promise · Drop zone (empty, drag-over, reading with progress, partial errors per file, done) · Sample data
button · Dashboard: KPI row (total, cost/request, unattributed %, forecast), trend chart, model table, feature and customer
tables (sortable, top 50 + "show more"), anomalies, savings what-ifs, PII scan, data quality (skipped rows with reasons,
unpriced models) · Export · Pack (locked: price, what's inside, pay buttons, restore; unlocked: downloads) · FAQ · Footer
with Privacy, Terms, Refunds, support email, copyright. Skeletons while the worker runs; every error says what to do next.

## Rules
- Never claim "compliant" or "certified"; never show a savings % that is not computed from the buyer's rows.
- No innerHTML with file data (textContent only); CSP `script-src 'self'`, `worker-src 'self'`, `connect-src 'self'`.
- Caps: 50 MB per file, 20 files, 2,000,000 rows; prompt text fields are never read except by the PII scan, which keeps
  counts and the column name, never the value.
- Customer ids are masked in reports by default with an HMAC under a key made fresh in each tab.
- Admin: no customer accounts (no sign-in); sales and refunds are in the existing app checkout and the payment dashboards.
  Off switch: catalog `on_sale` and `LP_PACK_ON` env.
- Deliberate exception to anti-clone row 1: the free X-ray runs in the browser because "your data never leaves your
  device" is the product; the paid pack content stays on the server.
