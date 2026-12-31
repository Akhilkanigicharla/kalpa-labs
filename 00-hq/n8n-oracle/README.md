# n8n + on-time timer on the second free Oracle server (A445 v2, 11 Dec 2026)

Akhil, 11 Dec 2026: "Use the Oracle server" (instead of the Cloudflare timer in `00-hq/cf-timer`, which is no longer used).
Why: GitHub's cron started 14 of ~190 agent slots (7-10 Dec) and free Render n8n sleeps, so the 07:30 Morning Councils missed.

## What runs where
| Piece | Where |
|---|---|
| n8n 2.50.20, the **main** copy since 25 Dec 2026 (A626) | Docker on the second Oracle server, **127.0.0.1:5678 only**; editor through an SSH tunnel |
| Its jobs | Morning councils 07:30 and evening update 21:00 IST, loaded from `../n8n-selfhost/workflows` with keys from GitHub secrets (`load_jobs.py`) |
| The Render copy | Same two jobs 12 minutes later, only when this server started nothing in the last 45 minutes (`sync.py`, `standby()`) |
| On-time timer | systemd `kalpa-timer.timer`, every 5 min on the minute → `kalpa_timer.py`: pings n8n 05:30-00:29 IST; starts `agents.yml` (:20/:50), `heartbeat.yml` (:50 even UTC hours), `daily-brief.yml` (21:00 IST) |
| Firewall | Oracle's Ubuntu image already allows only SSH (22); nothing else is opened |
| Deploy / update | `.github/workflows/n8n-oracle-deploy.yml` (SSH key `ORACLE_SSH_KEY`); refuses the gold-bot server |
| Gold bot | **Untouched**, on its own server (`vars.ORACLE_HOST`) |

## Updating n8n
1. Change the version in `docker-compose.yml`; `n8n-upgrade-test.yml` tries it on a throwaway machine first (old version, update, a broken update going back, and the Render memory limit).
2. Actions → n8n-oracle-deploy → Run workflow, action `update`. `update.sh` downloads it, stops n8n, makes a backup and proves it opens with the same content, loads the jobs, starts it. If anything fails, the old version and its data come back. The newest five backups stay in `/var/backups/kalpa-n8n`.
3. Action `status` only looks: version, each job, last runs, space (`inspect.sh`).
4. Render: dashboard → kalpa-n8n → Settings → Image → new version → Save (needs Akhil's sign-in).

Why 2.50.20 and not 3.x: n8n 3 became the stable line in December 2026; 2.x keeps getting security fixes for 12 months after that (n8n's announcement). Move to 3.x in 2027, after reading its breaking changes.
n8n Cloud isn't used: the trial ended on 31 Oct 2026 and there is no free Cloud plan (n8n.io/pricing, 25 Dec 2026).

## Akhil's steps (laptop)
- Secret `GH_DISPATCH_TOKEN`: GitHub → Settings → Developer settings → Fine-grained token, only kalpa-labs, **Actions: Read and write**. Without it the timer only pings n8n.

## Run / check
- Tests: `python3 00-hq/n8n-oracle/test_kalpa_timer.py`
- Deploy: Actions → n8n-oracle-deploy → Run workflow (host = the second server's IP, or set variable `N8N_ORACLE_HOST`).
- On the server: `systemctl list-timers kalpa-timer.timer`, `journalctl -u kalpa-timer -n 20`.
- Editor: `ssh -L 5678:127.0.0.1:5678 ubuntu@<server>` then open http://localhost:5678 (create the owner login there).
