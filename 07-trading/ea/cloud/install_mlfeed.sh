#!/usr/bin/env bash
# A481: install the read-only ML check feed (kalpa_mlfeed.py) on the gold bot server. Idempotent; run as root.
# It runs as the mt5 user every 5 minutes, only READS MQL5/Files (and the preset line of kalpa_start.ini) and sends
# the EA's ML gate decisions to Akhil's PostHog project for the private "Is the ML brain working?" page.
# It never touches MT5, the EA, its presets or the account. Remove: systemctl disable --now kalpa-mlfeed.timer
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${1:-$HERE/kalpa_mlfeed.py}"
[ -f "$PY" ] || { echo "kalpa_mlfeed.py not found next to this script"; exit 1; }
id mt5 >/dev/null 2>&1 || { echo "no mt5 user: run setup_mt5_free_cloud.sh first"; exit 1; }
install -m 0755 "$PY" /usr/local/bin/kalpa-mlfeed
cat > /etc/systemd/system/kalpa-mlfeed.service <<'UNIT'
[Unit]
Description=Kalpa gold EA: send ML gate decisions to the private ML check page (read-only)
After=network-online.target
[Service]
Type=oneshot
User=mt5
StateDirectory=kalpa-mlfeed
Environment=KALPA_STATE=/var/lib/kalpa-mlfeed
TimeoutStartSec=120
Nice=10
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=read-only
PrivateTmp=yes
ExecStart=/usr/bin/python3 /usr/local/bin/kalpa-mlfeed
UNIT
cat > /etc/systemd/system/kalpa-mlfeed.timer <<'UNIT'
[Unit]
Description=Send new ML gate decisions every 5 minutes
[Timer]
OnBootSec=3min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now kalpa-mlfeed.timer
echo "kalpa-mlfeed timer on"
