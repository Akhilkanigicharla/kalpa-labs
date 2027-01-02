#!/usr/bin/env bash
# Installs the A1 creator on the brain's server (run as root from the copied folder). status: last runs, no IP shown.
# remove: switches it off and deletes it. Never on the gold-bot server: the workflow checks the host first.
set -euo pipefail
case "${1:-install}" in
  install)
    command -v openssl >/dev/null
    install -d -m 755 /opt/kalpa-a1 && install -d -m 700 /var/lib/kalpa-a1 /etc/kalpa
    install -m 644 launcher.py oci_sign.py /opt/kalpa-a1/
    python3 -m py_compile /opt/kalpa-a1/launcher.py /opt/kalpa-a1/oci_sign.py
    install -m 644 kalpa-a1.service kalpa-a1.timer /etc/systemd/system/
    systemctl daemon-reload
    if python3 -c "import json,sys; sys.exit(0 if json.load(open('/var/lib/kalpa-a1/state.json')).get('done') else 1)" 2>/dev/null; then
      echo "already done: timer stays off"
    else
      systemctl enable --now kalpa-a1.timer && echo "timer on: one try every 10 minutes"
    fi ;;
  try)
    [ -f /etc/systemd/system/kalpa-a1.service ] || { echo "not installed yet: run install first"; exit 1; }
    systemctl start kalpa-a1.service || true ;;
  status) ;;
  remove)
    systemctl disable --now kalpa-a1.timer 2>/dev/null || true
    rm -f /etc/systemd/system/kalpa-a1.service /etc/systemd/system/kalpa-a1.timer && systemctl daemon-reload
    rm -rf /opt/kalpa-a1 && echo "removed (the state in /var/lib/kalpa-a1 is kept)" ;;
  *) echo "usage: install.sh install|try|status|remove"; exit 2 ;;
esac
systemctl is-active kalpa-a1.timer || true
journalctl -u kalpa-a1.service -n 12 --no-pager -o cat 2>/dev/null | sed -E 's/\b[0-9]{1,3}(\.[0-9]{1,3}){3}\b/x.x.x.x/g; s/ocid1\.[A-Za-z0-9._-]+/ocid1.…/g'
python3 -c "import json; d=json.load(open('/var/lib/kalpa-a1/state.json')); print({k: d[k] for k in ('tries','done','ssh','launched_at') if k in d})" 2>/dev/null || echo "no state yet"
