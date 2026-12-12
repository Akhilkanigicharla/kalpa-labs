#!/bin/sh
# Read-only status of the gold bot (A-item: Claude reads it through the bot-status workflow).
# Installed on the server as /usr/local/bin/kalpa-status and forced for the status key in authorized_keys,
# so that key can run nothing else. Prints no login number, password or IP.
F="/home/mt5/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Files"
echo "uptime: $(uptime -p)"; echo "service: $(systemctl is-active kalpa-mt5)"
echo "now_utc: $(date -u '+%d %b %H:%M')"
echo "heartbeat_utc: $(date -u -r "$F/EA_XAUUSD_heartbeat.txt" '+%d %b %H:%M' 2>/dev/null || echo missing)"
echo "== latest status"; grep -a "Heartbeat OK" "$F/EA_XAUUSD_log.txt" 2>/dev/null | tail -n 1 | cut -c1-170
echo "== trades"; grep -aiE "placed|order sent|filled|closed|TP hit|SL hit|OnMixTradeClose|DEAL" "$F/EA_XAUUSD_log.txt" 2>/dev/null | tail -n 25 | cut -c1-180
echo "== warnings"; grep -aiE "FATAL|SUSPEND|gate closed|daily stop|floor|ERROR" "$F/EA_XAUUSD_log.txt" 2>/dev/null | tail -n 8 | cut -c1-180
echo "== kill switch"; if [ -f "$F/kalpa_kill.txt" ]; then echo "level $(cat "$F/kalpa_kill.txt")"; else echo off; fi
echo "== alerts"; tail -n 8 "$F/kalpa_alerts.log" 2>/dev/null | cut -c1-180
