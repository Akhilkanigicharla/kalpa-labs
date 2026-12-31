#!/usr/bin/env bash
# Adds the four Kalpa apps and their checkout to a staged company-site folder (12 Dec 2026, A489; Akhil said yes to the prices).
# Run after step 2 of DEPLOY-SITE.md:  bash 00-hq/launch/stage_apps.sh /tmp/stage
#   /apps/photo/        Kalpa Photo Studio  (02-jobcard/apps/photo-studio)
#   /apps/jyotish/      Kalpa Jyotish       (02-jobcard/apps/jyotish)
#   /apps/bhasha-kids/  Kalpa Bhasha Kids   (02-jobcard/apps/bhasha-kids)
#   /apps/qr/           Kalpa QR            (08-microapps/qr)
#   /apps/pay/:item/, /apps/api/order, /apps/api/verify, /apps/api/unlock, /apps/api/restore  (Netlify functions, bundled here like chat.mjs)
#   /apps/api/webhook (Razorpay), /apps/api/paypal-order, /apps/api/paypal-capture, /apps/api/paypal-webhook (18 Dec 2026, PR 109)
#   /apps/api/dodo-checkout, /apps/api/dodo-confirm, /apps/api/dodo-webhook (EU, EEA and UK buyers through Dodo, 22 Dec 2026)
#   kit-webhook is bundled here too: since 18 Dec it hands app payments to _apps/webhook.mjs, and _apps/ is removed below
#   @netlify/blobs stays external: Netlify installs it from 00-hq/site/package.json, as for chat.mjs
#   /agent-team/api/link, /agent-team/api/file  Agent Team Template download after payment (24 Dec 2026; its pages are in 00-hq/site/agent-team)
#   /pinveil/          PinVeil             (08-microapps/pinveil; plans through the app checkout, offers off until Akhil's go)
#   /chart-story/      Chart Story web app (08-microapps/chart-story/web; held until CHARTSTORY_LIVE=1), /chart-story/api/data + /skill
#   /apps/tokens.css    the Kalpa design tokens for the pay page (copy of 00-hq/design/tokens.css)
#   /ledger-peaks/      Ledger Peaks AI cost X-ray (06-finops/app) + /ledger-peaks/api/{prices,pack}; only with LEDGERPEAKS_LIVE=1
# Only committed files are copied (git archive), never tests, research, design notes, node_modules or per-app netlify.toml.
set -euo pipefail
S="${1:?usage: stage_apps.sh STAGE_DIR}"
R="$(git rev-parse --show-toplevel)"
cd "$R"
copy() { # $1 repo folder, $2 target under /apps, $3 commit (default HEAD)
  local dst="$S/apps/$2" ref="${3:-HEAD}"; rm -rf "$dst"; mkdir -p "$dst"
  git cat-file -e "$ref^{commit}" 2>/dev/null || git fetch -q --depth=1 origin "$ref"
  git archive "$ref" "$1" | tar -x -C "$dst" --strip-components="$(echo "$1" | tr -cd / | wc -c | awk '{print $1+1}')"
  rm -rf "$dst/test" "$dst/tests" "$dst/tools" "$dst/research" "$dst/design" "$dst/netlify.toml" "$dst/package.json" "$dst/package-lock.json" "$dst/README.md" "$dst/CLAUDE.md"
}
# Rebuilds stay OFF the live site until Akhil has seen them (his yes of 24 Dec 2026 to merge said they stay off sale until then).
# Photo Studio's first version was approved for sale on 12 Dec 2026 but is NOT on the live site yet (checked from outside on
# 25 Dec 2026: /apps/photo/ answers "page not found"). When the apps are staged, its copy stays the version from before the rebuild (main at f28c2213, 24 Dec 2026)
# until PHOTO_STUDIO_V2_LIVE=1 after his go (v2 also needs 'wasm-unsafe-eval' in the /apps/photo/ CSP of 00-hq/site/netlify.toml).
# Kalpa QR Pro's owner page (dynamic.html) is left out until QR_PRO_LIVE=1.
PHOTO_REF=f28c2213b1505a0b7d84e5928f633103a08ee5c3
[ "${PHOTO_STUDIO_V2_LIVE:-0}" = 1 ] && PHOTO_REF=HEAD
copy 02-jobcard/apps/photo-studio photo "$PHOTO_REF"
copy 02-jobcard/apps/jyotish jyotish
copy 02-jobcard/apps/bhasha-kids bhasha-kids
copy 08-microapps/qr qr
if [ "${QR_PRO_LIVE:-0}" != 1 ]; then rm -rf "$S/apps/qr/dynamic.html" "$S/apps/qr/dyn.css" "$S/apps/qr/src/dyn"; fi
for f in app-pay app-order app-verify app-unlock app-restore app-webhook app-paypal-order app-paypal-capture app-paypal-webhook app-dodo-checkout app-dodo-confirm app-dodo-webhook app-resume app-sheet app-move app-stand app-stand-order app-stand-verify kit-webhook ms-brief ms-claim ms-data ms-file ms-link ms-revise ms-status ms-video at-link at-file cs-data cs-skill; do
  npx -y esbuild@0.25.0 "$R/00-hq/site/netlify/functions/$f.mjs" --bundle --platform=node --format=esm --target=node20 --external:@netlify/blobs \
    --outfile="$S/netlify/functions/$f.mjs" --allow-overwrite --log-level=warning
  node --check "$S/netlify/functions/$f.mjs"
done
rm -rf "$S/netlify/functions/_apps" "$S/netlify/functions/_mapstory" "$S/netlify/functions/_agentteam" "$S/netlify/functions/_chartdata"   # ms-*, at-* and cs-* are bundled above
cp "$R/00-hq/design/tokens.css" "$S/apps/tokens.css"
# Kalpa QR was built as its own site; point its canonical at its place here. Only the app on sale goes in the sitemap.
# Every file, not only index.html: privacy.html and llms.txt carried the placeholder too (found 25 Dec 2026).
grep -rl 'kalpa-qr\.netlify\.app' "$S/apps/qr" | xargs -r sed -i 's#https://kalpa-qr\.netlify\.app/#https://kalpalabs.dpdns.org/apps/qr/#g'
rm -f "$S/apps/qr/sitemap.xml" "$S/apps/qr/robots.txt"
grep -q '/apps/photo/' "$S/sitemap.xml" || sed -i "s#</urlset>#  <url><loc>https://kalpalabs.dpdns.org/apps/photo/</loc><lastmod>$(date -u +%F)</lastmod></url>\n</urlset>#" "$S/sitemap.xml"
# PinVeil (A511) is HELD OFF the live site from 22 Dec 2026: Akhil wants the production rebuild (branch pinveil-v2)
# shown to him before it goes live. Set PINVEIL_LIVE=1 only after his go. Without it, /pinveil/ is removed.
P="$S/pinveil"; rm -rf "$P"
sed -i '\#/pinveil/#d' "$S/sitemap.xml"
if [ "${PINVEIL_LIVE:-0}" = 1 ]; then
  P="$S/pinveil"; rm -rf "$P"; mkdir -p "$P"
  git archive HEAD 08-microapps/pinveil | tar -x -C "$P" --strip-components=2
  rm -rf "$P/test" "$P/design" "$P/spec" "$P/dev" "$P/security" "$P/examples" "$P/packages" "$P/node_modules" "$P/netlify.toml" "$P/package.json" "$P/package-lock.json" "$P/README.md" "$P/404.html" "$P/sitemap.xml" "$P/robots.txt"
  # Every file in every folder: docs/, status/ and dashboard/ carried the placeholder too (found 25 Dec 2026).
  grep -rl 'pinveil\.netlify\.app' "$P" | xargs -r sed -i 's#https://pinveil\.netlify\.app/#https://kalpalabs.dpdns.org/pinveil/#g'
  grep -q '/pinveil/' "$S/sitemap.xml" || sed -i "s#</urlset>#  <url><loc>https://kalpalabs.dpdns.org/pinveil/</loc><lastmod>$(date -u +%F)</lastmod></url>\n</urlset>#" "$S/sitemap.xml"
fi
# Ledger Peaks (b6, rebuilt 24 Dec 2026) is HELD OFF the live site until Akhil's go (show him first): set LEDGERPEAKS_LIVE=1.
# Live: the app at /ledger-peaks/ (06-finops/app, its tools/tests stay out), its two functions bundled (/ledger-peaks/api/prices,
# /ledger-peaks/api/pack; they import 06-finops/src, so they must be bundled), and the page in the sitemap. The audit pack stays
# off sale in catalog.json until he says go. Not live: the page and both functions are removed from the stage.
L="$S/ledger-peaks"; rm -rf "$L" "$S/netlify/functions/_ledgerpeaks" "$S/netlify/functions/lp-pack.mjs" "$S/netlify/functions/lp-prices.mjs"
sed -i '\#/ledger-peaks/#d' "$S/sitemap.xml"
if [ "${LEDGERPEAKS_LIVE:-0}" = 1 ]; then
  mkdir -p "$L"
  git archive HEAD 06-finops/app | tar -x -C "$L" --strip-components=2
  for f in lp-pack lp-prices; do
    npx -y esbuild@0.25.0 "$R/00-hq/site/netlify/functions/$f.mjs" --bundle --platform=node --format=esm --target=node20 --external:@netlify/blobs \
      --outfile="$S/netlify/functions/$f.mjs" --allow-overwrite --log-level=warning
    node --check "$S/netlify/functions/$f.mjs"
  done
  grep -q '/ledger-peaks/' "$S/sitemap.xml" || sed -i "s#</urlset>#  <url><loc>https://kalpalabs.dpdns.org/ledger-peaks/</loc><lastmod>$(date -u +%F)</lastmod></url>\n</urlset>#" "$S/sitemap.xml"
fi
# Chart Story web app (b8, 24 Dec 2026) is HELD OFF the live site until Akhil has seen it and says go: without
# CHARTSTORY_LIVE=1 the /chart-story/ folder and its sitemap line are removed here. Its API functions (cs-data, cs-skill)
# answer only that app, so they stay. The folder is a copy of 08-microapps/chart-story/web (tools/sync_web.mjs --check in CI).
if [ "${CHARTSTORY_LIVE:-0}" != 1 ]; then rm -rf "$S/chart-story"; sed -i '\#/chart-story/#d' "$S/sitemap.xml"; fi
# Anti-clone row 11 / eng row 144 (Akhil's reel, 22 Dec 2026): nothing internal ships. Vendor READMEs, .gitignore and
# other notes are dropped (vendored code keeps its licence header in the file itself), then the whole folder is checked.
find "$S/apps" $([ -d "$P" ] && echo "$P") $([ -d "$L" ] && echo "$L") -type f \( -name '.*' -o -name '*.md' \) -delete
leak=$(cd "$S" && find . -type f \( -name '*.md' -o -name '*.py' -o -name '*.map' -o -name '*.test.*' -o -name '*.spec.*' -o -name '*.sh' -o -name '*.yml' -o -name '*.yaml' -o -name '.*' -o -name 'tsconfig*.json' -o -name '*.lock' \) | sort)
if [ -n "$leak" ]; then echo "STOP: internal files in the deploy folder (eng row 144):"; echo "$leak"; exit 1; fi
if grep -rlq 'sourceMappingURL=' "$S" --include='*.js' --include='*.mjs' --include='*.css'; then
  echo "STOP: a source map link is in the deploy folder (eng row 144)"; grep -rl 'sourceMappingURL=' "$S" --include='*.js' --include='*.mjs' --include='*.css'; exit 1
fi
# No placeholder address may ship (25 Dec 2026). kalpa-qr / pinveil / ledger-peaks .netlify.app were never ours: nobody holds
# those names, so anyone could register one and our pages would point customers and search engines at a stranger's site.
if ph=$(grep -rlE 'kalpa-qr\.netlify\.app|pinveil\.netlify\.app|ledger-peaks\.netlify\.app' "$S" 2>/dev/null) && [ -n "$ph" ]; then
  echo "STOP: a placeholder address is in the deploy folder:"; echo "$ph"; exit 1
fi
echo "apps staged: $(ls "$S/apps" | tr '\n' ' ')"
