#!/usr/bin/env bash
# One command that rebuilds every CEO Room file dataset (11 Dec 2026). Needs `gh` (read-only API) and node.
# Usage: bash 00-hq/tools/ceo_room_refresh.sh OUT_DIR
# Then upload OUT_DIR/{company,kl_tasks,kl_queue,agents,n8n_workflows,n8n_runs,roster,model_usage,live_agents,live_runs,live_meta}.json
# to https://claude.ai/artifact/CKKijmDLbL6hAkn5BFibpC and point datasets/<id>.source.url at each upload
# (dataset ids: company, kl_tasks, kl_queue, agents, n8n_workflows, n8n_runs, roster, or_usage = model_usage.json,
# live_agents, live_runs, live_meta). No secrets are read or printed.
set -euo pipefail
OUT="$1"; mkdir -p "$OUT"
R=repos/Akhilkanigicharla/kalpa-labs
# GitHub gives at most 100 a page and we passed 100 workflows: ask page by page until one comes back short (25 Dec 2026)
for p in 1 2 3 4 5; do
  gh api "$R/actions/workflows?per_page=100&page=$p" > "$OUT/wf.$p.json"
  [ "$(jq '.workflows | length' "$OUT/wf.$p.json")" -eq 100 ] || break
done
jq -s '{total_count: .[0].total_count, workflows: (map(.workflows) | add)}' "$OUT"/wf.?.json > "$OUT/wf.json" && rm -f "$OUT"/wf.?.json
gh api "$R/actions/runs?per_page=30" > "$OUT/runs.json"
python3 - "$OUT" <<'PY'
import json, subprocess, sys
out = sys.argv[1]; last = {}
for w in json.load(open(out + "/wf.json"))["workflows"]:
    r = subprocess.run(["gh", "api", f"repos/Akhilkanigicharla/kalpa-labs/actions/workflows/{w['id']}/runs?per_page=1"], capture_output=True, text=True)
    try:
        runs = json.loads(r.stdout)["workflow_runs"]
    except Exception:
        runs = []
    last[str(w["id"])] = ({k: runs[0][k] for k in ("conclusion", "status", "run_started_at")} if runs else None)
json.dump(last, open(out + "/last.json", "w"))
PY
python3 00-hq/tools/ceo_room_data.py "$OUT"
python3 00-hq/tools/company_status.py "$OUT"
python3 00-hq/agents/live_status.py --files "$OUT"
