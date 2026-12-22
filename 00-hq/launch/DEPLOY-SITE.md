# Deploy the company site (kalpalabs.dpdns.org), step by step

Written 12 Dec 2026 for the deploy before the 13 Dec soft launch. One Netlify site (`kalpa-labs`, id 187b4397-f16b-4642-ab64-87d15bd43b47) serves the home page, `/kits/` (shop) and `/kits/app/` (study tracker), so one deploy covers all three.

**Where to run it:** a Claude Code session in Akhil's cloud environment **kalpa-labs** (the only one whose network reaches `netlify-mcp.netlify.app` and `api.netlify.com`). Other sessions get "fetch failed".

**Needs:** Akhil's go for this deploy (rule 9). Nothing here takes money, opens accounts or messages anyone.

## 1. Before
1. Clone main. The latest **Kalpa quality** run on that exact commit is green (all jobs). If red, stop and fix first.
2. `python3 00-hq/tools/deploy_budget.py --site kalpa-labs` exits 0.
3. `node 00-hq/site/tests/chat.test.mjs`, `python3 00-hq/site/test_headers.py`, `python3 00-hq/site/tests/test_seo.py 00-hq/site` and `python3 00-hq/site/tests/test_home_static.py` pass. The last one fails if `index.html` loads a stale `app.js?v=` (app.js is cached for a year, so a stale version keeps old JS on returning phones); fix with `python3 00-hq/site/tests/test_assets.py --fix` and commit.

## 2. Build the upload folder (same recipe as 10–11 Dec)
Since 19 Dec 2026 the block below is also one script: `bash 00-hq/launch/stage_site.sh /tmp/stage` (add `--apps` for the
/apps/ step). The autoship deploy job (`00-hq/autoship/README.md`) uses it.
```bash
R=$PWD; S=/tmp/stage; rm -rf $S /tmp/trk; mkdir -p $S
git archive HEAD 00-hq/site | tar -x -C $S --strip-components=2
ids="ctet gate-2027-cs ibps-clerk ibps-po ibps-rrb-clerk ibps-rrb-po sbi-po ssc-cgl ssc-chsl ssc-gd ssc-mts tslprb-constable tg-tet tgpsc-group-1 tgpsc-group-2 tgpsc-group-3 tgpsc-group-4 ts-dsc-sa ts-dsc-sgt upsc-cse"
a=""; for i in $ids; do a="$a --only $i"; done
python3 03-kits/tracker-app/build.py $a --out /tmp/trk
rm -rf $S/kits/app && mkdir -p $S/kits/app && cp -r /tmp/trk/* $S/kits/app/ && rm -f $S/kits/app/_headers
npx -y esbuild@0.24.0 $R/00-hq/site/netlify/functions/chat.mjs --bundle --platform=node --format=esm \
  --external:@netlify/blobs --outfile=$S/netlify/functions/chat.mjs --allow-overwrite
node --check $S/netlify/functions/chat.mjs
rm -rf $S/tests $S/test_headers.py $S/lighthouserc.json $S/site.js $S/*.md   # *.md: internal notes such as LEGAL-PAGES.md (eng row 144)
```
**Kit sales switch (17 Dec 2026):** with live Razorpay keys, `/kits/pay/<kit>/` shows "Payments open soon" and `/kits/api/order` and `/kits/api/verify` answer 503 until BOTH `RAZORPAY_WEBHOOK_SECRET` is set and the Netlify env var `KIT_SALES` is `on` (Functions scope). Akhil sets `KIT_SALES=on` after testing one real sale; a redeploy is needed for the change to take effect. Test keys ignore the switch.

**Kit delivery (18 Dec 2026):** `KIT_LINKS`, `KIT_MAIL_URL` and `KIT_MAIL_SECRET` (Functions scope) switch on the kit's download button after payment and the automatic email; steps in `03-kits/delivery.md`, "Automatic kit email". Without them every sale is still recorded and Akhil's Telegram line says to send the kit by hand.

**Apps (A489, from 12 Dec):** after the block above, run `bash 00-hq/launch/stage_apps.sh $S`. It adds Photo Studio, Jyotish, Bhasha Kids and Kalpa QR at `/apps/photo/`, `/apps/jyotish/`, `/apps/bhasha-kids/`, `/apps/qr/`, bundles the app checkout functions (`/apps/pay/:item/`, `/apps/api/order`, `/apps/api/verify`, `/apps/api/unlock`, `/apps/api/restore`), copies the design tokens to `/apps/tokens.css` and adds `/apps/photo/` to the sitemap. Only Photo Studio (₹99) takes money, and only once RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET are set (since 18 Dec the unlock signing key is derived from the Razorpay key secret; an optional APP_UNLOCK_SECRET of 32+ characters overrides it); the other offers show "opens soon". Also check with `curl -sI <deploy preview>/apps/bhasha-kids/` that Permissions-Policy allows `microphone=(self)` (two header rules match that path). After deploy also check at 390 px: `/apps/photo/` saves a photo with the preview mark; `/apps/pay/photo-in/` shows ₹99, the 18+ tick and the Pay button; `/apps/pay/naming-kit/` says opens soon.

**App payments, refunds and PayPal (18 Dec 2026, PR 109):** `stage_apps.sh` also bundles `/apps/api/webhook`, `/apps/api/paypal-order`, `/apps/api/paypal-capture` and `/apps/api/paypal-webhook`. Every app sale is written to the Netlify Blobs store `app-sales`; a refund or lost dispute ends the unlock. One payment setup for every world (Akhil, 18 Dec 2026: "use all the existing ones in all the worlds"): the apps use the Razorpay keys and the Razorpay webhook already set up for the kits. The existing webhook `/kits/api/webhook` also takes app payments and refund/dispute events and hands them to the app handler (`stage_apps.sh` bundles kit-webhook for this), so there is no new Razorpay webhook and no new secret. A refund made in the Razorpay or PayPal dashboard ends the unlock within 12 hours even without a refund event (the unlock check asks the payment company at most twice a day). Optional on the existing Razorpay webhook: also tick refund.processed and payment.dispute.lost, so refunds and lost disputes end access at once. PayPal has no existing keys, so buyers abroad still need Akhil's PayPal Business app: `PAYPAL_CLIENT_ID`, `PAYPAL_CLIENT_SECRET` (Functions scope), `PAYPAL_ENV=live` only after a sandbox test, and a PayPal webhook to `https://kalpalabs.dpdns.org/apps/api/paypal-webhook` (PAYMENT.CAPTURE.COMPLETED, PAYMENT.CAPTURE.REFUNDED, PAYMENT.CAPTURE.REVERSED) whose ID goes in `PAYPAL_WEBHOOK_ID`. Until then the $4.99 page says payments from outside India open soon. The printed QR shop stand (₹399, Hyderabad) is ordered at `/apps/stand/` (also bundled by `stage_apps.sh`); it shows "opens soon" until `qr-stand` has `on_sale: true` in `_apps/catalog.json`, and each paid order reaches Akhil on Telegram with the payment ID only (the delivery details are in that payment's Razorpay notes). Once the apps are live, add `/apps/photo/` and `/apps/pay/photo-in/` to `00-hq/launch/smoke-targets.json` so the 6-hourly smoke run Telegrams Akhil if either breaks.

Why: the chat function imports `01-botbhai/botbhai/core/minor.js` from outside the site folder, so it is bundled first; the tracker ships only the 20 kits whose syllabus is checked; test files and the unused `site.js` are never uploaded.

## 3. Deploy
Ask the Netlify connector for `deploy-site` with the site id above, then run the command it returns **from `$S`** with `NODE_USE_ENV_PROXY=1` in front (Node's fetch ignores the proxy otherwise).

**Draft first (eng row 56, 17 Dec 2026 audit):** run that command once **without `--prod`**. Netlify answers with a draft URL (`https://<id>--kalpa-labs.netlify.app`) that real visitors never see. Against it, run `python3 00-hq/site/tests/pentest_live.py <draft URL>` and `python3 00-hq/site/tests/test_tap_sweep.py <draft URL>/` (where Playwright is installed), and open it on a phone. Only when both pass, run the same command with `--prod`. A draft deploy does not publish anything.

## 4. After (from outside, before telling Akhil it is live)
1. Add a row to `00-hq/log/deploys.csv`; `python3 00-hq/launch/smoke.py --only hq-site kits-shop kits-tracker` passes; `python3 00-hq/site/tests/pentest_live.py https://kalpalabs.dpdns.org` passes.
2. Phone check at 390 px, light and dark:
   - top line reads "Website and Telegram chat today"; tree bubbles show tasks only (no robot names, no job card line);
   - signup form: no "Try again" button until a send fails; consent box 22 px; EN/తెలుగు buttons at least 44 px;
   - chat: ask "do you sell printed kits?" and it says kits are digital;
   - `/kits/` lists 4 kits, `/kits/rrb-ntpc/` is 404; `/kits/app/` opens, a topic tick counts once on a double tap;
   - `/netlify/functions/chat.mjs` and `/package.json` are 404.
3. Anything wrong: roll back with `00-hq/launch/ROLLBACK.md` section 1 (publish the previous deploy, no new credit).

## Not in this deploy
- Kit checkout (Razorpay) is in draft PR #8 and the UPSC + Tax kits are in PR #14; neither is on main. They go out only after Akhil says yes to each and, for payments, sets his own Razorpay keys.
