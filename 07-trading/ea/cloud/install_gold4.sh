#!/usr/bin/env bash
# A601 (1 Jan 2027): KalpaGold4 (the joined formula and its grid, from the gold brain thread) on two more XAUUSD M5 charts
# beside EA_XAUUSD, DEMO ONLY (the bot refuses a real-money account itself). Sourced by setup_mt5_free_cloud.sh when
# GOLD4=1, after the saved charts are dropped and before MT5 starts; uses its run/ok/as_mt5 and never stops the script: a problem here only skips KalpaGold4; and MT5_DIR/MT5_USER.
# Nothing of EA_XAUUSD changes: it stays on the start-up chart. Chart files: UTF-16 with BOM, as MT5 writes them.
G4_SRC="$(dirname "${SRC_DIR}")/kalpa_gold4"
if [ ! -f "${G4_SRC}/KalpaGold4.mq5" ]; then echo "    KalpaGold4 NOT installed: kalpa_gold4 folder not in the kit"; return 0; fi
G4_DIR="${MT5_DIR}/MQL5/Experts/KalpaGold4"
run mkdir -p "$G4_DIR" "${MT5_DIR}/MQL5/Presets" "${MT5_DIR}/MQL5/Files" "${MT5_DIR}/MQL5/Profiles/Charts/Default"
run cp -f "${G4_SRC}/KalpaGold4.mq5" "$G4_DIR/"; rm -f "${G4_DIR}/KalpaGold4.ex5"
run cp -f "${G4_SRC}"/Gold4_*.set "${MT5_DIR}/MQL5/Presets/"
chown -R "${MT5_USER}:${MT5_USER}" "$G4_DIR" "${MT5_DIR}/MQL5/Presets" "${MT5_DIR}/MQL5/Profiles"
as_mt5 wine "C:/Program Files/MetaTrader 5/MetaEditor64.exe" /portable "/compile:C:/Program Files/MetaTrader 5/MQL5/Experts/KalpaGold4/KalpaGold4.mq5" "/log:C:/users/${MT5_USER}/compile_gold4.log" || true
for _ in $(seq 1 36); do [ -f "${G4_DIR}/KalpaGold4.ex5" ] && break; sleep 5; done
if [ ! -f "${G4_DIR}/KalpaGold4.ex5" ]; then
  iconv -f UTF-16 -t UTF-8 "${PREFIX}/drive_c/users/${MT5_USER}/compile_gold4.log" 2>/dev/null | tail -n 20
  echo "    KalpaGold4 NOT installed: it did not compile. EA_XAUUSD starts as before."; return 0
fi
ok "compiled: KalpaGold4.ex5"

# one chart file: $1 file name, $2 chart id, $3 settings file (name=value lines become the chart's inputs)
g4_chart() {
  local out="${MT5_DIR}/MQL5/Profiles/Charts/Default/$1" tmp; tmp="$(mktemp)"
  {
    printf '<chart>\nid=%s\nsymbol=XAUUSD\ndescription=Gold vs US Dollar\nperiod_type=0\nperiod_size=5\ndigits=2\n' "$2"
    printf 'scale=4\nmode=1\nfore=0\ngrid=0\nvolume=0\nscroll=1\nshift=1\nshift_size=20.000000\nohlc=0\ntradelines=1\ntradehistory=1\nwindow_type=1\n'
    printf '\n<expert>\nname=KalpaGold4\npath=Experts\\KalpaGold4\\KalpaGold4.ex5\nexpertmode=5\n<inputs>\n'
    grep -E '^[A-Za-z_][A-Za-z0-9_]*=' "${G4_SRC}/$3" | tr -d '\r'
    printf '</inputs>\n</expert>\n\n<window>\nheight=100\n<indicator>\nname=Main\npath=\napply=1\nshow_data=1\n</indicator>\n</window>\n</chart>\n'
  } | sed 's/$/\r/' > "$tmp"
  { printf '\xff\xfe'; iconv -f UTF-8 -t UTF-16LE "$tmp"; } > "$out"; rm -f "$tmp"
  chown "${MT5_USER}:${MT5_USER}" "$out"
}
g4_chart chart02.chr 133000000000000402 Gold4_formula_demo.set
g4_chart chart03.chr 133000000000000403 Gold4_grid_demo.set
ok "KalpaGold4 on two XAUUSD M5 charts: formula (magic 770400-03) and grid (770500-03)"

# daily gate file (two public FRED files, no key); the bot reads MQL5/Files/gold4_gate.csv
install -m 0755 "${G4_SRC}/gold4_gate.py" /usr/local/bin/kalpa-gold4-gate.py
cat > /etc/systemd/system/kalpa-gold4-gate.service <<EOF
[Unit]
Description=Daily gate file for KalpaGold4 (FRED real yields and dollar)
After=network-online.target
[Service]
Type=oneshot
User=${MT5_USER}
TimeoutStartSec=300
ExecStart=/usr/bin/python3 -I /usr/local/bin/kalpa-gold4-gate.py "${MT5_DIR}/MQL5/Files/gold4_gate.csv"
EOF
cat > /etc/systemd/system/kalpa-gold4-gate.timer <<'EOF'
[Unit]
Description=Write the KalpaGold4 gate file each day and after boot
[Timer]
OnBootSec=3min
OnCalendar=*-*-* 00:30:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
EOF
systemctl daemon-reload; systemctl enable --now kalpa-gold4-gate.timer
systemctl start kalpa-gold4-gate.service || echo "    gate file not written now (FRED busy?); the timer tries again"
[ -f "${MT5_DIR}/MQL5/Files/gold4_gate.csv" ] && ok "gate file: $(cat "${MT5_DIR}/MQL5/Files/gold4_gate.csv")"
