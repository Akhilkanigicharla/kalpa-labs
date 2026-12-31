# Runbook: Kalpa QR Pro (b8)

For the company brain and any session on call. Plain steps; every step that changes something live waits for Akhil's yes
("Keep my tap": the brain never deploys, merges or switches off a customer's code by itself).

## What it is
Dynamic QR codes: a printed code points to a short link (`<short domain>/<slug>`) that the owner can re-point later.
Codes keep redirecting even after Pro ends (the promise rivals break). Owners sign in with an account key (`kq_` + 32
letters, only its SHA-256 is stored), no email or password. Pro (paid on the shared Kalpa checkout) adds more than 3 codes,
own short names, bulk CSV and 2 years of scan numbers.

| Part | Where | Runs on |
|---|---|---|
| Redirects + owner API | `08-microapps/qr/worker/src` (`index.js` routes) | Cloudflare Workers free + D1 `kalpa-qr` |
| Owner dashboard | `08-microapps/qr/dynamic.html`, `src/dyn/*` | Static, must be served from kalpalabs.dpdns.org (`/qr/`) so it can read the checkout's unlock |
| Pro payments | `00-hq/site/netlify/functions/_apps` (`qr-pro-*` in `catalog.json`, `on_sale: false`) | Netlify functions |
| Fraud re-scan | `08-microapps/qr/tools/rescan.mjs`, `.github/workflows/qr-rescan.yml` | GitHub Actions, nightly |
| Backup | `.github/workflows/qr-backup.yml` | GitHub Actions, nightly |
| Tests | `cd 08-microapps/qr/worker && npm test`; `cd 08-microapps/qr && npm test && npm run test:browser`; CI `qr-pro.yml` | |

## Health
- `GET https://<worker>/api/health` answers `{"ok":true}` (no database call). A short link that exists answers `302` (or `200`
  check page); an unknown one `404`; a switched-off one `410`.
- Logs: Cloudflare dashboard → Workers → kalpa-qr → Logs. Each line is JSON: `evt` = `error` (with path, never a key or IP),
  `report`, `count_fail` (a scan wasn't counted; the redirect still worked).
- Free-plan ceilings to watch (Cloudflare docs, read 23 Dec 2026): 100,000 Worker requests a day; D1 100,000 rows written
  and 5 million read a day (each counted scan writes 1–2 rows; every API call writes 1 rate-limit row); 50 database
  calls per request (bulk uses one batch). Past the D1 daily limit, queries fail until 00:00 UTC: redirects then answer
  the calm 500 page. If scans pass ~40,000 a day, plan the Workers Paid plan with Akhil before it happens.

## Deploy (waits for Akhil's go)
1. Done 24 Dec 2026: D1 database `kalpa-qr` created (APAC), id in `worker/wrangler.toml` (variable `QR_D1_ID` overrides it).
   The deploy uses the existing `CLOUDFLARE_D1_TOKEN` (falls back to `CLOUDFLARE_API_TOKEN`) and `CLOUDFLARE_ACCOUNT_ID`.
   Akhil once: secret `QR_ADMIN_TOKEN` (40+ random characters).
2. Pick the short domain, then set it in `worker/wrangler.toml` (`SHORT_ORIGIN`), `src/dyn/config.js` (`API`) and the CSP
   `connect-src` in `dynamic.html` + `netlify.toml` (the page test fails if they differ).
3. Actions → "Kalpa QR deploy" → type `go`. It runs the tests, applies `schema.sql` (only `CREATE ... IF NOT EXISTS`, safe to
   repeat), sets `ADMIN_TOKEN`, deploys and calls `/api/health`.
4. After it: set secrets `QR_API` (the Worker's https URL) and `QR_ADMIN_TOKEN` for the re-scan; scan one test code from
   a phone; run `python3 00-hq/launch/smoke.py` for the dashboard page.

## Roll back
- Fastest: `npx wrangler@4.177.0 rollback` in `08-microapps/qr/worker` (goes back to the previous Worker version; data is untouched).
- Or `git revert <commit>` on main and run "Kalpa QR deploy" again with `go`.
- Schema changes are only ever additive (`IF NOT EXISTS`), so an older Worker keeps working on a newer database.

## Switch off an abusive code
Reports arrive at `/report` (form on every check page) and `/api/report`. Read them, then switch off:
```
curl -s -H "Authorization: Bearer $QR_ADMIN_TOKEN" "$QR_API/api/admin/reports?limit=50"
curl -s -X POST -H "Authorization: Bearer $QR_ADMIN_TOKEN" -H "Content-Type: application/json" \
  -d '{"slug":"<slug>","reason":"phishing report <date>"}' "$QR_API/api/admin/off"
```
Scanners then see "This code was switched off" (410); the owner can't edit it (423); the code's history records it.
To switch back on: same call with `"off": false`. A code flagged by the nightly re-scan only shows the check page; a person
decides whether to switch it off. Akhil confirms any switch-off of a paying customer's code.
Hosts that should never be allowed at all go in `BLOCKED_HOSTS` (wrangler.toml, comma list), then redeploy.

## Backups and restore
- D1 Time Travel keeps every minute of the last 7 days on the free plan (30 on paid). In-place restore (overwrites the database):
  `npx wrangler@4.177.0 d1 time-travel info kalpa-qr --timestamp=<RFC3339>` then `... d1 time-travel restore kalpa-qr --timestamp=<RFC3339>`.
  Note the bookmark it prints before restoring, so the restore itself can be undone.
- Nightly "Kalpa QR backup": `wrangler d1 export kalpa-qr --remote`, then a restore test (loads the dump into SQLite, counts
  every table, `PRAGMA integrity_check`), then keeps it: R2 bucket `kalpa-qr-backups` (private; set variable
  `QR_R2_BACKUPS=on` once the bucket exists) or, without R2, an age-encrypted artifact kept 30 days (variable
  `QR_BACKUP_AGE_RECIPIENT` = Akhil's `age1…` public key; only his private key opens it). No secret, no backup: it skips.
- Restore from a dump into a fresh database: `gunzip` (and `age -d` first for the artifact), then
  `npx wrangler@4.177.0 d1 execute kalpa-qr-restore --remote --file kalpa-qr.sql`, point `database_id` at it, deploy.
- Restore drill: run "Kalpa QR backup" by hand once a month and read the table counts in its log.

## Known limits (honest list)
- Scan counts are per country and device class per day; no IPs or user agents are stored. Exported numbers under 10 show as `<10`.
- The rate limits key on a daily hash of the visitor address; many people behind one mobile network share a limit (5 sign-ups
  an hour per address).
- The fraud list is one community list (Phishing.Database, MIT); URLhaus and OpenPhish need a paid licence for a commercial product.
