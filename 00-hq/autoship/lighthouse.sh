#!/usr/bin/env bash
# Lighthouse (mobile) on each live product page in policy.json; one report per product: <out>/<product id>.json.
# Read-only GETs of our own site. Same pinned tool as .github/workflows/lighthouse.yml (@lhci/cli 0.15.1, Apache-2.0).
# A page that fails to load just has no report; research still runs on the other checks.
set -uo pipefail
OUT="${1:?usage: lighthouse.sh <out dir>}"
mkdir -p "$OUT"
R="$(cd "$(dirname "$0")/../.." && pwd)"
python3 -c "import json,sys; [print(p['id'], p['url']) for p in json.load(open(sys.argv[1]))['products']]" "$R/00-hq/autoship/policy.json" |
while read -r id url; do
  W="$(mktemp -d)"
  if (cd "$W" && timeout 240 npx --yes @lhci/cli@0.15.1 collect --url="$url" --numberOfRuns=1 \
        --settings.chromeFlags="--headless=new --no-sandbox" >/dev/null 2>&1); then
    f=$(ls -t "$W"/.lighthouseci/lhr-*.json 2>/dev/null | head -1)
    [ -n "$f" ] && cp "$f" "$OUT/$id.json" && echo "lighthouse $id: ok" || echo "lighthouse $id: no report"
  else
    echo "lighthouse $id: failed (research goes on without it)"
  fi
  rm -rf "$W"
done
exit 0
