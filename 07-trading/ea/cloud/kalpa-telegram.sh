#!/bin/sh
# A480: send the gold EA's alerts to Telegram. Runs every minute (kalpa-telegram.timer).
# Reads new lines of MQL5/Files/kalpa_alerts.log (written by the EA's Notify) and warns when the EA's
# heartbeat is older than 15 minutes on a weekday. Bot token and chat id live only in /etc/kalpa/telegram.env
# (root, mode 600): TG_TOKEN=... and TG_CHAT=... . Empty file = do nothing. The token never goes on a command line.
set -eu
F="${KALPA_FILES:-/home/mt5/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Files}"
ENV=/etc/kalpa/telegram.env
STATE=/var/lib/kalpa; mkdir -p "$STATE"
[ -r "$ENV" ] || exit 0
TG_TOKEN=""; TG_CHAT=""
. "$ENV"
[ -n "$TG_TOKEN" ] && [ -n "$TG_CHAT" ] || exit 0

send() {
  printf 'url = "https://api.telegram.org/bot%s/sendMessage"\n' "$TG_TOKEN" |
    curl -sS -m 20 -K - --data-urlencode "chat_id=$TG_CHAT" --data-urlencode "text=$1" -o /dev/null || true
}

LOG="$F/kalpa_alerts.log"; OFF="$STATE/alerts.offset"
if [ -f "$LOG" ]; then
  size=$(wc -c < "$LOG"); last=$(cat "$OFF" 2>/dev/null || echo 0)
  [ "$size" -lt "$last" ] && last=0                       # log was reset
  if [ "$size" -gt "$last" ]; then
    tail -c +"$((last + 1))" "$LOG" | head -n 20 | while IFS= read -r line; do send "Gold bot: $line"; done
    echo "$size" > "$OFF"
  fi
fi

HB="$F/EA_XAUUSD_heartbeat.txt"; dow=$(date -u +%u); hr=$(date -u +%H)
# gold trades Mon 00:00 to Fri ~21:00 UTC; skip the weekend and the daily break
if [ "$dow" -le 5 ] && [ -f "$HB" ] && [ "$hr" != "21" ] && [ "$hr" != "22" ]; then
  age=$(( $(date +%s) - $(date -r "$HB" +%s) ))
  flag="$STATE/hb.alerted"
  if [ "$age" -gt 900 ]; then
    [ -f "$flag" ] || { send "Gold bot: no heartbeat for $((age / 60)) minutes. MT5 or the EA may be down. Check: sudo kalpa-status"; touch "$flag"; }
  else
    rm -f "$flag"
  fi
fi
