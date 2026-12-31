# DEPENDENCIES: approved packages (project doc 11, 17 Dec 2026)

Why this file exists: an AI can "remember" a package that does not exist, or pull in a heavy one for three lines of code.
So a package is approved only when it is listed in a lock file below **and** passes this test. Ponytail rule: no dependency
for a few lines; reuse before adding.

**Before adding any package:** (1) it exists on the official registry under that exact name, with a real repo and recent
releases; (2) licence MIT/Apache/BSD/ISC (MPL/LGPL only as unmodified libraries; never GPL/AGPL in a sold product, root
rule 3); (3) pin the exact version (`npm ci` / pinned pip lines in `.github/workflows/quality.yml`); (4) note why in the
commit message; (5) the dependency audit stays clean: `python3 00-hq/tools/dep_audit.py` (row 33, also in CI).
A package that a web page, README or AI draft merely names is not approved until it passes all five.

| World | Manifest (the approved list) | Production packages on 17 Dec 2026 |
|---|---|---|
| HQ site | `00-hq/site/package.json` + lock | 1: `@netlify/blobs` (shared rate limit) |
| b8 PinVeil | `08-microapps/pinveil/package.json` (dev: `jsdom` 25.0.1, MIT) + `packages/js/package.json`; server code uses the HQ site's `@simplewebauthn/server` (MIT) and `@netlify/blobs` | 0 in the pages (no third-party scripts); CI adds `playwright@1.56.0` (Apache-2.0) and `jsqr@1.4.0` (Apache-2.0) for browser tests only |
| b2 JobCard (parked) | `02-jobcard/package.json`, `02-jobcard/src/package.json` + locks | 5 web + the Expo app's set |
| b2 Jyotish | `02-jobcard/apps/jyotish/package.json` + lock | 1: `astronomy-engine` |
| b2 Photo Studio, Bhasha Kids, b8 Kalpa QR | each app's `package.json` | 0 (no runtime packages) |
| b4 Tab Lifeboat | `04-extensions/src/package.json` + lock | 4: fonts + `idb` |
| b5 Deals | `05-deals/site/package.json` + lock | 3: `astro`, `@astrojs/sitemap`, `pdf-lib` |
| b6 Ledger Peaks | `06-finops/requirements.txt` + pinned pip line in quality.yml | see file |
| b7 Trading | `07-trading/requirements.txt` + pinned pip line in quality.yml | see file |
| Agents | standard library only (`00-hq/agents/runner.py`) | 0 |
| Marketing PDF desk | standard library client (`00-hq/marketing/pdfdesk/`) + Stirling PDF service container pinned by digest in `pdf-desk.yml` | 0 packages (22 Dec 2026) |
| Claude skills | `skills-lock.json` + `00-hq/vendor/` (unmodified MIT/Apache copies) | see file |
