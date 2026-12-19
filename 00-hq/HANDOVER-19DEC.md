# Handover, 19 Dec 2026

## TET notes + organic plan

**Done**
- Organic customers plan: `00-hq/marketing/ORGANIC-CUSTOMERS-PLAN-2026-12-19.md`, merged to main (PR 141, Akhil: "Merge all 5").
- TG TET free notes: PR 146 (branch `b3/tg-tet-notes`, all checks green). It adds `/kits/notes/tg-tet-paper-1/` (111 notes) and `/kits/notes/tg-tet-paper-2/` (189 notes). All 252 notes were checked three ways: 196 held, 56 corrected, 0 dropped (`03-kits/research/factcheck/tg-tet-2026-12-19.json`). Sitemap, llms.txt and the CI 390 px tap sweep include the new pages.

**Left, in order (no Claude needed after step 1)**
1. Merge PR 146 (Akhil's yes).
2. Deploy the site in the next batch, before hall tickets on 28 Dec: `python3 00-hq/tools/deploy_budget.py --site kalpa-labs`, then the staged deploy from the kalpa-labs Claude Code env or Akhil's laptop (recipe in `00-hq/log/2026-12-11.md`, `00-hq/launch/DEPLOY-SITE.md`), then `python3 00-hq/launch/smoke.py` and `python3 00-hq/tools/indexnow.py`. Under the standing go this can go live once the checks pass; tell Akhil after.
3. Add `tg-tet` notes to the Telegram study-post rotation (`00-hq/marketing/autopilot/calendar.json` kit-notes slots), TET first until 15 Jan. Posts still wait for Akhil's Post / Approve all tap.
4. From the plan (section 8): Tab Lifeboat listing rewrite + rating ask after the 3rd restore; the CEO job reads Netlify request logs daily (`NETLIFY_AUTH_TOKEN`); Shorts from checked notes; launch packs held for gated products.

**Akhil only (taps and one-time laptop steps)**
- Google Search Console (ROADMAP C66, about 10 min), then the Bing import from Search Console.
- One "Approve all" tap a day on the Telegram card (3 of 6 study posts expired 16–19 Dec).
- Yes or no to renaming the two Telegram channels for Telegram search.
- Kit email setup, which reopens ₹199 kit sales.
