#!/usr/bin/env bash
# A605 (1 Jan 2027): MetaTrader's own strategy tester on the demo server, in a SECOND portable copy of MT5, so the running terminal and
# its charts are never touched. Demo only: the copy uses the demo login already saved on this server (no password passes here), has no
# charts and algo trading off, and only runs the tester. Runs at low priority (nice 19). Usage (as root, from the tester workflow):
#   mt5_tester.sh <kit.zip> <bot folder> <bot name> <settings.set> <from YYYY.MM.DD> <to YYYY.MM.DD> <model 0|1|2|4> <deposit>
set -euo pipefail
KIT="$1"; BOTDIR="$2"; BOT="$3"; SET="$4"; FROM="$5"; TO="$6"; MODEL="$7"; DEP="$8"
for v in "$BOTDIR" "$BOT" "$SET"; do [[ "$v" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "bad name: $v"; exit 2; }; done
[[ "$FROM$TO" =~ ^[0-9.]{20}$ && "$MODEL" =~ ^[0124]$ && "$DEP" =~ ^[0-9]+$ ]] || { echo "bad dates, model or deposit"; exit 2; }
U=mt5; PREFIX=/home/mt5/.wine; LIVE="${PREFIX}/drive_c/Program Files/MetaTrader 5"; T="${PREFIX}/drive_c/Program Files/MT5 Tester"
as_mt5() { sudo -u "$U" env WINEPREFIX="$PREFIX" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:99 "$@"; }
# A608: one job at a time in the copy: stop a tester or export still running there (only processes under "MT5 Tester", never the live one)
pkill -f "MT5 Tester/terminal64" 2>/dev/null || true; pkill -f "MT5 Tester/metatester64" 2>/dev/null || true; pkill -f "MT5 Tester\\\\" 2>/dev/null || true; sleep 3
free -m | sed -n 2p; command -v rsync >/dev/null || apt-get install -y -qq rsync >/dev/null
# 1) the copy: program, config (saved demo login) and price history; never the live charts, logs, files or tester agents
if [ ! -f "${T}/terminal64.exe" ]; then
  mkdir -p "$T"
  rsync -a --exclude 'MQL5/Profiles/Charts/' --exclude 'MQL5/Files/' --exclude 'logs/' --exclude 'MQL5/logs/' --exclude 'Tester/' \
    --exclude 'MQL5/Experts/EA_XAUUSD/' --exclude 'MQL5/Experts/KalpaGold4/' --exclude 'MQL5/Experts/KalpaHalf/' "${LIVE}/" "${T}/"
  echo "copy made: $(du -sh "$T" | cut -f1)"
fi
rm -rf "${T}/MQL5/Profiles/Charts/"*/chart*.chr 2>/dev/null || true
# 2) the bot and its settings (the tester reads settings from MQL5/Profiles/Tester)
W="$(mktemp -d)"; unzip -q -o "$KIT" -d "$W"
[ -f "${W}/${BOTDIR}/${BOT}.ex5" ] && [ -f "${W}/${BOTDIR}/${SET}" ] || { echo "bot or settings not in the kit"; exit 3; }
mkdir -p "${T}/MQL5/Experts/${BOT}" "${T}/MQL5/Profiles/Tester" "${T}/reports"
cp -f "${W}/${BOTDIR}/${BOT}.ex5" "${T}/MQL5/Experts/${BOT}/"; cp -f "${W}/${BOTDIR}/${SET}" "${T}/MQL5/Profiles/Tester/"
# brain files the bot reads (kalpa_brain_*.bin): the tester's agent reads MQL5/Files of its own folder, not the terminal's
# A670: each run starts clean: no brain file or bot log left by an earlier run (only what this bot's folder brings)
for a in "${T}"/Tester/Agent-*; do [ -d "$a/MQL5/Files" ] && rm -f "$a"/MQL5/Files/kalpa_brain_*.bin "$a"/MQL5/Files/*_log.csv "$a"/MQL5/Files/gold4_gate.csv; done
# A674: a dated gate file that the bot's folder brings goes to the test agent's own MQL5/Files only (never the shared Common folder, never the live terminal)
for g in "${W}/${BOTDIR}"/gold4_gate.csv; do [ -f "$g" ] || continue; for a in "${T}"/Tester/Agent-*; do [ -d "$a" ] && mkdir -p "$a/MQL5/Files" && cp -f "$g" "$a/MQL5/Files/"; done; echo "gate file for the tester agent: $(sha256sum < "$g" | cut -c1-16)"; done
for b in "${W}/${BOTDIR}"/*.bin; do [ -f "$b" ] || continue
  for a in "${T}/Tester/Agent-127.0.0.1-3000" "${T}"/Tester/Agent-*; do [ -d "$(dirname "$a")" ] && mkdir -p "$a/MQL5/Files" && cp -f "$b" "$a/MQL5/Files/"; done
done
chown -R "$U:$U" "$T"
# 3) the start file: no charts, algo trading off, the tester only, shut down when done
R="${BOT}_${SET%.set}_${FROM//./}_${TO//./}_m${MODEL}"
# the account the live terminal already uses (number and server only, read on this server; no password: the copy has it saved)
ACC="$(grep -aE '^(Login|Server)=' "${PREFIX}/drive_c/kalpa_start.ini" | tr -d '\r' | head -2)"
[ "$(grep -c . <<<"$ACC")" = "2" ] || { echo "account not found in the live start file"; exit 4; }
{ printf '[Common]\n%s\n' "$ACC"; cat <<EOF
[Experts]
Enabled=0
AllowLiveTrading=0
[Tester]
Expert=${BOT}\\${BOT}.ex5
ExpertParameters=${SET}
Symbol=XAUUSD
Period=M5
Model=${MODEL}
ExecutionMode=0
Optimization=0
FromDate=${FROM}
ToDate=${TO}
ForwardMode=0
Deposit=${DEP}
Currency=USD
Leverage=100
Report=reports\\${R}
ReplaceReport=1
ShutdownTerminal=1
EOF
} > "${PREFIX}/drive_c/kalpa_tester.ini"
chown "$U:$U" "${PREFIX}/drive_c/kalpa_tester.ini"; rm -f "${T}/reports/${R}".*
echo "tester start $(date -u +%H:%M:%S) UTC: ${BOT} ${SET} ${FROM}-${TO} model ${MODEL}"
as_mt5 nice -n 19 timeout 10800 wine "C:/Program Files/MT5 Tester/terminal64.exe" /portable "/config:C:\\kalpa_tester.ini" || echo "terminal exit code $?"
echo "tester end $(date -u +%H:%M:%S) UTC"; free -m | sed -n 2p
ls -la "${T}/reports/" | grep -F "$R" || echo "no report written"
# 4) what the tester said about the history it used (first and last lines of its own logs)
for f in $(ls -t "${T}/Tester/logs/"*.log 2>/dev/null | head -1) $(ls -td "${T}/Tester/Agent-"* 2>/dev/null | head -1 | sed 's#$#/logs#'); do
  [ -d "$f" ] && f="$(ls -t "$f"/*.log 2>/dev/null | head -1)"; [ -f "$f" ] || continue
  echo "--- $(basename "$f")"; iconv -f UTF-16 -t UTF-8 "$f" 2>/dev/null | tr -d '\r' | grep -aiE "history|ticks|synchroniz|begins|final balance|test passed|error|stopped|memory" | head -n 30 | cut -c1-220
  iconv -f UTF-16 -t UTF-8 "$f" 2>/dev/null | tr -d '\r' | grep -aE "TARGET|account_size|refuses|HALF-HOUR PART|BRAIN FILE|NEW BRAIN" | head -n 40 | cut -c1-260   # A667: the bank-at-target check
done
# A670: what the bot wrote in its own log (grid lines and refusals), counted
for c in "${T}"/Tester/Agent-*/MQL5/Files/*_log.csv; do [ -f "$c" ] || continue; echo "--- $(basename "$c"): $(grep -c . "$c") lines"
  for k in "IN;" "gate" "GATE" "GRID FOLLOWS" "GRID;" "order 2 of" "GRID WAITS" "GRID ENDS" "GRID REFUSED" "no room for a real grid" "NOT TAKEN" "BRAIN FILE" "NEW BRAIN"; do echo "count ${k}: $(grep -c -- "$k" "$c")"; done
  grep -a "no room for a real grid" "$c" | head -n 3 | cut -c1-220 || true
  [ -f "${W}/${BOTDIR}/logdays.txt" ] && { echo "--- log lines of the days in logdays.txt"; grep -aE "$(head -1 "${W}/${BOTDIR}/logdays.txt" | tr -dc '0-9.|[]-')" "$c" | head -n 80 | cut -c1-260 || true; }; done   # || true: with pipefail, head closing early must not end the script
echo "REPORT ${T}/reports/${R}"
