#!/usr/bin/env bash
# Read-only look at n8n on the second Oracle server: version, health, every job (on or off), last runs, login, space.
# Names, states and times only: no job content, key names only, never a value. Run as root: sudo bash inspect.sh
set -u
C=kalpa-n8n-n8n-1
echo "== n8n container"
docker inspect -f 'image={{.Config.Image}} state={{.State.Status}} health={{if .State.Health}}{{.State.Health.Status}}{{end}} restarts={{.RestartCount}} started={{.State.StartedAt}}' "$C" 2>/dev/null || echo "no n8n container"
docker stats --no-stream --format 'memory={{.MemUsage}} cpu={{.CPUPerc}}' "$C" 2>/dev/null
echo "== jobs and runs (read straight from its database file)"
D=$(docker volume inspect -f '{{.Mountpoint}}' kalpa-n8n_n8n_data 2>/dev/null)
python3 -I - "$D/database.sqlite" <<'PY'
import os, sqlite3, sys
p = sys.argv[1]
if not os.path.exists(p):
    print("no database file"); raise SystemExit
d = sqlite3.connect(f"file:{p}?mode=ro", uri=True, timeout=10)
q = lambda s: d.execute(s).fetchall()
cols = lambda t: {r[1] for r in q(f"PRAGMA table_info({t})")}
wf = cols("workflow_entity")
on = "activeVersionId IS NOT NULL" if "activeVersionId" in wf else "active"
rows = q(f"SELECT id, name, {on} FROM workflow_entity ORDER BY name")
print("jobs:", len(rows))
for i, n, a in rows:
    last = q(f"SELECT status, startedAt FROM execution_entity WHERE workflowId='{i}' ORDER BY id DESC LIMIT 3")
    print(f"  {n} | {'on' if a else 'off'} | last runs: {', '.join(f'{s} {t}' for s, t in last) or 'none saved'}")
print("saved keys:", ", ".join(r[0] for r in q("SELECT name FROM credentials_entity ORDER BY name")) or "none")
print("runs by result:", dict(q("SELECT status, count(*) FROM execution_entity GROUP BY status")))
u = cols("user")
print("login made:", bool(q("SELECT count(*) FROM user WHERE password IS NOT NULL")[0][0]) if "password" in u else "?")
PY
echo "== can n8n reach what its jobs need (from inside its container)"
for u in https://raw.githubusercontent.com/Akhilkanigicharla/kalpa-labs/main/00-hq/tasks/b1.json https://api.github.com/zen https://api.telegram.org/ https://generativelanguage.googleapis.com/ https://kalpalabs.dpdns.org/; do
  h="${u#https://}"; h="${h%%/*}"
  t0=$(date +%s%N); docker exec "$C" wget -q -T 20 -O /dev/null "$u" 2>/tmp/kalpa-w; r=$?
  echo "  $h: $([ $r = 0 ] && echo ok || head -1 /tmp/kalpa-w | cut -c1-120) in $(( ($(date +%s%N)-t0)/1000000 )) ms | from the server itself: $(curl -s -o /dev/null -m 20 -w '%{http_code} in %{time_total}s' "$u")"
done; rm -f /tmp/kalpa-w
echo "== space"
free -m | sed -n 2,3p; df -h / | tail -1 | awk '{print "disk used "$3" of "$2", free "$4}'
ls -la --time-style=long-iso /var/backups/kalpa-n8n 2>/dev/null | tail -5
echo "== other services"
for s in kalpa-brain.service kalpa-timer.timer kalpa-coder.timer; do echo "$s $(systemctl is-active $s)"; done
