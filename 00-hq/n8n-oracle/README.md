# n8n 24/7 on the free Oracle server (A445)

Why (checked 8 Dec 2026): Render free sleeps after 15 min with no traffic (render.com/docs/free); the logs show kalpa-n8n asleep 02:33–10:03 IST on 8 Dec, so night schedules never ran, and Render staff ask people not to keep free services awake with pings. Oracle Always Free A1 = 2 OCPU + 12 GB total for free accounts (Oracle docs, halved June 2026; InfoQ), never sleeps. Correction 8 Dec: the gold bot is on an **E2.1.Micro (1 GB)**, not A1, so n8n gets its **own new A1 VM: 1 OCPU, 2 GB, Ubuntu 24.04, Hyderabad**. Small on purpose: n8n uses roughly a third of 2 GB, which keeps it above Oracle's 20% idle-reclaim line (A1 counts memory too). If Oracle says "out of capacity", retry later.

Claude Duet (claude.com, 8 Dec 2026): US-only waitlist, checks every few hours and uses Claude plan limits, so it is not the engine. Optional phone helper later.

## What runs where
| Piece | Where |
|---|---|
| n8n 2.46.4 (same pin) + Caddy HTTPS | Oracle VM, Docker, `https://<ip-with-dashes>.sslip.io` (free Let's Encrypt, no domain needed) |
| Data: workflows, owner login, API key, credentials | **Same Supabase Postgres** as before (nothing to move) |
| Deploy / update | `.github/workflows/n8n-oracle-deploy.yml` (SSH; runs on any change in this folder) |
| Watchdog | `.github/workflows/n8n-watchdog.yml` every 30 min → Telegram to Akhil when down |
| Workflows + credentials | `n8n-sync.yml` as before, once `N8N_SELF_URL` points to the new URL |

## Akhil's steps (laptop, about 10 min, once) = C124
1. Render → kalpa-n8n → **Environment**: copy every variable line (NAME=value). GitHub → kalpa-labs → Settings → Secrets and variables → Actions → **New secret** `N8N_ENV`, paste them, save. Never paste them in chat.
2. Oracle console → create the A1 VM above (Claude can do this in the built-in browser once you are signed in) and save its key. **New secret** `ORACLE_SSH_KEY`: open that key file in Notepad, copy all of it (including the BEGIN/END lines), paste, save.
3. **Variables** tab → `ORACLE_HOST` = the new VM's public IP.
4. Reply "oracle keys done". Claude opens ports 80/443 in the Oracle console (built-in browser, with your OK), runs the deploy, checks it from outside, switches `N8N_SELF_URL`, then pauses the Render service so schedules don't run twice.

## Roll back
Resume kalpa-n8n on Render and set `N8N_SELF_URL` back to `https://kalpa-n8n.onrender.com`. Same database, so nothing is lost.
