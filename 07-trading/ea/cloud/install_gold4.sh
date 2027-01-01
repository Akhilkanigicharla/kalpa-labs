#!/usr/bin/env bash
# A601 (1 Jan 2027): KalpaGold4 (the joined formula and its grid, from the gold brain thread) on two more XAUUSD M5 charts
# beside EA_XAUUSD, DEMO ONLY (the bot refuses a real-money account itself). Sourced by setup_mt5_free_cloud.sh when
# GOLD4=1, after the saved charts are dropped and before MT5 starts; uses its run/ok and MT5_DIR/MT5_USER, and never stops the script:
# a problem here only skips KalpaGold4.
# Nothing of EA_XAUUSD changes: it stays on the start-up chart. Chart files: UTF-16 with BOM, as MT5 writes them.
# A669: a main-bot build that passed MetaTrader's tester replaces the one just compiled here from the same source, so what runs is what was tested
T5="${EA_DIR}/${EA_NAME}.tested.ex5"
if [ -f "$T5" ]; then echo "    main bot: compiled here $(sha256sum < "${EA_DIR}/${EA_NAME}.ex5" | cut -c1-16), tested build $(sha256sum < "$T5" | cut -c1-16)"
  cp -f "$T5" "${EA_DIR}/${EA_NAME}.ex5"; chown "${MT5_USER}:${MT5_USER}" "${EA_DIR}/${EA_NAME}.ex5"; ok "main bot is the tested build"; fi
G4_SRC="$(dirname "${SRC_DIR}")/kalpa_gold4"
if [ ! -d "${G4_SRC}" ]; then echo "    KalpaGold4 NOT installed: kalpa_gold4 folder not in the kit"; return 0; fi
G4_DIR="${MT5_DIR}/MQL5/Experts/KalpaGold4"
run mkdir -p "$G4_DIR" "${MT5_DIR}/MQL5/Presets" "${MT5_DIR}/MQL5/Files" "${MT5_DIR}/MQL5/Profiles/Charts/Default"
# A603: KalpaGold4 includes the brain files of the main EA by a repo path, so it is built by the "KalpaGold4 compile"
# workflow (MetaEditor, 0 errors needed) and its .ex5 comes in the kit; no source goes on the server.
if [ ! -f "${G4_SRC}/KalpaGold4.ex5" ]; then echo "    KalpaGold4 NOT installed: no KalpaGold4.ex5 in the kit. EA_XAUUSD starts as before."; return 0; fi
[ -f "${G4_DIR}/KalpaGold4.ex5" ] && ! cmp -s "${G4_SRC}/KalpaGold4.ex5" "${G4_DIR}/KalpaGold4.ex5" && cp -f "${G4_DIR}/KalpaGold4.ex5" /root/kalpa_prev_KalpaGold4.ex5   # A608: the last one, to go back to
run cp -f "${G4_SRC}/KalpaGold4.ex5" "$G4_DIR/"; rm -f "${G4_DIR}/KalpaGold4.mq5"
# A608: the weekend relearn's brain files, only when the kit carries them (kalpa_gold4/brain/*.bin); the bots check each file and keep
# their built-in brain when a file fails its checks. Old files are kept as *.bin.prev to go back to (A669: only when the file changes).
for b in "${G4_SRC}"/brain/kalpa_brain_*.bin; do [ -f "$b" ] || continue; f="${MT5_DIR}/MQL5/Files/$(basename "$b")"
  [ -f "$f" ] && ! cmp -s "$b" "$f" && cp -f "$f" "$f.prev"; cp -f "$b" "$f"; chown "${MT5_USER}:${MT5_USER}" "$f"; ok "brain file $(basename "$b") ($(stat -c %s "$f") bytes)"; done
run cp -f "${G4_SRC}"/Gold4_*.set "${MT5_DIR}/MQL5/Presets/"
chown -R "${MT5_USER}:${MT5_USER}" "$G4_DIR" "${MT5_DIR}/MQL5/Presets" "${MT5_DIR}/MQL5/Profiles"
ok "KalpaGold4.ex5 in place ($(stat -c %s "${G4_DIR}/KalpaGold4.ex5") bytes)"

# one chart file: $1 file name, $2 chart id, $3 settings file (name=value lines become the chart's inputs), $4 bot (default KalpaGold4), $5 its folder
g4_chart() {
  local bot="${4:-KalpaGold4}" dir="${5:-$G4_SRC}"
  local out="${MT5_DIR}/MQL5/Profiles/Charts/Default/$1" tmp; tmp="$(mktemp)"
  {
    printf '<chart>\nid=%s\nsymbol=XAUUSD\ndescription=Gold vs US Dollar\nperiod_type=0\nperiod_size=5\ndigits=2\n' "$2"
    printf 'scale=4\nmode=1\nfore=0\ngrid=0\nvolume=0\nscroll=1\nshift=1\nshift_size=20.000000\nohlc=0\ntradelines=1\ntradehistory=1\nwindow_type=1\n'
    printf '\n<expert>\nname=%s\npath=Experts\\%s\\%s.ex5\nexpertmode=5\n<inputs>\n' "$bot" "$bot" "$bot"
    grep -E '^[A-Za-z_][A-Za-z0-9_]*=' "${dir}/$3" | tr -d '\r'
    printf '</inputs>\n</expert>\n\n<window>\nheight=100\n<indicator>\nname=Main\npath=\napply=1\nshow_data=1\n</indicator>\n</window>\n</chart>\n'
  } | sed 's/$/\r/' > "$tmp"
  { printf '\xff\xfe'; iconv -f UTF-8 -t UTF-16LE "$tmp"; } > "$out"; rm -f "$tmp"
  chown "${MT5_USER}:${MT5_USER}" "$out"
}
g4_chart chart02.chr 133000000000000402 Gold4_formula_demo.set
g4_chart chart03.chr 133000000000000403 Gold4_grid_demo.set
ok "KalpaGold4 on two XAUUSD M5 charts: formula (magic 770400-03) and grid (770500-03)"

# A604: KalpaHalf (about 10 trades a day with the formula and the grid), its own XAUUSD M5 chart, magic 770900-770947
H_SRC="$(dirname "${SRC_DIR}")/kalpa_half"
if [ -f "${H_SRC}/KalpaHalf.ex5" ]; then
  run mkdir -p "${MT5_DIR}/MQL5/Experts/KalpaHalf"; [ -f "${MT5_DIR}/MQL5/Experts/KalpaHalf/KalpaHalf.ex5" ] && ! cmp -s "${H_SRC}/KalpaHalf.ex5" "${MT5_DIR}/MQL5/Experts/KalpaHalf/KalpaHalf.ex5" && cp -f "${MT5_DIR}/MQL5/Experts/KalpaHalf/KalpaHalf.ex5" /root/kalpa_prev_KalpaHalf.ex5
  run cp -f "${H_SRC}/KalpaHalf.ex5" "${MT5_DIR}/MQL5/Experts/KalpaHalf/"
  run cp -f "${H_SRC}"/Half_*.set "${MT5_DIR}/MQL5/Presets/"; chown -R "${MT5_USER}:${MT5_USER}" "${MT5_DIR}/MQL5/Experts/KalpaHalf" "${MT5_DIR}/MQL5/Presets"
  g4_chart chart04.chr 133000000000000404 Half_ten_a_day_demo.set KalpaHalf "$H_SRC"
  ok "KalpaHalf on its own XAUUSD M5 chart (magic 770900-770947, settings Half_ten_a_day_demo.set)"
else echo "    KalpaHalf NOT installed: no KalpaHalf.ex5 in the kit"; fi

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
