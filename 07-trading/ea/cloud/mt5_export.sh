#!/usr/bin/env bash
# A606 (1 Jan 2027): read-only copy of the demo broker's prices for the gold brain's weekend relearn. Runs KalpaExport (no orders) in the
# SECOND MT5 copy that mt5_tester.sh made ("MT5 Tester": no charts, algo trading off), never in the live terminal. Usage (root):
#   mt5_export.sh <kit.zip> <jobs like XAUUSD:M1:2026.10.01,EURUSD:H1:2026.01.01>
set -euo pipefail
KIT="$1"; JOBS="$2"; [[ "$JOBS" =~ ^[A-Z0-9:.,]+$ ]] || { echo "bad jobs"; exit 2; }
U=mt5; PREFIX=/home/mt5/.wine; T="${PREFIX}/drive_c/Program Files/MT5 Tester"
as_mt5() { sudo -u "$U" env WINEPREFIX="$PREFIX" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:99 "$@"; }
# A608: one job at a time in the copy: stop a tester or export still running there (only processes under "MT5 Tester", never the live one)
pkill -f "MT5 Tester/terminal64" 2>/dev/null || true; pkill -f "MT5 Tester/metatester64" 2>/dev/null || true; pkill -f "MT5 Tester\\\\" 2>/dev/null || true; sleep 3
[ -f "${T}/terminal64.exe" ] || { echo "no second copy yet: run the tester workflow once first"; exit 3; }
W="$(mktemp -d)"; unzip -q -o "$KIT" -d "$W"; [ -f "${W}/kalpa_export/KalpaExport.ex5" ] || { echo "KalpaExport.ex5 not in the kit"; exit 3; }
mkdir -p "${T}/MQL5/Experts/KalpaExport" "${T}/MQL5/Files"; cp -f "${W}/kalpa_export/KalpaExport.ex5" "${T}/MQL5/Experts/KalpaExport/"
rm -f "${T}/MQL5/Files/"prices_*.csv "${T}/MQL5/Profiles/Charts/"*/chart*.chr 2>/dev/null || true
cat > "${T}/MQL5/Presets/KalpaExport.set" <<EOF
InpJobs=${JOBS}
InpTries=40
EOF
# the account the live terminal already uses (number and server only, read on this server; no password: the copy has it saved)
ACC="$(grep -aE '^(Login|Server)=' "${PREFIX}/drive_c/kalpa_start.ini" | tr -d '\r' | head -2)"
[ "$(grep -c . <<<"$ACC")" = "2" ] || { echo "account not found in the live start file"; exit 4; }
{ printf '[Common]\n%s\n' "$ACC"; cat <<'EOF'
[Experts]
Enabled=0
AllowLiveTrading=0
[StartUp]
Expert=KalpaExport\KalpaExport
ExpertParameters=KalpaExport.set
Symbol=XAUUSD
Period=M1
EOF
} > "${PREFIX}/drive_c/kalpa_export.ini"
chown -R "$U:$U" "$T" "${PREFIX}/drive_c/kalpa_export.ini"
echo "export start $(date -u +%H:%M:%S) UTC"
as_mt5 nice -n 19 timeout 900 wine "C:/Program Files/MT5 Tester/terminal64.exe" /portable "/config:C:\\kalpa_export.ini" || echo "terminal exit code $?"
pkill -f "MT5 Tester/terminal64" 2>/dev/null || true                       # only the copy's terminal, never the live one
echo "export end $(date -u +%H:%M:%S) UTC"
L="$(ls -t "${T}/MQL5/logs/"*.log 2>/dev/null | head -1)"; [ -n "$L" ] && iconv -f UTF-16 -t UTF-8 "$L" 2>/dev/null | tr -d '\r' | grep -a "EXPORT" | tail -n 12 | cut -c1-200
ls -la "${T}/MQL5/Files/"prices_*.csv 2>/dev/null || echo "no price files"
echo "FILES ${T}/MQL5/Files"
