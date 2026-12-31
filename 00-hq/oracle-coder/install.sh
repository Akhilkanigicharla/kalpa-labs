#!/usr/bin/env bash
# A505: install/update Claude Code + the night-shift coder on the SECOND Oracle server. Idempotent.
# Run by .github/workflows/oracle-coder-deploy.yml:  sudo bash install.sh   (files next to this script)
# Installs: Node.js 22 (official nodejs.org build, SHA-256 checked) into /opt/node, the Claude Code CLI
# (@anthropic-ai/claude-code, npm) into /opt/kalpa-coder/npm, git, the user "kalpacoder", /usr/local/bin/kalpa-coder
# and the kalpa-coder systemd timer. Opens no port. Refuses the gold-bot server.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"; cd "$DIR"
U="${SUDO_USER:-ubuntu}"
if pgrep -f terminal64.exe >/dev/null 2>&1 || [ -d "/home/$U/.wine" ] || [ -e /usr/local/bin/kalpa-kill ]; then
  echo "STOP: this looks like the gold-bot server (MT5/wine found). Nothing changed."; exit 3
fi
case "$(uname -m)" in x86_64) NA=x64;; aarch64) NA=arm64;; *) echo "unsupported CPU $(uname -m)"; exit 1;; esac

# Optional DeepSeek Harness engine (dsh_engine.py): only when coder.env says CODER_ENGINE=dsh; it needs Node.js 24
DSH=0; grep -qs '^CODER_ENGINE=dsh$' /etc/kalpa/coder.env && DSH=1
NM=22; [ "$DSH" = 1 ] && NM=24
echo "1/4 git + Node.js $NM"
# skip apt when the tools are there; otherwise wait for unattended-upgrades to release the dpkg lock
if ! { command -v git && command -v xz && command -v curl; } >/dev/null 2>&1; then
  DEBIAN_FRONTEND=noninteractive apt-get -y -qq -o DPkg::Lock::Timeout=600 install git xz-utils ca-certificates curl >/dev/null
fi
if ! node -e "process.exit(+process.versions.node.split('.')[0] < $NM)" 2>/dev/null; then
  base=https://nodejs.org/dist/latest-v$NM.x; t=$(mktemp -d)
  curl -fsSL "$base/SHASUMS256.txt" -o "$t/SHASUMS256.txt"
  f=$(grep -oE "node-v$NM\.[0-9.]+-linux-$NA\.tar\.xz" "$t/SHASUMS256.txt" | head -1)
  curl -fsSL "$base/$f" -o "$t/$f"
  (cd "$t" && grep " $f\$" SHASUMS256.txt | sha256sum -c --quiet -)
  rm -rf /opt/node && mkdir -p /opt/node && tar -xJf "$t/$f" -C /opt/node --strip-components=1 && rm -rf "$t"
  ln -sf /opt/node/bin/node /opt/node/bin/npm /opt/node/bin/npx /usr/local/bin/
fi
echo "node $(node -v)"

echo "2/4 Claude Code CLI"
mkdir -p /opt/kalpa-coder/npm
npm install -g -s --no-fund --no-audit --prefix /opt/kalpa-coder/npm @anthropic-ai/claude-code@latest
echo "claude $(/opt/kalpa-coder/npm/bin/claude --version 2>/dev/null | head -1)"
if [ "$DSH" = 1 ]; then  # pinned version from dsh_engine.py (developer preview, breaking changes between releases)
  V=$(grep -oE '^DSH_VERSION = "[^"]+"' dsh_engine.py | cut -d'"' -f2)
  npm install -g -s --no-fund --no-audit --prefix /opt/kalpa-coder/npm "@deepseek-ai/dsh@$V"
  echo "dsh $(/opt/kalpa-coder/npm/bin/dsh --version 2>/dev/null | head -1) (DeepSeek Harness engine on)"
fi

echo "3/4 User and folders"
id kalpacoder >/dev/null 2>&1 || useradd -m -s /bin/bash kalpacoder
install -d -m 755 /var/lib/kalpa-coder
install -d -o kalpacoder -g kalpacoder -m 750 /var/lib/kalpa-coder/repo
install -d -m 700 /etc/kalpa
[ -f /etc/kalpa/coder.env ] || { umask 077; : > /etc/kalpa/coder.env; }
chmod 600 /etc/kalpa/coder.env

echo "4/4 Coder + timer"
install -m 755 kalpa_coder.py /usr/local/bin/kalpa-coder
install -m 644 dsh_engine.py /usr/local/bin/dsh_engine.py   # imported only when CODER_ENGINE=dsh
install -m 644 kalpa-coder.service kalpa-coder.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now kalpa-coder.timer >/dev/null
echo "OK timer: $(systemctl is-active kalpa-coder.timer); RAM $(free -m | awk '/Mem:/{print $2}') MB"
grep -q '^OPENROUTER_API_KEY=.' /etc/kalpa/coder.env && echo "OpenRouter key: present" || echo "OpenRouter key: missing"
[ -s /etc/kalpa/gh_token ] && echo "GitHub token: present" || echo "GitHub token: missing (coder skips until it is added)"
