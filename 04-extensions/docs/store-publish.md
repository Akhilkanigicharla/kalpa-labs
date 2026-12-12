# Sending Tab Lifeboat updates to the Chrome Web Store from GitHub

Workflow: `.github/workflows/tab-lifeboat-store.yml` ("Tab Lifeboat store release"). It runs every test first
(unit, browser save/restore, upgrade from older versions, 7 languages, accessibility), builds the zip and sends it
through the Chrome Web Store API v2. v1.1 stopped being supported on 15 Oct 2026
([Chrome blog](https://developer.chrome.com/blog/cws-api-v2), read 12 Dec 2026), so it signs in with a
service account ([guide](https://developer.chrome.com/docs/webstore/service-accounts), read 12 Dec 2026).

## One-time setup (Akhil, on the laptop, about 10 minutes, all free)
1. https://console.cloud.google.com → create a project (e.g. `kalpa-cws`) → search **Chrome Web Store API** → **Enable**.
2. **IAM & Admin → Service accounts → Create service account** (name `tab-lifeboat-publisher`, no roles needed).
3. Open it → **Keys → Add key → Create new key → JSON**. A file downloads. Treat it like a password.
4. Chrome Web Store **Developer Dashboard → Account**: add the service account's email (the `client_email` line
   in that file). Only one service account per publisher. Then copy your **Publisher ID** from **Publisher → Settings**.
5. GitHub → kalpa-labs → **Settings → Secrets and variables → Actions**:
   - **Secrets** → New: `CWS_SERVICE_ACCOUNT_JSON` = paste the whole JSON file.
   - **Variables** → New: `CWS_PUBLISHER_ID` = the Publisher ID.
   Then delete the JSON file from Downloads.
6. **Actions → Tab Lifeboat store release → Run workflow → mode `check`.** Green = the sign-in works; nothing was uploaded.

## Each release (Akhil's go, CLAUDE.md rule 9)
- Claude bumps `version` in `04-extensions/src/package.json` (the store refuses a version it already has).
- Akhil runs the workflow with `upload` (draft: he presses **Submit for review** in the Dashboard) or `publish`
  (submitted for review straight away). Google reviews it; it goes live when approved.
- New permissions or privacy answers still have to be changed by hand in the Dashboard; the API only sends the zip.

## Pro licences (later)
When Pro goes on sale, add variable `TLB_LICENCE_PUBLIC_KEY` = the line printed by
`node 04-extensions/src/tools/licence.mjs keygen <file outside the repo>`. Without it, no key unlocks Pro and the
14-day trial works as before, so releases don't have to wait for it.
