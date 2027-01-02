#!/usr/bin/env bash
# Runs every BotBhai test. No network or API keys needed.
set -e
cd "$(dirname "$0")/.."
node core/engine.test.js
node core/poster.test.js
node core/slots.test.js
node core/slots.fuzz.test.js
node core/slots.tz.test.js   # salon hardening 23 Dec 2026: time zones (DST), prep/clean-up buffers
node core/spelling.test.js   # Romanised Telugu/Hindi spelling on 42 realistic salon messages
node core/guard.test.js      # person / upset / STOP before any model, 2-miss hand-over, reminder buttons + templates
node core/regression.test.js
node core/smartfill.test.js
node core/slotadvice.test.js
node core/receipt.test.js
node core/costmeter.test.js  # A287 message cost meter + ROI
python3 tools/test_receipt_ui.py
node core/bridal.test.js
node core/automations.test.js
node core/growth.test.js  # A155 growth agents: consent gate, lead follow-up, owner-approved posts
node core/nudges.test.js
node core/realestate.test.js
node core/whocomesback.test.js
node web/figure/booking-model.test.js
node web/widget.test.js   # audit 17 Dec 2026: chat frame loads on first tap, aria-expanded, Escape, focus, press feedback
node web/figure/build.mjs --audit | tail -1 | grep -qx "audit passed"  # A81 anatomy geometry audit
node webhook-door/test.mjs
node core/lang.test.js
node core/minor.test.js
node core/models.test.js
node core/humanize.test.js
node core/fallback.test.js
node core/billing.test.js
NO_DELAY=1 node core/functions/webhook.test.js
NO_DELAY=1 node core/functions/small-faults.test.js   # faults found by the 155 code checks: complaint alert, double invoice, paise, erase, swapped prices
NO_DELAY=1 node core/functions/waprovider.test.js   # provider layer: Meta direct, 360dialog, Twilio (signatures, repeats, 24 h window)
NO_DELAY=1 node core/functions/flow.test.js
NO_DELAY=1 node core/functions/agents.test.js
NO_DELAY=1 node core/functions/hardening.test.js
NO_DELAY=1 node core/functions/salon.test.js   # salon booking end to end: hand-over + transcript, opt-in, reminders, taps, freed slots, owner numbers
node tools/load_test.js   # A313: 50 web + 50 WhatsApp customers at once, forged webhooks, same-slot race
node core/functions/opsalert.test.js
NO_DELAY=1 node core/functions/paging.test.js
NO_DELAY=1 node core/functions/billing.test.js
node core/functions/admin.test.js
node core/functions/housekeeping.test.js   # audit 17 Dec 2026: daily data-retention clean-up matches the policy page
NO_DELAY=1 node core/functions/push.test.js   # A134 owner app alerts: VAPID + aes128gcm (http_ece golden), subscribe rules, hand-over + 9 PM summary
NO_DELAY=1 node core/functions/activity.test.js   # A136 agent ↔ owner feed: per-agent keys, OK/No once, posts only after OK
NO_DELAY=1 node core/functions/onboard.test.js   # A133 form → config → invite → 10 test chats → owner go live
NO_DELAY=1 node core/functions/paid.test.js   # A122 Paid button → one receipt, serial +1
NO_DELAY=1 node core/functions/telegram.test.js
NO_DELAY=1 node core/functions/chat-lang.test.js
NO_DELAY=1 node core/functions/aifallback.test.js
node qa/depth.test.js
node core/comments.test.js
NO_DELAY=1 node core/functions/comments.test.js
node qa/swarm.test.js
if psql -X -d postgres -tAc "select 1" >/dev/null 2>&1; then bash supabase/test.sh; else echo "(SQL schema test skipped: needs a local Postgres; see supabase/test.sh)"; fi
node ../../00-hq/agents/run.test.js
node ../../00-hq/agents/tasks.test.js
python3 leadfinder/test_leadfinder.py
python3 leadfinder/test_enrich.py
python3 seo/test_seo.py
python3 seo/test_private_noindex.py
for st in salon gym realestate examkits; do  # 20 Kalpa SEO checks on a sample client site of each type
  d=$(mktemp -d); echo '{"site_url":"https://glow.example","areas":["Jubilee Hills"]}' > "$d/c.json"
  python3 seo/seo_bot.py --setup "$st" --config "$d/c.json" --out "$d/out" >/dev/null
  python3 ../../00-hq/site/tests/test_seo.py "$d/out/site" https://glow.example
done
python3 tools/test_cards.py
python3 social/test_social.py
python3 tools/test_activity_feed.py   # A136 check: Social Team draft → feed → owner taps OK at 390 px → only then posted
python3 social/test_youtube.py
python3 social/test_voiceover.py
python3 social/test_captions.py
python3 social/test_captions_timing.py
python3 social/test_sfx.py
python3 social/test_hfvideo.py
python3 ../../00-hq/marketing/test_marketing.py
python3 ../../00-hq/marketing/autopilot/test_autopilot.py
python3 ../../00-hq/marketing/autopilot/test_formats.py
python3 ../../00-hq/marketing/swarm/test_swarm.py
python3 ../../00-hq/marketing/test_pipeline.py
python3 tools/test_sales_kit.py
python3 tools/test_addon_pages.py   # BotBhai add-on pages: prices from prices.json, proposals hidden until approved
python3 tools/test_legal_pack.py   # A135 policy pack: 8 pages, facts tied to agreement/prices/schema, 390 px tap sweep
python3 tools/test_offer.py
python3 tools/test_visit_sheet.py
python3 tools/test_glowup.py
python3 voice/test_recorded_tts.py
(cd voice && python3 test_callparts.py)
python3 voice/evals/test_evals.py
if python3 -c "import pipecat" 2>/dev/null; then (cd voice && python3 test_prompt.py && python3 test_turns.py && python3 test_callhooks.py && python3 test_webcall.py 2>&1 | tail -1); else echo "(voice prompt test skipped: pip install -r voice/requirements.txt)"; fi
# One command per line: with set -e, a failure inside an "a && b && c" chain (except the last) was silently ignored.
if python3 -c "import playwright" 2>/dev/null; then
  for t in screens test_inbox_ui test_inbox_pwa test_owner_app test_billing_ui test_admin_ui test_onboard_ui test_dashboard_ui test_paid_ui test_turnstile_ui test_chat_ui test_web_ux test_taps csp_owner_pages; do python3 tools/$t.py; done
else echo "(390 px screen check skipped: needs Python Playwright + Chromium)"; fi
echo "ALL BOTBHAI TESTS PASSED"
