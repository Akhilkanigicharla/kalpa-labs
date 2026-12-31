#!/usr/bin/env bash
# Only looks: memory, disk and whether the brain, n8n and the timers run. Used before and after every change on the server.
echo "== memory (MB)"; free -m
echo "== disk"; df -h / | tail -1
echo "== the 8 biggest programs (MB)"; ps -eo rss=,comm= --sort=-rss | head -8 | awk '{printf "%5d  %s\n", $1/1024, $2}'
echo "== services"; for s in kalpa-brain.service kalpa-timer.timer kalpa-brain-beat.timer kalpa-coder.timer kalpa-agy.timer; do printf '%-26s %s\n' "$s" "$(systemctl is-active "$s" 2>/dev/null)"; done
echo "== containers"; docker ps --format '{{.Names}} {{.Status}}' 2>/dev/null
echo "== short of memory in the last 7 days"; journalctl -k --since '7 days ago' --no-pager 2>/dev/null | grep -ciE 'out of memory|oom-kill' || true
