# Handover: mobile app and micro-apps (22 Dec 2026)

Task: "Move the mobile app and micro-apps forward toward launch". Sir's latest asks (22 Dec): "Parallely develop all the Apps"; "What about the apps search for best GitHub repo" (for each app, compare top open-source repos by stars/activity with a commercial-use licence, adopt what fits, list repos + licences in the PR). Not started yet: the GitHub repo comparison.

## Done and merged earlier
- PR 109 (18 Dec): PayPal flow, QR printed stand page, Photo Studio errors.js, app webhooks.
- PR 115 (18 Dec): one Razorpay webhook for every world, derived unlock key, refund polling (12 h).

## Open draft PRs (22 Dec, not merged; merging needs Sir's yes)
- **PR 156 Bhasha Kids family pack** (branch apps/kids-pack-2212). CI green. Free: 5 lessons per language; pack adds 8 (all existing words). Parent-gated Grown-ups screen, $9.99, restore by payment ID, server unlock check (token only). `PAYWALL_ON` in src/pack.js = false while catalog kids-pack on_sale false (a test keeps them equal); `?pack=preview` shows the lock. Not done: 390 px sweep of the locked view.
- **PR 157 Photo Studio** (branch apps/photo-studio-launch-2212). CI green. Schengen spec verified on 5 official pages (light grey fill, France rule); UAE size still unconfirmed (no government page gives it); README India 80-85% fixed; friendly errors for wrong/empty/huge files; "Saved" line after save; sw cache v11. 39 tests pass.
- **Jyotish naming kit** (branch apps/naming-kit-2212, no PR yet). 4 commits incl. a WIP save; 42 tests pass. Adds a two-source evidence workflow (Wikidata CC0 via QLever, Aksharantar, Sahasranama MIT). Result: coverage still 1 of 108 syllables ready (74 thin, 33 none); free open data adds only ~5 names. 28 names wait in research/name-review-next-2026-12-22.csv for a human meaning check. Next: review the WIP diff, open a draft PR, and decide (with Sir) on a human-checked name source; do not lower the threshold.

## Next steps (no Sir needed)
1. Open the Jyotish draft PR from apps/naming-kit-2212 after reviewing the WIP commit.
2. Kalpa QR: add a `tel:` round-trip test; README "editable dynamic codes" line marked as later (R-b8-security-20261221 claim; its "no Telugu/Hindi" claim is false).
3. GitHub repo comparison per app (Sir's ask above), adopt what fits, list repos + licences in each PR.
4. Add /apps/photo/ and /apps/pay/photo-in/ to 00-hq/launch/smoke-targets.json and worlds health once live.
5. Rate limits in pay-core reset on a cold start (in-memory); a Blobs-backed counter would fix it.

## Waiting on Sir
- Merge PRs 156 and 157 (his yes).
- Laptop: PayPal Business keys + PAYPAL_WEBHOOK_ID in Netlify (all USD offers incl. kids pack $9.99 need it); one site deploy + a live test buy.
- Switch on: qr-stand (₹399), kids-pack (after a native speaker checks every Telugu/Hindi word), naming-kit (after enough checked names).
- Native-speaker check of Telugu/Hindi strings; a real-phone print test of a 4x6 Photo Studio sheet.

Working notes: /mnt/project-files/.task-notes/cmsg_01RnpDjgRqoxNGUMzd4qz4rQVw1aU2nuwfTihTywmzoUjm/working-notes.md
