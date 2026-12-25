#!/usr/bin/env bash
# A445 v2: idempotent install/update of n8n + the 5-minute timer on the SECOND Oracle server.
# Run by .github/workflows/n8n-oracle-deploy.yml:  sudo bash bootstrap.sh   (files next to this script)
# Refuses to run on the gold-bot server. Opens no port: Oracle's Ubuntu image already allows only SSH (22).
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
U="${SUDO_USER:-ubuntu}"

if pgrep -f terminal64.exe >/dev/null 2>&1 || [ -d "/home/$U/.wine" ] || [ -e /usr/local/bin/kalpa-kill ]; then
  echo "STOP: this looks like the gold-bot server (MT5/wine found). Nothing changed."; exit 3
fi

echo "1/6 Swap (n8n needs it on small boxes) + security updates"
mem_mb=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "$mem_mb" -lt 3000 ] && ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi
DEBIAN_FRONTEND=noninteractive apt-get -qq update
DEBIAN_FRONTEND=noninteractive apt-get -y -qq install ca-certificates curl openssl unattended-upgrades fail2ban python3 >/dev/null
systemctl enable --now unattended-upgrades fail2ban >/dev/null 2>&1 || true

echo "2/6 Firewall check (only SSH should be open)"
open=$(iptables -S INPUT 2>/dev/null | grep -oE -- '--dport [0-9]+' | awk '{print $2}' | sort -u | tr '\n' ' ')
echo "open tcp ports in iptables INPUT: ${open:-none listed}"

echo "3/6 Docker"
command -v docker >/dev/null || curl -fsSL https://get.docker.com | sh >/dev/null
docker compose version >/dev/null

echo "4/6 n8n settings (.env made here, never leaves the server)"
if [ ! -s .env ]; then
  umask 077; printf 'N8N_ENCRYPTION_KEY=%s\n' "$(openssl rand -hex 32)" > .env
fi
chmod 600 .env

echo "5/6 Start n8n on 127.0.0.1:5678"
RUN_ONCE="${RUN_ONCE:-}" bash "$DIR/update.sh"   # backup that is proved to restore, new version, jobs, health; goes back by itself when it fails

echo "6/6 Timer every 5 minutes"
install -d -m 700 /etc/kalpa
install -m 755 kalpa_timer.py /usr/local/bin/kalpa-timer
install -m 644 kalpa-timer.service kalpa-timer.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now kalpa-timer.timer >/dev/null

for i in $(seq 1 30); do
  if curl -fsS -o /dev/null --max-time 5 http://127.0.0.1:5678/healthz; then
    echo "OK n8n healthy on 127.0.0.1:5678; timer: $(systemctl is-active kalpa-timer.timer)"
    [ -s /etc/kalpa/gh_token ] && echo "GitHub token: present" || echo "GitHub token: missing (only the n8n ping runs)"
    exit 0
  fi
  sleep 10
done
docker compose logs --tail 40 n8n
echo "FAIL: n8n not healthy after 5 min"; exit 1
