# Kalpa always-on box (A374)

One free Oracle **Always Free Ampere A1** VM (2 OCPU / 12 GB, ARM64, Ubuntu 24.04) running 24/7:
- **Nod** (n8n Labs, Apache-2.0, research preview). Its self-host guide asks for 2 cores / 8 GB / 50 GB and supports ARM64 (nod.n8n.io/docs/deploy/self-host, read 4 Dec 2026).
- **Self-hosted n8n + Postgres.** This replaces the Render 512 MB box, where Code nodes failed (A146/A238), so the KL Tasks / CEO update workflows from `00-hq/n8n-selfhost/cloud-export/` (A204) can run all the time.

It is **separate from the gold-bot VM**: the script refuses to run if it finds MT5 or a non-ARM machine.

## Security
- Only SSH is open. Nod (4310) and n8n (5678) listen on 127.0.0.1 only, reached through an SSH tunnel.
- Automatic security updates, fail2ban, a 4 GB swap file.
- Secrets are created on the server in `.env` files (chmod 600) and never printed.
- Nightly backups: n8n DB plus Nod `.env`, kept 14 days.

## Steps
1. **Akhil (laptop, about 15 min, C109):** Oracle Console → Create instance → Ampere A1, 2 OCPU, 12 GB, Ubuntu 24.04 (aarch64), same SSH key as the bot VM, boot volume 100 GB (Always Free allows 200 GB in total). Send Claude the public IP.
2. **Akhil (laptop terminal, 2 commands):**
   ```
   ssh -i <key-file> ubuntu@<new-ip> "curl -fsSL https://raw.githubusercontent.com/Akhilkanigicharla/kalpa-labs/main/00-hq/always-on/setup_a1.sh -o setup_a1.sh && bash setup_a1.sh"
   ```
   This takes 20–40 min (Nod compiles on the first build).
3. **Akhil, in the tunnel browser:**
   - Nod: paste the token from the server yourself, then connect your OpenRouter key in Nod's onboarding yourself.
   - n8n: create the owner account yourself.
4. **Claude:** import the cleaned n8n workflows (A204), set Nod's monthly cost cap to $0 (free models only), and set up the 3 trial chores.

## 7-day trial (keep or drop from the numbers)
| Chore | Tool | Measure |
|---|---|---|
| Watch official exam sites daily for new dates and notices; feed `03-kits/exam-kits/dates.json` review | Nod (public pages, no logins) | new notices found, false alarms |
| Weekly competitor price check (Testbook, Adda247, PW) | Nod | prices captured vs manual check |
| Tab Lifeboat store reviews into a weekly fix list | n8n schedule | reviews captured |
| CEO daily update at 9 PM (existing workflow) | n8n | days delivered out of 7 |

**Limits to watch:** OpenRouter free models allow 50 requests a day (fewer than 10 credits bought). Approvals are ON. Nod gets no cards or account logins.
