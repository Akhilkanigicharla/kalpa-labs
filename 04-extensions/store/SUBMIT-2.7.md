# Tab Lifeboat 2.7: your laptop steps (about 20 minutes)

Before this, Claude merges PR 147 (after your yes) and runs the "Tab Lifeboat store release" workflow in **upload**
mode. That puts version 2.7.0 in your Developer Dashboard as a draft. Nothing goes to Google's review until you press
Submit in step 5.

1. **Open the dashboard.** Go to the Chrome Web Store Developer Dashboard, sign in with the Kalpa Labs Google account,
   and open Tab Lifeboat. The Package tab should show 2.7.0 as the draft.

2. **English listing.** Open Store listing. The name and the short summary come from the extension itself, so they
   change on their own. Paste the Description from `store/listing.md` (the part under "Description"), and pick
   Category "Workflow & Planning".

3. **The other 12 languages.** In Store listing, open the language menu at the top, choose a language, and paste the
   Description from `store/listing-i18n/<code>.md` (ro, es, de, fr, pt_BR, hi, ja, ru, id, it, tr, pl). Do this for
   each one. Screenshots can stay the English set; translated screenshots are optional.

4. **Screenshots.** Upload the 5 newest light screenshots from the "store-images" artifact of the latest passing
   "Kalpa quality" run on the merged commit (Claude will link it for you). The store takes at most 5, so the sharing
   screenshot replaces the notes one.

5. **Privacy tab and submit.** On the Privacy tab, check that the single purpose and the permission notes match
   "Single purpose" and "Permission justifications" in `store/listing.md` (2.7 adds no new permissions; paste the new
   sharing line if the box is older). Then press **Submit for review**.

Google's review usually takes a few days. Claude checks the status every morning and tells you when 2.7.0 is live.

Not needed now: Search Console (only for the official site badge), Microsoft Edge Add-ons and AlternativeTo listings
(each needs an account in your name; see `research/reach-plan-2026-12-22.md`).
