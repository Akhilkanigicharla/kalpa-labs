#!/usr/bin/env bash
# A445: idempotent install/update of n8n on the Oracle VM. Run by .github/workflows/n8n-oracle-deploy.yml.
# Usage: sudo bash bootstrap.sh <public-ip>    (expects .env next to this file)
set -euo pipefail
IP="${1:?public ip}"
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
[ -s .env ] || { echo "FAIL: .env missing (N8N_ENV secret)"; exit 1; }
for k in DB_TYPE DB_POSTGRESDB_HOST DB_POSTGRESDB_PASSWORD N8N_ENCRYPTION_KEY; do
  grep -q "^$k=" .env || { echo "FAIL: .env has no $k"; exit 1; }
done
chmod 600 .env
HOST="$(echo "$IP" | tr . -).sslip.io"
echo "N8N_HOST=$HOST" > compose.env

echo "1/4 Docker"
if ! command -v docker >/dev/null; then
  curl -fsSL https://get.docker.com | sh
fi
docker compose version >/dev/null

echo "2/4 Firewall 80/443 (Oracle Ubuntu images block them in iptables)"
for p in 80 443; do
  iptables -C INPUT -p tcp --dport $p -j ACCEPT 2>/dev/null || iptables -I INPUT 6 -p tcp -m state --state NEW --dport $p -j ACCEPT
done
command -v netfilter-persistent >/dev/null && netfilter-persistent save >/dev/null 2>&1 || true

echo "3/4 Start n8n + Caddy at https://$HOST"
docker compose --env-file compose.env pull -q
docker compose --env-file compose.env up -d --remove-orphans

echo "4/4 Wait for n8n"
for i in $(seq 1 30); do
  if docker compose --env-file compose.env exec -T n8n wget -qO- http://127.0.0.1:5678/healthz >/dev/null 2>&1; then
    echo "OK n8n healthy: https://$HOST"; exit 0; fi
  sleep 10
done
docker compose --env-file compose.env logs --tail 40 n8n
echo "FAIL: n8n not healthy after 5 min"; exit 1
