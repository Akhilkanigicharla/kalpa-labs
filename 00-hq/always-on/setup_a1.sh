#!/usr/bin/env bash
# Kalpa always-on box (A374): Nod (n8n Labs, Apache-2.0) + self-hosted n8n on ONE Oracle Always Free A1 VM.
# Ubuntu 24.04 ARM64, 2 OCPU / 12 GB. NEVER run this on the gold-bot VM (129.225.86.248).
# Run as ubuntu:  bash setup_a1.sh
# Nothing is exposed to the internet: only SSH (22) is open. Reach the UIs through an SSH tunnel.
# Secrets are made on the server (.env files, chmod 600) and never printed or sent to chat.
set -euo pipefail

say(){ printf '\n== %s ==\n' "$*"; }
[ "$(uname -m)" = "aarch64" ] || { echo "Expected an ARM64 (A1) VM, got $(uname -m). Stop."; exit 1; }
if pgrep -f terminal64.exe >/dev/null 2>&1; then echo "MT5 found: this is the gold-bot VM. Stop."; exit 1; fi

say "1/6 System updates, 4 GB swap, firewall (SSH only)"
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get -y -qq upgrade
sudo apt-get -y -qq install ca-certificates curl git openssl ufw unattended-upgrades fail2ban
if ! swapon --show | grep -q /swapfile; then
  sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile >/dev/null && sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi
sudo ufw default deny incoming >/dev/null; sudo ufw default allow outgoing >/dev/null
sudo ufw allow OpenSSH >/dev/null; sudo ufw --force enable >/dev/null
sudo systemctl enable --now fail2ban unattended-upgrades >/dev/null

say "2/6 Docker Engine + Compose v2 (official repo)"
if ! command -v docker >/dev/null; then
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  echo "deb [arch=arm64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release; echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update -qq
  sudo apt-get -y -qq install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  sudo usermod -aG docker "$USER"
fi
sudo systemctl enable --now docker >/dev/null
# Docker can bypass ufw for published ports; we only publish on 127.0.0.1, so nothing is reachable from outside.

say "3/6 Nod (build from source, official self-host guide)"
cd "$HOME"
[ -d nod ] || git clone -q https://github.com/n8n-io/nod.git
cd nod/deployment/self-host
sh setup.sh                       # makes a private .env (token, Vault key, DB password); never prints secrets
chmod 600 .env
sudo docker compose up -d --build --wait   # first build is slow (compiles app + browser tools)

say "4/6 Self-hosted n8n + Postgres (loopback only)"
mkdir -p "$HOME/n8n" && cd "$HOME/n8n"
if [ ! -f .env ]; then
  umask 077
  cat > .env <<ENV
POSTGRES_PASSWORD=$(openssl rand -hex 24)
N8N_ENCRYPTION_KEY=$(openssl rand -hex 32)
ENV
fi
cat > compose.yml <<'YML'
services:
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_USER: n8n
      POSTGRES_DB: n8n
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes: [db:/var/lib/postgresql/data]
    healthcheck: {test: ["CMD-SHELL","pg_isready -U n8n"], interval: 10s, retries: 10}
  n8n:
    image: docker.n8n.io/n8nio/n8n:latest
    restart: unless-stopped
    depends_on: {db: {condition: service_healthy}}
    ports: ["127.0.0.1:5678:5678"]
    environment:
      DB_TYPE: postgresdb
      DB_POSTGRESDB_HOST: db
      DB_POSTGRESDB_DATABASE: n8n
      DB_POSTGRESDB_USER: n8n
      DB_POSTGRESDB_PASSWORD: ${POSTGRES_PASSWORD}
      N8N_ENCRYPTION_KEY: ${N8N_ENCRYPTION_KEY}
      GENERIC_TIMEZONE: Asia/Kolkata
      TZ: Asia/Kolkata
      N8N_SECURE_COOKIE: "false"        # UI is only reached through the SSH tunnel on localhost
      N8N_DIAGNOSTICS_ENABLED: "false"
      N8N_RUNNERS_ENABLED: "true"
      EXECUTIONS_DATA_PRUNE: "true"
      EXECUTIONS_DATA_MAX_AGE: "336"     # keep 14 days of run history
    volumes: [n8n:/home/node/.n8n]
volumes: {db: {}, n8n: {}}
YML
sudo docker compose up -d --wait

say "5/6 Nightly backups (n8n DB + Nod DB/.env) kept 14 days in ~/backups"
mkdir -p "$HOME/backups"; chmod 700 "$HOME/backups"
cat > "$HOME/backup.sh" <<'BK'
#!/usr/bin/env bash
set -euo pipefail
d=$(date +%F); b="$HOME/backups"
cd "$HOME/n8n" && sudo docker compose exec -T db pg_dump -U n8n n8n | gzip > "$b/n8n-$d.sql.gz"
cp "$HOME/nod/deployment/self-host/.env" "$b/nod-env-$d" && chmod 600 "$b/nod-env-$d"
find "$b" -type f -mtime +14 -delete
BK
chmod 700 "$HOME/backup.sh"
( crontab -l 2>/dev/null | grep -v backup.sh; echo "30 2 * * * $HOME/backup.sh >> $HOME/backups/backup.log 2>&1" ) | crontab -

say "6/6 Status"
sudo docker ps --format 'table {{.Names}}\t{{.Status}}'
free -h | head -2
cat <<MSG

DONE. Nothing is open to the internet except SSH.
On your laptop, open ONE tunnel window and keep it open:
  ssh -i <your-key-file> -L 4310:127.0.0.1:4310 -L 5678:127.0.0.1:5678 ubuntu@<this-server-ip>
Then in the laptop browser:
  Nod:  http://localhost:4310  (token: run 'grep NOD_AUTH_TOKEN ~/nod/deployment/self-host/.env' on the server; type it yourself)
  n8n:  http://localhost:5678  (create the owner account yourself)
Add your own OpenRouter key inside Nod's onboarding yourself. Never paste keys or tokens in chat.
MSG
