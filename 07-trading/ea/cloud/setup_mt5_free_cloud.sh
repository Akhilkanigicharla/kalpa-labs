#!/usr/bin/env bash
# A334: run the Kalpa gold EA 24/5 on a FREE Oracle Cloud server (Always Free tier), no PC needed.
#
#   Works on:  Oracle "VM.Standard.E2.1.Micro" (x86, 1 GB RAM)  -> normal Wine (WineHQ stable) + 4 GB swap
#              Oracle "VM.Standard.A1.Flex"   (ARM, 2 OCPU + 12 GB free in total; use 1 OCPU + 6 GB) -> Hangover 11.4 (Wine for ARM; Box64 is
#              detected by MT5 as a debugger, see research notes in 07-trading/ea/cloud/README.md)
#   OS:        Ubuntu 24.04 (Canonical image in the Oracle console)
#
# What it does (each step prints OK/FAIL):
#   1. swap file (so MT5 fits in 1 GB RAM)
#   2. Wine (x86) or Hangover (ARM), Xvfb (invisible screen), x11vnc (optional remote view over SSH)
#   3. MetaTrader 5 from metaquotes' official installer
#   4. the EA: downloads the zip you give it (or uses ./EA_XAUUSD), copies it into MQL5/Experts
#   5. COMPILES the EA with MetaEditor and prints the error count + log (send it to Claude if > 0)
#   6. asks YOU for the MT5 login, server and password (demo, then E8) (typed here only; stored in a file only
#      root and the mt5 user can read; never sent anywhere else)
#   MT5 runs in /portable mode so MQL5/ lives inside the install folder (as in the ARM write-up).
#   7. systemd services: invisible screen + MT5 with the EA on XAUUSD H1, auto-start on boot,
#      restart within 1 minute if MT5 dies, plus a 5-minute watchdog
#
# Usage on the server (after SSH):   sudo bash setup_mt5_free_cloud.sh [path-or-https-url-of-EA-zip]
# Dry run (prints the plan only):     DRY_RUN=1 bash setup_mt5_free_cloud.sh
set -euo pipefail

MT5_USER="mt5"
HOME_DIR="/home/${MT5_USER}"
PREFIX="${HOME_DIR}/.wine"
MT5_DIR="${PREFIX}/drive_c/Program Files/MetaTrader 5"
EA_NAME="EA_XAUUSD"
SWAP_GB="${SWAP_GB:-4}"
HANGOVER_VER="11.4"
DRY_RUN="${DRY_RUN:-0}"
EA_SRC="${1:-}"

say()  { printf '\n==> %s\n' "$*"; }
ok()   { printf '    OK   %s\n' "$*"; }
fail() { printf '    FAIL %s\n' "$*" >&2; exit 1; }
run()  { if [ "$DRY_RUN" = "1" ]; then printf '    would run: %s\n' "$*"; else "$@"; fi; }
as_mt5() { run sudo -u "$MT5_USER" env WINEPREFIX="$PREFIX" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:99 "$@"; }

ARCH="$(uname -m)"
say "Machine: ${ARCH}, $(grep -c ^processor /proc/cpuinfo) CPU, $(awk '/MemTotal/{printf "%.1f GB", $2/1048576}' /proc/meminfo) RAM"
case "$ARCH" in
  x86_64) MODE="wine" ;;
  aarch64) MODE="hangover" ;;
  *) fail "unsupported CPU type ${ARCH} (need x86_64 or aarch64)" ;;
esac
ok "install mode: ${MODE}"
if [ "$DRY_RUN" != "1" ] && [ "$(id -u)" != "0" ]; then fail "run with sudo"; fi

say "1/7 Swap ${SWAP_GB} GB"
if swapon --show | grep -q /swapfile; then ok "swap already on"; else
  run fallocate -l "${SWAP_GB}G" /swapfile
  run chmod 600 /swapfile
  run mkswap /swapfile
  run swapon /swapfile
  if [ "$DRY_RUN" != "1" ]; then grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab; fi
  ok "swap on"
fi

say "2/7 Wine + invisible screen"
# A480: a redeploy (KEEP_LOGIN=1) on a server where wine and MT5 already work skips the installs, so the
# wine-staging build that runs MT5 is not upgraded under it.
SKIP_INSTALL=0
if [ "${KEEP_LOGIN:-0}" = "1" ] && [ "$DRY_RUN" != "1" ] && command -v wine >/dev/null 2>&1 && [ -f "${MT5_DIR}/terminal64.exe" ]; then
  SKIP_INSTALL=1; ok "redeploy: wine and MT5 already installed, installs skipped"
  systemctl stop kalpa-watchdog.timer kalpa-mt5 2>/dev/null || true; pkill -f terminal64.exe || true; sleep 3   # step 7 starts both again
fi
if [ "$SKIP_INSTALL" = "0" ]; then
run apt-get update -qq
run env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq xvfb x11vnc cabextract curl unzip ca-certificates
if [ "$MODE" = "wine" ]; then
  run dpkg --add-architecture i386
  run mkdir -pm755 /etc/apt/keyrings
  run curl -fsSL -o /etc/apt/keyrings/winehq-archive.key https://dl.winehq.org/wine-builds/winehq.key
  run curl -fsSL -o /etc/apt/sources.list.d/winehq-noble.sources https://dl.winehq.org/wine-builds/ubuntu/dists/noble/winehq-noble.sources
  run apt-get update -qq
  # 27 Nov 2026 first real run: wine-stable 11.0 and 10.0 both tripped MT5's anti-debugger check ("A debugger
  # has been found running in your system"). wine-staging (what MetaQuotes' own mt5linux.sh installs) ran MT5.
  run apt-mark unhold winehq-stable wine-stable wine-stable-amd64 wine-stable-i386:i386 >/dev/null 2>&1 || true
  run env DEBIAN_FRONTEND=noninteractive apt-get remove -y -qq winehq-stable wine-stable wine-stable-amd64 "wine-stable-i386:i386" >/dev/null 2>&1 || true
  run env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --install-recommends winehq-staging libegl1 libgl1
else
  TMP="$(mktemp -d)"
  run curl -fsSL -o "${TMP}/hangover.tar" "https://github.com/AndreRH/hangover/releases/download/hangover-${HANGOVER_VER}/hangover_${HANGOVER_VER}_ubuntu2404_noble_arm64.tar"
  run tar -xf "${TMP}/hangover.tar" -C "$TMP"
  run dpkg -r fonts-wine libwine wine64 || true
  for deb in "${TMP}"/hangover-libwow64fex_*_arm64.deb "${TMP}"/hangover-libarm64ecfex_*_arm64.deb \
             "${TMP}"/hangover-wowbox64_*_arm64.deb "${TMP}"/hangover-wine_*_arm64.deb; do
    run env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$deb"
  done
fi
fi   # SKIP_INSTALL
if [ "$DRY_RUN" != "1" ]; then wine --version >/dev/null || fail "wine not working"; ok "$(wine --version)"; fi

say "3/7 MetaTrader 5"
id "$MT5_USER" >/dev/null 2>&1 || run useradd -m -s /bin/bash "$MT5_USER"
if [ "$DRY_RUN" != "1" ] && ! pgrep -f "Xvfb :99" >/dev/null; then (Xvfb :99 -screen 0 1024x768x24 >/dev/null 2>&1 &); sleep 2; fi
as_mt5 wineboot --init
if [ -f "${MT5_DIR}/terminal64.exe" ]; then ok "MT5 already installed"; else
  run curl -fsSL -o /tmp/mt5setup.exe https://download.mql5.com/cdn/web/metaquotes.software.corp/mt5/mt5setup.exe
  run chmod 644 /tmp/mt5setup.exe
  # 27 Nov 2026 first real run: mt5setup quit without installing. MetaQuotes' own mt5linux.sh sets Windows 11
  # mode and installs the WebView2 runtime first (fetched 27 Nov 2026 from download.mql5.com/.../mt5linux.sh).
  as_mt5 winecfg -v=win11 || true
  run curl -fsSL -o /tmp/webview2.exe "https://msedge.sf.dl.delivery.mp.microsoft.com/filestreamingservice/files/f2910a1e-e5a6-4f17-b52d-7faf525d17f8/MicrosoftEdgeWebview2Setup.exe"
  run chmod 644 /tmp/webview2.exe
  as_mt5 timeout 900 wine /tmp/webview2.exe /silent /install || true
  as_mt5 timeout 1200 wine /tmp/mt5setup.exe /auto || true
  if [ "$DRY_RUN" != "1" ]; then
    for _ in $(seq 1 60); do [ -f "${MT5_DIR}/terminal64.exe" ] && break; sleep 10; done
    [ -f "${MT5_DIR}/terminal64.exe" ] || fail "MT5 did not install (send Claude: journalctl -n 50)"
  fi
  run pkill -f terminal64.exe || true
  ok "MT5 installed"
fi

say "4/7 The EA"
EA_DIR="${MT5_DIR}/MQL5/Experts/${EA_NAME}"
if [ -n "$EA_SRC" ]; then
  W="$(mktemp -d)"
  case "$EA_SRC" in
    https://*) run curl -fsSL -o "${W}/ea.zip" "$EA_SRC" ;;
    *) run cp "$EA_SRC" "${W}/ea.zip" ;;
  esac
  run unzip -q -o "${W}/ea.zip" -d "$W"
  SRC_DIR="$(find "$W" -maxdepth 3 -type d -name "$EA_NAME" | head -1)"
  if [ -z "$SRC_DIR" ] && [ "$DRY_RUN" != "1" ]; then  # the whole kit zip was given: open the EA zip inside it
    find "$W" -maxdepth 2 -name '*.zip' ! -path "${W}/ea.zip" -exec unzip -q -o {} -d "${W}/inner" \;
    SRC_DIR="$(find "${W}/inner" -maxdepth 3 -type d -name "$EA_NAME" 2>/dev/null | head -1)"
  fi
elif [ -d "./${EA_NAME}" ]; then SRC_DIR="./${EA_NAME}"
else SRC_DIR=""; fi
if [ "$DRY_RUN" != "1" ]; then [ -n "$SRC_DIR" ] && [ -f "${SRC_DIR}/${EA_NAME}.mq5" ] || fail "EA folder ${EA_NAME} not found (give the zip path)"; fi
run mkdir -p "$(dirname "$EA_DIR")"
# A499 (18 Dec): keep the last good build, so a failed compile can put the running bot back instead of leaving it stopped
PREV_EX5="/root/kalpa_prev_${EA_NAME}.ex5"
if [ "$DRY_RUN" != "1" ] && [ -f "${EA_DIR}/${EA_NAME}.ex5" ]; then cp -f "${EA_DIR}/${EA_NAME}.ex5" "$PREV_EX5"; fi
run rm -rf "$EA_DIR"
run cp -r "${SRC_DIR:-./${EA_NAME}}" "$EA_DIR"
# A337: firm presets (.set) go to MQL5/Presets; PRESET=E8_Pro_10K_challenge.set picks one at start-up
PRESET="${PRESET:-E8_Pro_10K_v12_challenge.set}"   # A480: v1.2 with E8 rails, log-only until armed
SYMBOL="${SYMBOL:-XAUUSD}"
[[ "$PRESET" =~ ^[A-Za-z0-9._-]+\.set$ ]] || fail "PRESET must be a .set file name"
[[ "$SYMBOL" =~ ^[A-Za-z0-9._#-]{3,20}$ ]] || fail "SYMBOL looks wrong"
PRESET_SRC="$(dirname "${SRC_DIR:-./${EA_NAME}}")/presets"
run mkdir -p "${MT5_DIR}/MQL5/Presets"
if [ -d "$PRESET_SRC" ]; then run cp "$PRESET_SRC"/*.set "${MT5_DIR}/MQL5/Presets/"; fi
if [ "$DRY_RUN" != "1" ]; then [ -f "${MT5_DIR}/MQL5/Presets/${PRESET}" ] || fail "preset ${PRESET} not found in the zip"; fi
run chown -R "${MT5_USER}:${MT5_USER}" "$HOME_DIR"
ok "EA copied (preset ${PRESET}, symbol ${SYMBOL})"

say "5/7 Compile the EA"
LOG="${HOME_DIR}/compile.log"
# A499 (18 Dec): two compiles in a row quit without a log after a stopped terminal; a fresh wineserver and the screen first
as_mt5 wineserver -k 2>/dev/null || true; sleep 2
pgrep -f "Xvfb :99" >/dev/null || systemctl restart kalpa-xvfb 2>/dev/null || true; sleep 2
# A499 (18 Dec 01:35 UTC): MetaQuotes shipped an MT5 update; MetaEditor and the terminal then only start the updater
# (logs: LiveUpdate start ...\liveupdate\terminal64.exe /update), and the old pkill killed it. Let the update finish first.
if [ "$DRY_RUN" != "1" ]; then
  # A499c: "|| true" because with set -euo pipefail a failed ls (no update waiting) ended the whole script silently (18 Dec 06:13 UTC)
  LU="$(ls "${PREFIX}"/drive_c/users/"${MT5_USER}"/AppData/Roaming/MetaQuotes/Terminal/*/liveupdate/terminal64.exe 2>/dev/null | head -1 || true)"
  if [ -n "$LU" ]; then
    LUW="C:${LU#"${PREFIX}/drive_c"}"
    echo "    MT5 update waiting: running it (up to 15 minutes)"
    as_mt5 timeout 900 wine "$LUW" /update "/path:C:\\Program Files\\MetaTrader 5" /portable || true
    for _ in $(seq 1 90); do pgrep -f "liveupdate" >/dev/null || break; sleep 10; done
    as_mt5 wineserver -k 2>/dev/null || true; sleep 2
    ok "MT5 update step done ($(date -r "${MT5_DIR}/terminal64.exe" +%Y-%m-%d 2>/dev/null))"
  fi
fi
as_mt5 wine "C:/Program Files/MetaTrader 5/MetaEditor64.exe" /portable "/compile:C:/Program Files/MetaTrader 5/MQL5/Experts/${EA_NAME}/${EA_NAME}.mq5" "/log:C:/users/${MT5_USER}/compile.log" || true
if [ "$DRY_RUN" != "1" ]; then
  # A499c (18 Dec 06:10 UTC): right after an MT5 update, wine returned before MetaEditor finished; the .ex5 landed
  # 12 s after the script had given up. Wait up to 3 minutes for the build while MetaEditor is still running.
  for i in $(seq 1 36); do
    [ -f "${EA_DIR}/${EA_NAME}.ex5" ] && break
    [ "$i" -gt 6 ] && ! pgrep -fi "metaeditor64" >/dev/null && break   # 30 s grace: MetaEditor may restart itself after an update
    sleep 5
  done
  CL="${PREFIX}/drive_c/users/${MT5_USER}/compile.log"
  [ -f "$CL" ] && iconv -f UTF-16 -t UTF-8 "$CL" > "$LOG" 2>/dev/null || cp "$CL" "$LOG" 2>/dev/null || true
  # 27 Nov 2026 first real run: MetaEditor /compile quit silently under Wine, but the terminal compiles new
  # .mq5 sources in MQL5/Experts at start-up (EA_XAUUSD.ex5 appeared within 60 s). Use that as the fallback.
  if [ ! -f "${EA_DIR}/${EA_NAME}.ex5" ]; then
    as_mt5 timeout 300 wine "C:/Program Files/MetaTrader 5/terminal64.exe" /portable || true
    for _ in $(seq 1 60); do pgrep -f "liveupdate" >/dev/null || break; sleep 10; done   # A499: never kill an update half way
    for _ in $(seq 1 36); do [ -f "${EA_DIR}/${EA_NAME}.ex5" ] && break; pgrep -fi "metaeditor64" >/dev/null || break; sleep 5; done   # A499c
    pkill -f terminal64.exe || true; sleep 3
  fi
  if [ -f "${EA_DIR}/${EA_NAME}.ex5" ]; then ok "compiled: ${EA_NAME}.ex5"; else
    echo "    The EA did not compile. Last lines of the log (send these to Claude):"
    tail -n 40 "$LOG" 2>/dev/null || echo "    (no log)"
    if [ -f "$PREV_EX5" ]; then                     # A499: put the last good build back and start the bot again
      cp -f "$PREV_EX5" "${EA_DIR}/${EA_NAME}.ex5"; chown "${MT5_USER}:${MT5_USER}" "${EA_DIR}/${EA_NAME}.ex5"
      systemctl start kalpa-xvfb kalpa-mt5 kalpa-watchdog.timer 2>/dev/null || true
      echo "    the previous build was put back and the bot started again (new settings file, old code)"
    fi
    fail "compile errors"
  fi
  grep -iE "result|error|warning" "$LOG" | tail -n 5 || true
fi

say "6/7 Your MT5 login: demo first, then the prop-firm account (typed here only)"
INI="${PREFIX}/drive_c/kalpa_start.ini"   # MT5 reads "/" as a new switch and splits at spaces, so: C:\kalpa_start.ini (27 Nov 2026 first run)
if [ "$DRY_RUN" = "1" ]; then
  printf '    would ask for login / server / password and write %s (chmod 600)\n' "$INI"
elif [ "${KEEP_LOGIN:-0}" = "1" ]; then
  # A480: redeploy without typing (GitHub Actions): keep the saved login, change only the preset and symbol.
  # The password never leaves this server.
  [ -f "$INI" ] && grep -q '^Login=' "$INI" || fail "KEEP_LOGIN=1 but no saved MT5 login yet: run this script once by hand"
  sed -i "s/^ExpertParameters=.*/ExpertParameters=${PRESET}/; s/^Symbol=.*/Symbol=${SYMBOL}/" "$INI"
  NEW_ACCOUNT=0
  ok "saved login kept (account $(sed -n 's/^Login=//p' "$INI" | sed 's/.*\(....\)$/...\1/')), preset ${PRESET}"
else
  read -r -p "    MT5 login number: " LOGIN
  read -r -p "    MT5 server (exactly as shown by your broker or prop firm): " SERVER
  IFS= read -r -s -p "    MT5 password (not shown): " PASS; echo
  [[ "$LOGIN" =~ ^[0-9]{4,12}$ ]] || fail "login must be the account number"
  [[ "$SERVER" =~ ^[A-Za-z0-9._-]{3,64}$ ]] || fail "server name looks wrong"
  # Release check 27 Nov: the EA's state files (target/floor lock, day stats) are not per account,
  # so a new login (demo -> E8 -> funded) must start clean or the demo's lock would block E8
  OLD_LOGIN="$(sed -n 's/^Login=//p' "$INI" 2>/dev/null || true)"
  NEW_ACCOUNT=0; [ "$OLD_LOGIN" != "$LOGIN" ] && NEW_ACCOUNT=1
  umask 077
  cat > "$INI" <<EOF
[Common]
Login=${LOGIN}
Password=${PASS}
Server=${SERVER}
KeepPrivate=1
NewsEnable=1
[Experts]
AllowLiveTrading=1
AllowDllImport=0
Enabled=1
Account=0
Profile=0
[StartUp]
Expert=${EA_NAME}\\${EA_NAME}
ExpertParameters=${PRESET}
Symbol=${SYMBOL}
Period=H1
EOF
  unset PASS
  chown "${MT5_USER}:${MT5_USER}" "$INI"; chmod 600 "$INI"
  ok "login saved for the mt5 user only"
fi

say "7/7 Run forever (systemd)"
if [ "$DRY_RUN" != "1" ]; then
WINE_BIN="$(command -v wine)"
cat > /etc/systemd/system/kalpa-xvfb.service <<EOF
[Unit]
Description=Invisible screen for MT5
[Service]
ExecStart=/usr/bin/Xvfb :99 -screen 0 1024x768x24
Restart=always
User=${MT5_USER}
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/kalpa-mt5.service <<EOF
[Unit]
Description=MetaTrader 5 running the Kalpa gold EA
After=network-online.target kalpa-xvfb.service
Wants=network-online.target
Requires=kalpa-xvfb.service
[Service]
User=${MT5_USER}
Environment=WINEPREFIX=${PREFIX} DISPLAY=:99 WINEDEBUG=-all
ExecStart=${WINE_BIN} "C:/Program Files/MetaTrader 5/terminal64.exe" /portable /config:C:\\\\kalpa_start.ini
Restart=always
RestartSec=120
# 27 Nov 2026 first real run: MT5 LiveUpdate closes the terminal and finishes the update in a helper
# process; the default KillMode killed that helper, so the update never finished (restart loop x9).
KillMode=process
[Install]
WantedBy=multi-user.target
EOF
cat > /etc/systemd/system/kalpa-watchdog.service <<'EOF'
[Unit]
Description=Restart MT5 if terminal64 is not running
[Service]
Type=oneshot
ExecStart=/bin/sh -c 'pgrep -f "[t]erminal64[.]exe" >/dev/null || systemctl restart kalpa-mt5'
EOF
cat > /etc/systemd/system/kalpa-watchdog.timer <<'EOF'
[Unit]
Description=Check MT5 every 5 minutes
[Timer]
OnBootSec=5min
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
EOF
# A471: gold-news tone for the ML gate (GDELT, free, no key). Only the search query leaves the server; no account data.
NEWS_PY="$(dirname "$0")/news_tone.py"
[ -f "$NEWS_PY" ] || NEWS_PY="$(dirname "${SRC_DIR:-./x}")/cloud/news_tone.py"   # A480: or from the kit zip
if [ -f "$NEWS_PY" ]; then
install -m 0755 "$NEWS_PY" /usr/local/bin/kalpa-news-tone.py
mkdir -p "${MT5_DIR}/MQL5/Files"; chown "${MT5_USER}:${MT5_USER}" "${MT5_DIR}/MQL5/Files"
cat > /etc/systemd/system/kalpa-news.service <<EOF
[Unit]
Description=Daily gold-news tone file for the Kalpa gold EA (GDELT)
After=network-online.target
[Service]
Type=oneshot
User=${MT5_USER}
# A480: GDELT often answers 429 (busy); the fetcher backs off up to about 10 minutes a call
TimeoutStartSec=1500
ExecStart=/usr/bin/python3 /usr/local/bin/kalpa-news-tone.py "${MT5_DIR}/MQL5/Files/kalpa_news_tone.csv"
EOF
cat > /etc/systemd/system/kalpa-news.timer <<'EOF'
[Unit]
Description=Refresh the gold-news tone file every 30 minutes
[Timer]
OnBootSec=2min
OnUnitActiveSec=30min
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload; systemctl enable --now kalpa-news.timer; systemctl start kalpa-news.service || true
ok "news tone timer on (file: MQL5/Files/kalpa_news_tone.csv)"
fi
# A593: slow market numbers for the final brain (file: MQL5/Files/kalpa_market.csv)
MKT_SH="$(dirname "$0")/install_marketfeed.sh"
[ -f "$MKT_SH" ] || MKT_SH="$(dirname "${SRC_DIR:-./x}")/cloud/install_marketfeed.sh"
if [ -f "$MKT_SH" ]; then
  if bash "$MKT_SH" "${MT5_DIR}/MQL5/Files" "${MT5_USER}"; then ok "market feed timer on"; else echo "    market feed not installed (the brain then works without the slow numbers)"; fi
fi
# A481: read-only ML check feed for the private "Is the ML brain working?" page (no login or account data leaves)
FEED_SH="$(dirname "$0")/install_mlfeed.sh"
[ -f "$FEED_SH" ] || FEED_SH="$(dirname "${SRC_DIR:-./x}")/cloud/install_mlfeed.sh"
if [ -f "$FEED_SH" ]; then
  if bash "$FEED_SH"; then ok "ML check feed on"; else echo "    ML check feed not installed (the bot is not affected)"; fi
fi
# A480: kill switch, status and Telegram alerts (token only in /etc/kalpa/telegram.env, root, mode 600)
# the scripts sit next to this one, or in the kit zip's cloud/ folder
for t in kill status telegram; do
  for D in "$(dirname "$0")" "$(dirname "${SRC_DIR:-./x}")/cloud"; do
    if [ -f "$D/kalpa-$t.sh" ]; then install -m 0755 "$D/kalpa-$t.sh" "/usr/local/bin/kalpa-$t"; break; fi
  done
done
mkdir -p /etc/kalpa /var/lib/kalpa; chmod 700 /etc/kalpa
[ -f /etc/kalpa/telegram.env ] || printf '# Fill both, then the bot alerts reach Telegram within a minute.\nTG_TOKEN=\nTG_CHAT=\n' > /etc/kalpa/telegram.env
chmod 600 /etc/kalpa/telegram.env
cat > /etc/systemd/system/kalpa-telegram.service <<'UNIT'
[Unit]
Description=Send Kalpa gold EA alerts to Telegram
After=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/local/bin/kalpa-telegram
UNIT
cat > /etc/systemd/system/kalpa-telegram.timer <<'UNIT'
[Unit]
Description=Check for new gold EA alerts every minute
[Timer]
OnBootSec=2min
OnUnitActiveSec=1min
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload; systemctl enable --now kalpa-telegram.timer
ok "kill switch (sudo kalpa-kill stop|close|off) and Telegram alerts timer installed"
systemctl daemon-reload
systemctl stop kalpa-mt5 2>/dev/null || true; pkill -f terminal64.exe || true; sleep 3
# Release check 27 Nov: drop saved charts so only the start-up chart (new preset) runs the EA;
# a restored old chart would take the EA's one-instance lock with the old settings
rm -f "${MT5_DIR}/MQL5/Profiles/Charts/"*/chart*.chr
if [ "${NEW_ACCOUNT:-0}" = "1" ] && ls "${MT5_DIR}/MQL5/Files/"EA_XAUUSD_*.txt >/dev/null 2>&1; then
  B="${MT5_DIR}/MQL5/Files/old-account-$(date +%Y%m%d-%H%M%S)"
  mkdir -p "$B"; mv "${MT5_DIR}/MQL5/Files/"EA_XAUUSD_*.txt "$B/"; chown -R "${MT5_USER}:${MT5_USER}" "$B"
  ok "new login: old EA state moved to ${B}"
fi
pkill -f "^Xvfb :99" || true   # the temporary screen from step 3; the service takes over :99
systemctl enable kalpa-xvfb kalpa-mt5 kalpa-watchdog.timer
systemctl restart kalpa-xvfb kalpa-mt5 kalpa-watchdog.timer   # restart, so a re-run loads the new login, preset and EA
sleep 60
if pgrep -f terminal64.exe >/dev/null; then ok "MT5 is running with the EA"; else fail "MT5 not running: journalctl -u kalpa-mt5 -n 50"; fi
else
  echo "    would install kalpa-xvfb, kalpa-mt5 (Restart=always) and a 5-minute watchdog timer"
fi

say "Done. Check trades on the MT5 phone app with the same login."
echo "    Status:  systemctl status kalpa-mt5      Logs: journalctl -u kalpa-mt5 -n 50"
echo "    Stop:    sudo systemctl stop kalpa-mt5   (the EA stops; open trades keep their stop-loss)"
echo "    Kill:    sudo kalpa-kill stop   (no new trades)   sudo kalpa-kill close   (close all bot trades)   sudo kalpa-kill off"
echo "    Alerts:  sudo nano /etc/kalpa/telegram.env   (TG_TOKEN and TG_CHAT; alerts start within a minute)"
echo "    See the screen once (optional): on your PC run  ssh -L 5900:localhost:5900 ubuntu@SERVER_IP"
echo "             then on the server  x11vnc -display :99 -localhost -nopw -once  and open a VNC viewer at localhost:5900"
