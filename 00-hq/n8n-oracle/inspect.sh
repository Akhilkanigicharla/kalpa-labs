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
import json, os, sqlite3, sys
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
def steps(eid):
    """Each step of one run: name, seconds, items, short error. No content."""
    r = q(f"SELECT data FROM execution_data WHERE executionId={eid}") if "executionId" in cols("execution_data") else []
    if not r:
        return ["no step data saved"]
    a = json.loads(r[0][0])  # n8n's flat form: every text or object is an index into one list
    g = lambda v: a[int(v)] if isinstance(v, str) and v.isdigit() else v
    out = []
    res = g(a[0].get("resultData")) or {}
    for name, runs in (g(res.get("runData")) or {}).items():
        for one in g(runs) or []:
            one = g(one)
            err = g(one.get("error")) or {}
            out.append(f"{name}: {one.get('executionTime', 0) / 1000:.0f} s, {g(one.get('executionStatus'))}" + (f", {str(g(err.get('message')))[:120]}" if err else ""))
    e = g(res.get("error")) or {}
    return out + [f"last step: {g(res.get('lastNodeExecuted'))}" + (f", stopped by: {str(g(e.get('message')))[:160]}" if e else "")]
for i, n, a in rows:
    if a:
        for eid, st, t0, t1 in q(f"SELECT id, status, startedAt, stoppedAt FROM execution_entity WHERE workflowId='{i}' ORDER BY id DESC LIMIT 7"):
            print(f"  {n[:24]} {t0[:16]} to {str(t1)[:16]} {st}")
        bad = q(f"SELECT id FROM execution_entity WHERE workflowId='{i}' AND status != 'success' ORDER BY id DESC LIMIT 1")
        # also a good run by hand, for its step times
        bad += q("SELECT id FROM execution_entity WHERE status='success' AND workflowId IN (SELECT id FROM workflow_entity WHERE name LIKE 'By hand%Council%') ORDER BY id DESC LIMIT 1")
        for (eid,) in bad:
            try:
                print("    steps of the newest bad run: " + " | ".join(steps(eid)))
            except Exception as x:
                print("    steps not readable:", type(x).__name__, str(x)[:80])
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
echo "== the same, the way n8n itself fetches (Node): the task lists, two at a time"
top -bn2 -d2 | grep '%Cpu' | tail -1   # st = time the free server gave to others
docker exec -i "$C" node - <<'JS' 2>&1 | cut -c1-200
const https = require('https'), net = require('net'), dns = require('dns');
const B = 'https://raw.githubusercontent.com/Akhilkanigicharla/kalpa-labs/main/00-hq/tasks/';
const get = f => new Promise(ok => {
  const t = Date.now(); let conn = 0, first = 0, n = 0;
  const r = https.get(B + f + '.json', { timeout: 60000 }, s => { first = Date.now() - t; s.on('data', d => n += d.length); s.on('end', () => ok(`  ${f}: ${s.statusCode} ${n} bytes | connected ${conn} ms, first byte ${first} ms, done ${Date.now() - t} ms`)); s.on('error', e => ok(`  ${f}: broke after ${n} bytes, ${Date.now() - t} ms: ${e.code}`)); });
  r.on('socket', s => s.once('connect', () => conn = Date.now() - t));
  r.on('timeout', () => r.destroy(new Error('60 s without data'))); r.on('error', e => ok(`  ${f}: ${e.code || e.message} after ${Date.now() - t} ms ${(e.errors || []).map(x => x.code + ' ' + (net.isIPv6(x.address) ? 'v6' : 'v4')).join(', ')}`));
});
(async () => {
  const a = await dns.promises.lookup('raw.githubusercontent.com', { all: true });
  console.log(`  node ${process.version}, addresses v4 ${a.filter(x => x.family == 4).length} v6 ${a.filter(x => x.family == 6).length}, one connection try gets ${net.getDefaultAutoSelectFamilyAttemptTimeout()} ms, options ${process.env.NODE_OPTIONS}`);
  const L = ['b1', 'b2', 'b3', 'marketing', 'hq', 'b5'];
  for (let i = 0; i < L.length; i += 2) (await Promise.all([get(L[i]), get(L[i + 1])])).forEach(x => console.log(x));
})();
JS
echo "== each address of the task-list host, 6 connections each (one bad address hangs a download now and then)"
R='const net=require("net"),dns=require("dns");(async()=>{for(const x of await dns.promises.lookup("raw.githubusercontent.com",{all:true})){const o=[];for(let i=0;i<6;i++)o.push(await new Promise(k=>{const t=Date.now(),s=net.connect({host:x.address,port:443,family:x.family});s.setTimeout(8000,()=>{s.destroy();k("HANGS")});s.on("connect",()=>{s.destroy();k(Date.now()-t)});s.on("error",e=>k(e.code))}));console.log("  "+x.address+": "+o.join(" "))}})()'
docker exec "$C" node -e "$R" 2>&1 | cut -c1-200
for h in generativelanguage.googleapis.com api.telegram.org; do echo "-- $h"; docker exec "$C" node -e "${R//raw.githubusercontent.com/$h}" 2>&1 | cut -c1-200; done
echo "  packet size: $(ip -o link | awk '{for(i=1;i<=NF;i++)if($i=="mtu")printf "%s%s ", $2, $(i+1)}')| server has v6: $(ip -6 route show default | wc -l) | in the container: $(docker exec "$C" cat /proc/net/if_inet6 2>/dev/null | grep -vc ' lo$')"
echo "== space"
free -m | sed -n 2,3p; df -h / | tail -1 | awk '{print "disk used "$3" of "$2", free "$4}'
ls -la --time-style=long-iso /var/backups/kalpa-n8n 2>/dev/null | tail -5
echo "== other services"
for s in kalpa-brain.service kalpa-timer.timer kalpa-coder.timer; do echo "$s $(systemctl is-active $s)"; done
