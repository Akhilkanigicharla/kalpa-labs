# Rollback plan for each live site (A70, written 11 Dec 2026 for the 13 Dec launch)

Rule: if a deploy breaks a page a customer can see, **go back first, fix later**. Going back is always to the last deploy that passed `python3 00-hq/launch/smoke.py`. Every production deploy is listed in `00-hq/log/deploys.csv` with its deploy id, so the "last good" one is the row before the broken one.

## 1. Company site, kit shop and study tracker (Netlify site `kalpa-labs`, id 187b4397-f16b-4642-ab64-87d15bd43b47)
Serves https://kalpalabs.dpdns.org, `/kits/` and `/kits/app/` from one deploy, so one rollback covers all three.
- **Fastest (Akhil, laptop, 1 min):** Netlify → kalpa-labs → Deploys → open the last good deploy (id from `deploys.csv`) → **Publish deploy**. Netlify switches back instantly; nothing is rebuilt and no deploy credit is used.
- **Claude:** the same through the Netlify API (`restoreSiteDeploy` with the last good deploy id), then `python3 00-hq/launch/smoke.py --only hq-site kits-shop kits-tracker`.
- **Then fix in git:** `git revert <bad commit>` on main, push, and redeploy only after the tests and the smoke check pass.
- **Chat only misbehaving** (wrong or rude answers): remove `GROQ_API_KEY` and `OPENROUTER_API_KEY` from the site's environment (Akhil) and the chat falls back to "leave your number" through the form; no deploy needed beyond Netlify's automatic function restart.

## 2. BotBhai demo (Netlify site `kalpa-botbhai`, https://kalpa-botbhai.netlify.app)
Demo data only; no customer data.
- Netlify → kalpa-botbhai → Deploys → last good deploy → **Publish deploy**.
- BotBhai for a real client: the admin page's per-client **pause** (A132) stops replies for that client in two taps; staff answer by hand. Then `git revert` and redeploy after `bash 01-botbhai/botbhai/tools/test-all.sh` is green.

## 3. Tab Lifeboat site (GitHub Pages, https://kalpalabs.dpdns.org/tab-lifeboat/)
- `git revert <bad commit>` on main and re-run the **Tab Lifeboat site** workflow (`extension-site.yml`); Pages serves the previous build until the new one finishes.
- The extension itself: in the Chrome Web Store dashboard (Akhil, laptop) upload the previous zip from that workflow's artifacts. Store review can take days, so fix forward if the bug is small.

## 3b. Apps on the company site: Map Story, Chart Story, Photo Studio, SearchMyAIChats, PinVeil, Ledger Peaks, Kalpa Jyotish, Bhasha Kids
They are folders of the same Netlify deploy, so section 1's **Publish deploy** takes all of them back together.
- **Only one app is broken:** `git revert <bad commit>` for that app's folder on main, run its tests, then one normal site deploy.
- **Only its payments are wrong:** its buy button can be closed without touching the app: set its `on_sale` to false in `00-hq/site/netlify/functions/_apps/catalog.json` and deploy. People who already paid keep their unlock.
- **Never go back past a change in how unlocks or saved work are stored** without trying a saved file and a restore on the old version first.

## 3c. Kalpa QR (the free maker is on the company site, the Pro dashboard is a Cloudflare Worker)
- **Free maker:** section 3b.
- **Pro dashboard and the printed codes' links:** Cloudflare → Workers → the QR worker → Deployments → the last good version → **Rollback**. Printed codes must keep working, so open one real code on a phone straight after.
- **Its database** is copied by `qr-backup.yml`. Restore only with Akhil's yes.

## 4b. PinVeil (served by the company site under `/pinveil/`, API `/pinveil/api/v1`; not live yet)
- **Stop one feature at once, no deploy:** PinVeil admin page (`/pinveil/admin/`, admin token) → Feature switches → pause PIN sessions, the sandbox, new sign-ups or webhook delivery. Customers see a plain "paused for now" line; webhooks wait in the queue.
- **Stop everything:** remove `PINVEIL_SECRET` from the site's environment (Akhil): every route but `/health` answers 503 and pads say server checking is off. Business data stays in Netlify Blobs (`pinveil-v2` store; admin page "Download backup", restore with `08-microapps/pinveil/dev/restore-backup.mjs`).
- **Code:** roll the company site back as in section 1, or `git revert <bad commit>`; run the PinVeil job in `quality.yml` before redeploying.

## 4. Bots and background services
- **Deals poster (Telegram):** delete the GitHub variable `DEALS_LIVE` (or set it to anything but `go`); the poster goes back to dry runs at once.
- **Exam alerts / daily brief / agents (GitHub Actions):** disable the workflow in GitHub → Actions → the workflow → ⋯ → Disable. Nothing else depends on it.
- **LLM router and n8n on Render (`kalpa-llm-router`, `kalpa-n8n`):** Render → service → Events → pick the last live deploy → **Rollback**. If the service keeps failing, **Suspend** it; the site chat does not use either service.

## 5. Database (Supabase)
- Daily dump from `db-backup.yml` (GitHub Actions artifact). Restore only with Akhil's yes, into a new project first, because a restore overwrites live rows.

## After any rollback
1. Append a row to `00-hq/log/deploys.csv` (why = "rollback to <id>").
2. Run the smoke check for that site from outside and tap it at 390 px on a phone.
3. Write one line in `00-hq/log/incidents/` and tell Akhil in one line what broke and that the old version is back.
