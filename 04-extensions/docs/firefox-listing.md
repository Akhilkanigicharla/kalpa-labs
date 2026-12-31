# Tab Lifeboat on Firefox: listing text and the steps on the laptop

Not submitted. Prepared 24 Dec 2026 on branch b4/tlb-review-firefox. Facts and sources: research/firefox-amo-2026-12-24.md.

## Listing (copy into the form)
- **Name:** Tab Lifeboat – Auto-save Tabs & Tab Groups (from the package; Mozilla shows it as is)
- **Add-on URL (slug):** `tab-lifeboat-kalpa` (`tab-lifeboat` belongs to another company's add-on)
- **Summary (226 characters, limit 250):** Never lose your tabs again. Tab Lifeboat saves your tabs and tab groups by itself every few minutes, so a crash, an update or a closed window costs you nothing. Restore everything in one tap. Free; Pro adds 90 days of history.
- **Description:**
  Firefox crashed, an update restarted it, or you closed the wrong window? Open Tab Lifeboat and tap Restore.

  What it does
  - Saves all your tabs and tab groups by itself every 5 minutes, on this computer only. No account.
  - Save or "save and close" a window in one tap to free memory; bring it back with its tab groups.
  - Search every tab you ever saved, by title, site, note or #tag.
  - Restore points, a trash you can undo, duplicate and stale-tab clean-up, starter packs, tab groups on a schedule.
  - Move in from OneTab, Session Buddy, Tab Session Manager or a bookmarks file.
  - Share a set of tabs as one link; the tabs travel inside the link, nothing is stored on a server.

  Free and Pro
  Everything above is free. Pro ($4 for 30 days, $19 for a year or $36 once, never renewed by itself) adds 90 days of
  snapshot history, a backup file saved every day, locked backups, 12 spaces and more. New installs get a 14-day Pro
  trial with no card.

  Privacy
  Your tabs stay on your computer. Firefox asks you itself before anything is sent (usage counts, feedback and the
  Pro payment check are all off until you allow them). Privacy policy: https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html
- **Categories:** Tabs; Privacy & Security
- **Tags:** tabs, session, backup, restore, tab groups
- **Support email:** hustlerlobo29@gmail.com · **Homepage:** https://kalpalabs.dpdns.org/tab-lifeboat/
- **This add-on requires payment, non-free services or software:** tick it (Pro is paid)
- **Licence:** All Rights Reserved (or the one Akhil picks)
- **Privacy policy:** paste the Firefox section of the page above, or link it
- **Screenshots (1280×800):** amo-popup.png and amo-options.png from the shots/tlb-review branch
- **Source code:** upload `tab-lifeboat-<version>-sources.zip`; it holds SOURCE-README.md with the build steps
- **Notes to reviewer:** "Built with WXT (Vite). Build steps in SOURCE-README.md inside the source zip. Data: required
  none; optional categories are requested with permissions.request only when the person turns on usage insights, presses
  Send on the feedback page, or pastes a payment ID to turn Pro on (financialAndPaymentInfo: the payment ID goes to
  kalpalabs.dpdns.org, then a daily check of that ID)."

## Steps on the laptop (Akhil, about 15 minutes; nothing here is done by Claude)
1. Sign in at https://addons.mozilla.org/developers/ with the account behind profile 20271622 (two-step sign-in is required).
2. Accept the Firefox Add-on Distribution Agreement when the Developer Hub shows it.
3. Download the two zips Claude sends you (tab-lifeboat-<version>-firefox.zip and …-sources.zip), built from main after the merge.
4. Developer Hub → Submit a New Add-on → "On this site" → upload `…-firefox.zip` → choose Firefox (desktop only).
5. Answer "Yes" to "Do you need to submit source code?" and upload `…-sources.zip`.
6. Fill the listing from the section above, then Submit Version. Mozilla reviews it; nothing is public until it passes.
