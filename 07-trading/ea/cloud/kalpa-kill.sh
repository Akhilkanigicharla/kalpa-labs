#!/bin/sh
# A480: kill switch for the Kalpa gold EA, read by the EA every second (MQL5/Files/kalpa_kill.txt).
# Installed on the server as /usr/local/bin/kalpa-kill.
#   sudo kalpa-kill stop    no new trades, pending orders cancelled (open trades keep their stop-loss)
#   sudo kalpa-kill close   same, and every open trade of the bot is closed now
#   sudo kalpa-kill off     back to normal trading
#   sudo kalpa-kill status  show the current level
set -eu
F="${KALPA_FILES:-/home/mt5/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Files}"
K="$F/kalpa_kill.txt"
case "${1:-status}" in
  stop)   printf '1\n' > "$K"; chown mt5:mt5 "$K" 2>/dev/null || true; echo "kill switch: STOP (no new trades, pendings cancelled)";;
  close)  printf '2\n' > "$K"; chown mt5:mt5 "$K" 2>/dev/null || true; echo "kill switch: CLOSE (all bot trades closed, no new trades)";;
  off)    rm -f "$K"; echo "kill switch: OFF (normal trading)";;
  status) if [ -f "$K" ]; then echo "kill switch: level $(cat "$K")"; else echo "kill switch: off"; fi;;
  *)      echo "usage: kalpa-kill stop|close|off|status" >&2; exit 2;;
esac
