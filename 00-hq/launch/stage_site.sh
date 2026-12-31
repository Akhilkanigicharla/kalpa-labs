#!/usr/bin/env bash
# Build the upload folder for the company site (Netlify site kalpa-labs): the same recipe as 00-hq/launch/DEPLOY-SITE.md
# section 2, as one script so a person and the autoship deploy job (.github/workflows/autoship-deploy.yml) stage the
# site the same way. It only builds a folder; it never deploys.
#
#   bash 00-hq/launch/stage_site.sh /tmp/stage [--apps]
#
# Needs python3 with pyyaml + openpyxl (the tracker build reads the kit data) and node (npx esbuild).
# --apps also runs stage_apps.sh (/apps/ pages + app checkout functions). Leave it off until Akhil says the apps go live:
# the live site has had no /apps/ since 12 Dec 2026, and 00-hq/autoship/policy.json keeps "stage_apps": false.
set -euo pipefail
S="${1:?usage: stage_site.sh <empty stage folder> [--apps]}"
APPS="${2:-}"
R="$(cd "$(dirname "$0")/../.." && pwd)"
case "$S" in /|"$R"|"$R"/*) echo "stage folder must be outside the repo" >&2; exit 2 ;; esac
TRK="$(mktemp -d)"
rm -rf "$S" && mkdir -p "$S"
git -C "$R" archive HEAD 00-hq/site | tar -x -C "$S" --strip-components=2
# The 20 kits whose syllabus is checked (DEPLOY-SITE.md); the tracker ships only these.
ids="ctet gate-2027-cs ibps-clerk ibps-po ibps-rrb-clerk ibps-rrb-po sbi-po ssc-cgl ssc-chsl ssc-gd ssc-mts tslprb-constable tg-tet tgpsc-group-1 tgpsc-group-2 tgpsc-group-3 tgpsc-group-4 ts-dsc-sa ts-dsc-sgt upsc-cse"
a=(); for i in $ids; do a+=(--only "$i"); done
python3 "$R/03-kits/tracker-app/build.py" "${a[@]}" --out "$TRK" >/dev/null
rm -rf "$S/kits/app" && mkdir -p "$S/kits/app" && cp -r "$TRK"/* "$S/kits/app/" && rm -f "$S/kits/app/_headers"
rm -rf "$TRK"
# chat.mjs imports 01-botbhai/botbhai/core/minor.js from outside the site folder, so it is bundled first.
npx -y esbuild@0.24.0 "$R/00-hq/site/netlify/functions/chat.mjs" --bundle --platform=node --format=esm \
  --external:@netlify/blobs --outfile="$S/netlify/functions/chat.mjs" --allow-overwrite --log-level=warning
node --check "$S/netlify/functions/chat.mjs"
# voice-call.mjs also imports 01-botbhai/botbhai/core/minor.js (guarded for older $LIVE commits).
if [ -f "$R/00-hq/site/netlify/functions/voice-call.mjs" ]; then
  npx -y esbuild@0.24.0 "$R/00-hq/site/netlify/functions/voice-call.mjs" --bundle --platform=node --format=esm \
    --external:@netlify/blobs --outfile="$S/netlify/functions/voice-call.mjs" --allow-overwrite --log-level=warning
  node --check "$S/netlify/functions/voice-call.mjs"
fi
# _ledgerpeaks/core.mjs imports 06-finops/src/{feed/normalise,pack/content}.mjs from outside the site folder (guarded for older $LIVE commits).
if [ -f "$R/00-hq/site/netlify/functions/_ledgerpeaks/core.mjs" ]; then
  npx -y esbuild@0.24.0 "$R/00-hq/site/netlify/functions/_ledgerpeaks/core.mjs" --bundle --platform=node --format=esm \
    --external:@netlify/blobs --outfile="$S/netlify/functions/_ledgerpeaks/core.mjs" --allow-overwrite --log-level=warning
  node --check "$S/netlify/functions/_ledgerpeaks/core.mjs"
fi
# PinVeil is not on sale yet (Akhil, 22 Dec 2026: the site deploy takes the PinVeil page down). Keep its relay function and
# server code out of the upload until its launch PR removes this line.
rm -rf "$S/netlify/functions/_pinveil" "$S/netlify/functions/pv-relay.mjs" "$S/netlify/functions/pv-api.mjs" "$S/pinveil"
rm -rf "$S/tests" "$S/test_headers.py" "$S/lighthouserc.json" "$S/site.js" "$S/.netlify" "$S"/*.md   # *.md: internal notes such as LEGAL-PAGES.md (eng row 144)
# The pay pages (/apps/pay/:item, a function) link /apps/tokens.css; keep it on the site even while the app pages are off (25 Dec 2026)
mkdir -p "$S/apps" && cp "$R/00-hq/design/tokens.css" "$S/apps/tokens.css"
if [ "$APPS" = "--apps" ]; then bash "$R/00-hq/launch/stage_apps.sh" "$S"; fi
echo "staged $(find "$S" -type f | wc -l) files in $S (apps: ${APPS:-no})"
