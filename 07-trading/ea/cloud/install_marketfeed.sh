#!/usr/bin/env bash
# A593: the final gold brain's slow market numbers (market_feed.py: VIX, yields, CFTC positions, news tone), every 3 hours,
# as the mt5 user. Writes one small file, MQL5/Files/kalpa_market.csv. Read-only towards the outside: no key, no login, no
# account data leaves. It never touches MT5, the EA or its presets. Remove: systemctl disable --now kalpa-market.timer
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; FILES="${1:?folder MQL5/Files missing}"; USER_="${2:-mt5}"
[ -f "$HERE/market_feed.py" ] || { echo "market_feed.py not found next to this script"; exit 1; }
install -m 0755 "$HERE/market_feed.py" /usr/local/bin/kalpa-market-feed.py
cat > /etc/systemd/system/kalpa-market.service <<UNIT
[Unit]
Description=Slow market numbers for the gold EA's final brain (FRED, CFTC, GDELT tone)
After=network-online.target kalpa-news.service
[Service]
Type=oneshot
User=${USER_}
TimeoutStartSec=1200
Nice=10
NoNewPrivileges=yes
PrivateTmp=yes
ExecStart=/usr/bin/python3 /usr/local/bin/kalpa-market-feed.py "${FILES}/kalpa_market.csv" "${FILES}/kalpa_news_tone.csv"
UNIT
cat > /etc/systemd/system/kalpa-market.timer <<'UNIT'
[Unit]
Description=Refresh the gold brain's slow market numbers every 3 hours
[Timer]
OnBootSec=4min
OnUnitActiveSec=3h
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload; systemctl enable --now kalpa-market.timer; systemctl start --no-block kalpa-market.service || true
echo "kalpa-market timer on"
