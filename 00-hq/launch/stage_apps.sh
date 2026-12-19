#!/usr/bin/env bash
# Adds the four Kalpa apps and their checkout to a staged company-site folder (12 Dec 2026, A489; Akhil said yes to the prices).
# Run after step 2 of DEPLOY-SITE.md:  bash 00-hq/launch/stage_apps.sh /tmp/stage
#   /apps/photo/        Kalpa Photo Studio  (02-jobcard/apps/photo-studio)
#   /apps/jyotish/      Kalpa Jyotish       (02-jobcard/apps/jyotish)
#   /apps/bhasha-kids/  Kalpa Bhasha Kids   (02-jobcard/apps/bhasha-kids)
#   /apps/qr/           Kalpa QR            (08-microapps/qr)
#   /apps/pay/:item/, /apps/api/order, /apps/api/verify, /apps/api/unlock, /apps/api/restore  (Netlify functions, bundled here like chat.mjs)
#   /apps/api/webhook (Razorpay), /apps/api/paypal-order, /apps/api/paypal-capture, /apps/api/paypal-webhook (18 Dec 2026, PR 109)
#   kit-webhook is bundled here too: since 18 Dec it hands app payments to _apps/webhook.mjs, and _apps/ is removed below
#   @netlify/blobs stays external: Netlify installs it from 00-hq/site/package.json, as for chat.mjs
#   /pinveil/          PinVeil             (08-microapps/pinveil; free early access, no checkout)
#   /apps/tokens.css    the Kalpa design tokens for the pay page (copy of 00-hq/design/tokens.css)
# Only committed files are copied (git archive), never tests, research, design notes, node_modules or per-app netlify.toml.
set -euo pipefail
S="${1:?usage: stage_apps.sh STAGE_DIR}"
R="$(git rev-parse --show-toplevel)"
cd "$R"
copy() { # $1 repo folder, $2 target under /apps
  local dst="$S/apps/$2"; rm -rf "$dst"; mkdir -p "$dst"
  git archive HEAD "$1" | tar -x -C "$dst" --strip-components="$(echo "$1" | tr -cd / | wc -c | awk '{print $1+1}')"
  rm -rf "$dst/test" "$dst/tests" "$dst/tools" "$dst/research" "$dst/design" "$dst/netlify.toml" "$dst/package.json" "$dst/package-lock.json" "$dst/README.md" "$dst/CLAUDE.md"
}
copy 02-jobcard/apps/photo-studio photo
copy 02-jobcard/apps/jyotish jyotish
copy 02-jobcard/apps/bhasha-kids bhasha-kids
copy 08-microapps/qr qr
for f in app-pay app-order app-verify app-unlock app-restore app-webhook app-paypal-order app-paypal-capture app-paypal-webhook app-stand app-stand-order app-stand-verify kit-webhook; do
  npx -y esbuild@0.25.0 "$R/00-hq/site/netlify/functions/$f.mjs" --bundle --platform=node --format=esm --target=node20 --external:@netlify/blobs \
    --outfile="$S/netlify/functions/$f.mjs" --allow-overwrite --log-level=warning
  node --check "$S/netlify/functions/$f.mjs"
done
rm -rf "$S/netlify/functions/_apps"
cp "$R/00-hq/design/tokens.css" "$S/apps/tokens.css"
# Kalpa QR was built as its own site; point its canonical at its place here. Only the app on sale goes in the sitemap.
sed -i 's#https://kalpa-qr.netlify.app/#https://kalpalabs.dpdns.org/apps/qr/#g' "$S/apps/qr/index.html"
rm -f "$S/apps/qr/sitemap.xml" "$S/apps/qr/robots.txt"
grep -q '/apps/photo/' "$S/sitemap.xml" || sed -i "s#</urlset>#  <url><loc>https://kalpalabs.dpdns.org/apps/photo/</loc><lastmod>$(date -u +%F)</lastmod></url>\n</urlset>#" "$S/sitemap.xml"
# PinVeil (A511, live from 19 Dec 2026 under the standing go: free early access, no prices) lives at /pinveil/.
P="$S/pinveil"; rm -rf "$P"; mkdir -p "$P"
git archive HEAD 08-microapps/pinveil | tar -x -C "$P" --strip-components=2
rm -rf "$P/test" "$P/design" "$P/netlify.toml" "$P/package.json" "$P/package-lock.json" "$P/README.md" "$P/404.html" "$P/sitemap.xml" "$P/robots.txt"
sed -i 's#https://pinveil.netlify.app/#https://kalpalabs.dpdns.org/pinveil/#g' "$P"/*.html "$P/llms.txt"
grep -q '/pinveil/' "$S/sitemap.xml" || sed -i "s#</urlset>#  <url><loc>https://kalpalabs.dpdns.org/pinveil/</loc><lastmod>$(date -u +%F)</lastmod></url>\n</urlset>#" "$S/sitemap.xml"
echo "apps staged: $(ls "$S/apps" | tr '\n' ' ')"
