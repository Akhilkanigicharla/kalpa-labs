# Handover, 19 Dec 2026

Each team adds its own section. Not legal advice; Akhil decides anything public.

## Marketing (swarm, 19 Dec 2026)

Runs on its own, with no Claude: `agents.yml` (free models: the queue run, Vigil, `swarm.py advance`, `team_watch.py` legal) and
`promo-autopilot.yml` (Post/Skip cards and posting after Akhil taps). Nothing posts without his Post tap.

Done and merged on 18-19 Dec:
- PR 117: 26-agent team v3 plus ML (hook scorer, timing bandit, trend radar, A/B).
- PR 121: campaign cards so the judge sees the product facts.
- PR 136: legal reads only whole packs, and a failed legal review is retried once.
- PR 142: Map Story and PinVeil launch campaigns (`"prelaunch": true` in products.json, facts in `00-hq/marketing/launch/`).
  Launch posts write LINK_HERE, name no prices and wait until each product passes the production-grade check.
  Lens now runs the queue's own lint before legal.
- PR 145: legal checks the site-wide details once per pack (SITE-WIDE block pointing to /terms), not in every post.
  Sources are in `00-hq/research/legal-social-posts-2026-12-19.md`. Also adds the autopilot `bio` action.

State at 10:35 UTC, 19 Dec:
- Tips campaign M-tips-b3-2026w51 stopped after 2 legal reviews (the old per-post rule). Leave it; w51b covers the same topics.
- M-tips-b3-2026w51b gets a queue-lint rewrite (copy-r3), then legal.
- M-b3-tracker-2026w51 round 2 is being written, then legal under the new scope.
- M-b8-map-story-launch and M-b8-pinveil-launch start on the next agents run after PR 142.
- Telegram channel description: done 19 Dec 10:35 UTC; the `bio` action added the terms page link and read it back.

Left to do (no Claude needed unless something fails):
1. Watch for packs reaching Akhil's Post/Skip queue: autopilot status, or the outbox in `00-hq/knowledge/marketing/outbox.json`.
2. When Map Story or PinVeil goes live: set `link`, `grade: pass`, `checked_at` and `evidence` in products.json after the
   production-grade check. The queue then fills in LINK_HERE and offers the launch posts.
3. PinVeil prices are not approved: launch posts name none. Map Story prices sit only on its page (PR 139, open).
4. Legal cap is 4 reviews a day (IST). On 19 Dec legal.json shows 6 tasks with that day's date; worth a look.
5. Working notes: `/mnt/project-files/.task-notes/cmsg_01RnpDjgRqoxNGUMzd4qz4rQURnf5zbC8ijMApkD6Aq5Kq/working-notes.md`.

## Map Story (19 Dec 2026, b8)
Done: PR 52 (policy pages 1.0, Hyderabad + email only, Akhil "Merge all 5") and PR 139 (Map Story) merged to main.
Sample video self-test on GitHub (map-story-orders run 50476293090) passed with the real free models; video is the run's artifact.
Razorpay items mapstory-in (₹299 skill) and mapstory-video-in (₹499 video) are on_sale true in main. PayPal items stay off and
their buttons are hidden in the HTML (comments show how to put them back).
Left, in order:
1. Akhil (laptop, GitHub Settings > Secrets and variables > Actions > Variables): add MAP_STORY_ORDERS = on. Without it the
   video order queue does not run (paid video orders would wait). Check NETLIFY_SITE_ID variable and NETLIFY_AUTH_TOKEN secret exist.
2. One Netlify deploy of 00-hq/site from main (deploy session in the "kalpa-labs" env). This puts /terms, /refunds,
   /shipping and /map-story/ live.
3. Live test from a phone: /map-story/ loads, Pay ₹299 opens Razorpay, /terms opens. Then check the next map-story-orders
   run uploads the skill zip (log line "skill zip: uploaded").
4. PayPal later: set PayPal Business keys in Netlify, flip mapstory-intl / mapstory-video-intl on_sale true in
   00-hq/site/netlify/functions/_apps/catalog.json, restore the two commented buttons, update tests/mapstory.test.mjs.
Notes: 08-microapps/map-story/README.md, research/legal-read-2026-12-19.md.
