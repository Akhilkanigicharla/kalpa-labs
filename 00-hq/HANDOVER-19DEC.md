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
- Telegram channel description: the `bio` action was dispatched at 10:3x UTC (promo-autopilot run 50476410106).
  Check that the run printed "added the terms page link". If it says the bot can't change the description, the bot
  needs the "change channel info" admin right (Akhil, in Telegram).

Left to do (no Claude needed unless something fails):
1. Watch for packs reaching Akhil's Post/Skip queue: autopilot status, or the outbox in `00-hq/knowledge/marketing/outbox.json`.
2. When Map Story or PinVeil goes live: set `link`, `grade: pass`, `checked_at` and `evidence` in products.json after the
   production-grade check. The queue then fills in LINK_HERE and offers the launch posts.
3. PinVeil prices are not approved: launch posts name none. Map Story prices sit only on its page (PR 139, open).
4. Legal cap is 4 reviews a day (IST). On 19 Dec legal.json shows 6 tasks with that day's date; worth a look.
5. Working notes: `/mnt/project-files/.task-notes/cmsg_01RnpDjgRqoxNGUMzd4qz4rQURnf5zbC8ijMApkD6Aq5Kq/working-notes.md`.
