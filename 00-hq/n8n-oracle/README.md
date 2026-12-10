# n8n + on-time timer on the second free Oracle server (A445 v2, 11 Dec 2026)

Akhil, 11 Dec 2026: "Use the Oracle server" (instead of the Cloudflare timer in `00-hq/cf-timer`, which is no longer used).
Why: GitHub's cron started 14 of ~190 agent slots (7-10 Dec) and free Render n8n sleeps, so the 07:30 Morning Councils missed.

## What runs where
| Piece | Where |
|---|---|
| n8n 2.46.4 (same pin as Render) | Docker on the second Oracle server, **127.0.0.1:5678 only**; editor through an SSH tunnel |
| On-time timer | systemd `kalpa-timer.timer`, every 5 min on the minute → `kalpa_timer.py`: pings n8n 05:30-00:29 IST; starts `agents.yml` (:20/:50), `heartbeat.yml` (:50 even UTC hours), `daily-brief.yml` (21:00 IST) |
| Firewall | Oracle's Ubuntu image already allows only SSH (22); nothing else is opened |
| Deploy / update | `.github/workflows/n8n-oracle-deploy.yml` (SSH key `ORACLE_SSH_KEY`); refuses the gold-bot server |
| Gold bot | **Untouched**, on its own server (`vars.ORACLE_HOST`) |

## Phases
1. **Proof day (now):** n8n runs on its own SQLite data; Render n8n keeps running untouched; the timer pings Render n8n so its morning jobs run.
2. **Switch (after a green day, with Akhil's OK):** put Render's DB_* lines + `N8N_ENCRYPTION_KEY` (secret `N8N_ENV`) in the server's `.env` so the same Supabase workflows, credentials and login carry over, point the timer's ping at the Oracle n8n, then pause Render.

## Akhil's steps (laptop)
- Secret `GH_DISPATCH_TOKEN`: GitHub → Settings → Developer settings → Fine-grained token, only kalpa-labs, **Actions: Read and write**. Without it the timer only pings n8n.
- For the switch: secret `N8N_ENV` with the Render kalpa-n8n environment lines (never in chat).

## Run / check
- Tests: `python3 00-hq/n8n-oracle/test_kalpa_timer.py`
- Deploy: Actions → n8n-oracle-deploy → Run workflow (host = the second server's IP, or set variable `N8N_ORACLE_HOST`).
- On the server: `systemctl list-timers kalpa-timer.timer`, `journalctl -u kalpa-timer -n 20`.
- Editor: `ssh -L 5678:127.0.0.1:5678 ubuntu@<server>` then open http://localhost:5678 (create the owner login there).
