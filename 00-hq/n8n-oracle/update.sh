#!/usr/bin/env bash
# Installs or updates n8n next to docker-compose.yml (A626, 25 Dec 2026). Called by bootstrap.sh as root.
#   1 download the new version while the old one still works   2 stop   3 back up, and prove the copy opens with the same
#   content   4 load the jobs from $JOBS (made by load_jobs.py)   5 start and wait until healthy
# Any failure after the backup puts the old version and its data back. No job is ever deleted.
set -euo pipefail
cd "$(dirname "$0")"
JOBS="${JOBS:-/run/kalpa-n8n-jobs}"
BACKUPS="${BACKUPS:-/var/backups/kalpa-n8n}"
WAIT="${WAIT:-60}"   # tries of 5 s
VOL=kalpa-n8n_n8n_data
export COMPOSE_PROJECT_NAME=kalpa-n8n
dc() { docker compose "$@"; }
box() { docker inspect -f "$1" kalpa-n8n-n8n-1 2>/dev/null || true; }
trap 'rm -rf "$JOBS"' EXIT   # keys never stay behind

count() { # one line that must be the same before and after a restore
  python3 -I - "$1" <<'PY'
import sqlite3, sys
d = sqlite3.connect(sys.argv[1])
assert d.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "database damaged"
print(*(f"{t}={d.execute(f'SELECT count(*) FROM {t}').fetchone()[0]}" for t in ("workflow_entity", "credentials_entity", "execution_entity", "user", "migrations")))
PY
}
healthy() {
  for _ in $(seq 1 "$WAIT"); do
    curl -fsS -o /dev/null --max-time 5 http://127.0.0.1:5678/healthz/readiness 2>/dev/null && return 0
    sleep 5
  done; return 1
}

OLD="$(box '{{.Config.Image}}')"; OLD="${OLD##*:}"
free_mb=$(df -Pm /var/lib/docker | awk 'NR==2 {print $4}')
[ "$free_mb" -ge 2500 ] || { echo "STOP: only ${free_mb} MB free on the disk, 2500 needed. Nothing changed."; exit 4; }
dc pull -q
D=""
back() {
  echo "FAILED: putting n8n ${OLD:-none} and its data back"
  dc logs --tail 25 n8n 2>/dev/null | cut -c1-200 || true
  [ -n "$D" ] || exit 1
  dc down >/dev/null 2>&1 || true
  find "${MNT:?}" -mindepth 1 -delete; tar -xpzf "$D/data.tgz" -C "$MNT"
  N8N_TAG="$OLD" dc up -d && healthy && echo "old n8n $OLD is healthy again"
  exit 1
}

if [ -n "$OLD" ]; then
  dc stop -t 60 n8n
  MNT="$(docker volume inspect -f '{{.Mountpoint}}' "$VOL")"
  D="$BACKUPS/$(date -u +%Y%m%dT%H%M%SZ)-$OLD"; install -d -m 700 "$BACKUPS" "$D"
  tar -cpzf "$D/data.tgz" -C "$MNT" . && cp -p .env "$D/env" && chmod 600 "$D"/*
  T="$(mktemp -d "$BACKUPS/check.XXXXXX")"; tar -xpzf "$D/data.tgz" -C "$T"
  a="$(count "$MNT/database.sqlite")"; b="$(count "$T/database.sqlite")"; rm -rf "$T"
  [ "$a" = "$b" ] || { echo "STOP: the backup does not match. Starting the old version again."; N8N_TAG="$OLD" dc up -d; exit 5; }
  echo "backup proved: $a ($(du -h "$D/data.tgz" | cut -f1))"
fi
trap 'rm -rf "$JOBS"; back' ERR

if [ -s "$JOBS/workflows.json" ]; then
  chown -R 1000:1000 "$JOBS"
  run() { dc run --rm -T -v "$JOBS:/jobs:ro" n8n "$@" </dev/null 2>&1 | { grep -vE 'deprecat|Permissions|^$| -> ' || true; } | tail -n "${LINES_KEPT:-4}" | cut -c1-300; }
  run import:credentials --input=/jobs/credentials.json
  run import:workflow --input=/jobs/workflows.json
  while read -r id; do [ -z "$id" ] || run publish:workflow --id="$id"; done < "$JOBS/ids"
  once="$(cat "$JOBS/run_once" 2>/dev/null || true)"
  if [ -n "$once" ]; then   # proof with the real keys; a failed free model is reported, it does not undo the update
    echo "== one real run"
    out="$(timeout -k 20 600 docker compose run --rm -T --name kalpa-n8n-proof n8n execute --id="$once" </dev/null 2>&1 || true)"; docker rm -f kalpa-n8n-proof >/dev/null 2>&1 || true   # 10 minutes at most: the real n8n waits for it   # the run's own text stays out of the public log
    python3 -I -c '
import json, sys
t = sys.stdin.read(); d = None
for i in (k for k, c in enumerate(t) if c == "{" and (k == 0 or t[k - 1] == "\n")):
    try: d = json.JSONDecoder().raw_decode(t[i:])[0]; break
    except ValueError: pass
r = ((d or {}).get("data") or {}).get("resultData") or {}
err = r.get("error") or {}
print("status:", (d or {}).get("status", "no result, " + str(len(t)) + " characters of output"), "| steps run:", len(r.get("runData") or {}), "| last step:", r.get("lastNodeExecuted"))
if err: print("error:", str(err.get("message"))[:200], "|", str(err.get("description"))[:200])
' <<<"$out" || true
  fi
fi
dc up -d --remove-orphans
healthy
echo "n8n $(box '{{.Config.Image}}') is healthy (was ${OLD:-not installed})"
ls -1d "$BACKUPS"/2* 2>/dev/null | sort | head -n -5 | while read -r x; do rm -rf "$x"; done   # keep the newest five backups
