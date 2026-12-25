#!/bin/bash
# Install or update the Kalpa crypto PRACTICE bot. Run with sudo from the folder that holds the three files.
# Adds its own user, folder, service and timer. It does not stop, restart or edit anything of the gold bot.
set -euo pipefail
cd "$(dirname "$0")"
id kcrypto >/dev/null 2>&1 || useradd --system --home-dir /var/lib/kalpa-crypto --shell /usr/sbin/nologin kcrypto
install -d -o kcrypto -g kcrypto -m 750 /var/lib/kalpa-crypto
install -d -m 755 /opt/kalpa-crypto
install -m 644 practice_bot.py /opt/kalpa-crypto/practice_bot.py
install -m 644 kalpa-crypto.service kalpa-crypto.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now kalpa-crypto.timer
systemctl start kalpa-crypto.service || echo "    FAIL first practice run (see: journalctl -u kalpa-crypto -n 30)"
# show the recorded day in the current wording (India time); reads no prices and changes no ledger
runuser -u kcrypto -- /usr/bin/python3 /opt/kalpa-crypto/practice_bot.py --dir /var/lib/kalpa-crypto --status-only || true
echo "==> Done"
