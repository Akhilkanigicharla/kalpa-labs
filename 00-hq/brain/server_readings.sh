#!/usr/bin/env bash
# Read-only readings of the brain's Oracle box (24 Dec 2026, Akhil: "Are we using existing oracle compute power
# sufficiently"). Run by brain.yml's status action over SSH. Changes nothing; prints no keys, IPs or log contents.
set +e
echo "== uptime/load: $(uptime)"; echo "cores: $(nproc)"
echo "== vmstat every 5 s for 1 minute (st = CPU taken by other guests on the host)"; vmstat -w 5 12
echo "== memory"; free -m; swapon --show
echo "== disk"; df -h / | tail -1
echo "== top CPU (since process start)"; ps -eo comm,%cpu,%mem,rss --sort=-%cpu | head -10
echo "== top memory"; ps -eo comm,%cpu,%mem,rss --sort=-rss | head -10
echo "== containers"; sudo docker stats --no-stream --format '{{.Name}} cpu={{.CPUPerc}} mem={{.MemUsage}}' 2>/dev/null
echo "== timers"; systemctl list-timers --no-pager --all | head -25
echo "== network since boot (MB received / sent)"
awk 'NR>2 && $1 !~ /^lo:/ {printf "%s %d / %d\n", $1, $2/1048576, $10/1048576}' /proc/net/dev
echo "== CPU history today (sysstat)"; if command -v sar >/dev/null; then sar -u | tail -30; else echo "sysstat not installed"; fi
echo "== brain model refusals, last 24 h (model, HTTP code)"
sudo journalctl -u kalpa-brain --since "-24h" -o cat | grep -oE '^model [a-z0-9.-]+: HTTP [0-9]+' | sort | uniq -c
echo "== brain answers and plans, last 24 h (by model)"
sudo journalctl -u kalpa-brain --since "-24h" -o cat | grep -oE '"kind": "(answer|plan|check)", "model": "[^"]+"' | sort | uniq -c
