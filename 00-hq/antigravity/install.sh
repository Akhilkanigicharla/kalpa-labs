#!/usr/bin/env bash
# Puts the Antigravity worker on a server that isn't the gold bot's. Idempotent. Run by .github/workflows/antigravity-worker.yml:
#   sudo bash install.sh        the worker, its users and its timer (off until a smoke test passes, after the sign-in)
#   sudo bash install.sh agy    also Google's own `agy`, by Google's own installer, as the user kalpaagy (never as root)
# Opens no port, holds no key of its own, changes nothing of the night coder's.
set -euo pipefail
cd "$(dirname "$0")"
U="${SUDO_USER:-ubuntu}"
if pgrep -f terminal64.exe >/dev/null 2>&1 || [ -d "/home/$U/.wine" ] || [ -e /usr/local/bin/kalpa-kill ]; then
  echo "STOP: this looks like the gold-bot server (MT5/wine found). Nothing changed."; exit 3
fi
command -v git >/dev/null && command -v python3 >/dev/null && command -v sudo >/dev/null || { echo "git, python3 or sudo is missing"; exit 1; }

echo "1/3 Users and folders"
for x in kalpaagy kalpacheck; do id "$x" >/dev/null 2>&1 || useradd -m -s /usr/sbin/nologin "$x"; chmod 700 "/home/$x"; done
install -d -m 755 /var/lib/kalpa-agy /opt/kalpa-agy
install -d -m 700 /etc/kalpa

echo "2/3 Worker and timer"
install -m 755 agy_worker.py /opt/kalpa-agy/agy_worker.py
install -m 644 agy_list.py agy_hand.py agy_read.py kalpa_coder.py /opt/kalpa-agy/   # shared helpers: token file, GitHub calls, private Telegram note
printf '#!/bin/sh\nexec /usr/bin/python3 /opt/kalpa-agy/agy_worker.py "$@"\n' > /usr/local/bin/kalpa-agy && chmod 755 /usr/local/bin/kalpa-agy
install -m 644 kalpa-agy.service kalpa-agy.timer /etc/systemd/system/
if [ -d /etc/apparmor.d ] && [ -e /proc/sys/kernel/apparmor_restrict_unprivileged_userns ]; then   # Ubuntu 24.04: Google's own fix for its sandbox
  printf 'abi <abi/4.0>,\ninclude <tunables/global>\nprofile agy /home/kalpaagy/.local/bin/agy flags=(unconfined) {\n  userns,\n}\n' > /etc/apparmor.d/agy
  apparmor_parser -r /etc/apparmor.d/agy || echo "sandbox profile not loaded: Antigravity's own commands will be refused, our tests still run"
fi
systemctl daemon-reload
systemctl is-enabled --quiet kalpa-agy.timer && systemctl restart kalpa-agy.timer || true   # first switched on by a passed smoke test

echo "3/3 Google's agy"
if [ "${1:-}" = agy ] && [ ! -x /home/kalpaagy/.local/bin/agy ]; then
  t=$(mktemp) && curl -fsSL https://antigravity.google/cli/install.sh -o "$t" && chmod 644 "$t"
  (cd /home/kalpaagy && runuser -u kalpaagy -- env -i HOME=/home/kalpaagy PATH=/usr/local/bin:/usr/bin:/bin bash "$t"); rm -f "$t"
fi
[ -x /home/kalpaagy/.local/bin/agy ] && echo "agy: installed" || echo "agy: not installed"
echo "timer: $(systemctl is-active kalpa-agy.timer || true); $(free -m | awk '/Mem:/{print $2" MB RAM, "$7" free"}'); $(df -h --output=avail / | tail -1 | tr -d ' ') disk free"
