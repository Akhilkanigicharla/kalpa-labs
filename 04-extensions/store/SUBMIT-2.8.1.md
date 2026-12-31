# Tab Lifeboat 2.8.1 · Chrome Web Store submission sheet

Prepared 31 Dec 2026. Nothing here is sent until Akhil says yes. Read the live store page again on the day you submit.

## Where things stand

- **Live on the store:** version 2.8.0, published 25 Dec 2026 by the "Tab Lifeboat store release" workflow (`publish`, from `main` at `e0ad6c98`).
  - That run's log shows `WXT_CHECKOUT_OPEN`, `WXT_GOOGLE_CLIENT_ID` and `WXT_LICENCE_PUBLIC_KEY` empty.
  - So the store build has:
    - no checkout buttons (they say "Checkout opens in the next update");
    - no Google Drive (the card says it is being set up);
    - no licence keys.
  - "Already paid? Enter your payment ID" does work.
- **The store needs a higher number,** so this release is **2.8.1**.
- **Release branch** `tlb/release-2.8.1` holds:
  - PR 405, with the second delete path fixed;
  - PR 412;
  - the second check's fixes 2, 3, 4, 7, 8, 9, 10, 12 and 13.
  Each fix has a test that fails without it.
- **Update test** (store workflow): upgrades from the live 2.8.0 and checks that nothing is lost:
  - sessions, groups, snooze, Recently deleted;
  - a restore point, a space and a locked backup file made in 2.8.0;
  - the trial ending;
  - a paid month from our own checkout being refunded;
  - restoring a backup file with closed windows.

## Old and new text, side by side

### Old (live today)

```
Lost your tabs to a crash, an update or a "helpful" cleanup? Tab Lifeboat keeps them safe.

• Save every window, pinned tab and tab group in one click. Nothing gets closed.
• Restore brings back tab group names, colours and collapsed state.
• Automatic snapshots every few minutes, kept on your computer.
• Move in from OneTab or Session Buddy, with a preview before anything is added.
• Download one backup file with every session. Restoring it twice never makes doubles.

Privacy: your tabs stay on your computer. No account, no servers, no analytics, no ads. Policy: https://akhilkanigicharla.github.io/kalpa-labs/privacy.html

Free for ever: saving, restoring, imports, the backup file and the last 3 snapshots.
Pro is not on sale yet: longer snapshot history and backups that run by themselves will come later, and the price will be shown before it opens. Terms: https://akhilkanigicharla.github.io/kalpa-labs/terms.html
```

### New: if Pro is NOT on sale when this goes out (buying closed first)

```
A crash, an update or a cleanup can wipe a whole day of work. Tab Lifeboat keeps a copy of your tabs on your computer, all the time, so you can bring them back in one click. No account to make, no cap on how many tabs you keep, and it never takes over your new tab page.

• Save every window, pinned tab and tab group in one click. Nothing gets closed.
• Automatic snapshots every 5 minutes of every window, pinned tab and group, kept on your computer. A window with 2 or more pages is also saved the moment you close it, and the last 10 closed windows are kept. Private windows are never saved.
• One click brings everything back, with group names, colours and collapsed state. On Chrome 156 or newer, sets of more than 15 tabs reopen asleep, so the browser doesn't freeze.
• After a crash, a restart or an update, the popup offers the tabs from before it, ready to bring back in one click.
• Restore points: a copy kept apart from the 5 minute snapshots when the browser starts, when your open tabs pass a limit you pick, or whenever you ask. Each one is sealed, and "Check them all now" shows any copy that was damaged. Free keeps 3; Pro keeps up to 30 and can add one every day.
• Find a tab inside everything you saved, by its title or address.
• Keep Tab Lifeboat open beside the page in Chrome's side panel.
• Someday: once a day, one tab you saved two weeks ago or more comes back to the popup, to open, mark done or leave for later.
• Send a group or saved set of tabs to a friend by WhatsApp, Telegram, X, email, text message, QR code or a copied link. Email and text message are offered for shorter links, and a QR code fits about 8 tabs. If your friend has Tab Lifeboat, Open all brings every tab back in the same group; without it, they see the list and can open each link. No account needed. The tabs travel inside the link; nothing is kept on our server. When you send by WhatsApp, Telegram, X, email or text message, that service gets the whole link, tabs included. Tracking and sign in codes are taken out of the addresses first, and private pages such as password resets are left out.
• Groups that open on a schedule, like your saved Work group at 9:00 on weekdays. A schedule can also save and close that window later in the day.
• Grouping rules: pages from the sites you pick always go into the group you pick, for example your work sites into the blue Work group.
• Focus timer (Pro): give a group 25 minutes. When time is up, it is saved first, then closed.
• 6 starter packs: ready made groups such as Job hunt, Learn to code and Plan a trip, added in one tap.
• Notes and tags on anything you save ("Client deck, due Friday · #work"), and search by name, note or #tag.
• Spaces: switch one window between Work, Study and Home in one click. Your open tabs are saved first. Free has 3 spaces, Pro up to 12.
• Snooze a tab until later, rest idle tabs to free memory, and group a window's tabs by site. Nothing closes without being saved.
• "What changed?" lists the pages you closed in the last hour, since this morning or since yesterday, with one click reopen. It compares with the copies Tab Lifeboat kept, so on Free it may not reach as far back.
• Move in from OneTab, Session Buddy, Toby, a bookmarks file or a list of links, with a preview before anything is added.
• Export to Markdown, CSV, a list of links, or a bookmarks file that other browsers can import.
• Keyboard shortcut: Alt+Shift+Y saves all tabs. You can also pick keys to save this window, or to save and close it, at chrome://extensions/shortcuts.
• Deleted sessions wait 7 days in Recently deleted. A single tab taken out of a saved session can be undone for 8 seconds.
• Download one backup file that holds every session. Restoring it twice never makes doubles. A reminder comes when your last backup file is 7 days old or more.
• Invite a friend: they get 7 extra days of Pro (one invite per browser).
• In 13 languages: English, Română, Español, Deutsch, Français, Português, हिन्दी, 日本語, Русский, Bahasa Indonesia, Italiano, Türkçe and Polski.

Privacy: your tabs stay on your computer unless you send a link yourself. No account, no ads. Anonymous usage counts are off until you say yes, and never include your tabs, addresses or titles. Feedback is sent only when you press Send. Policy: https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html

Free for ever, with no daily limit: saving, restoring, imports, the backup file, the last 3 automatic snapshots plus windows saved as you close them, sending up to 20 tabs in one link, and 1 schedule.

Pro adds a longer snapshot history (90 days, one copy a day for older days), a backup file saved to Downloads by itself every day (your own sessions, restore points and the newest 3 snapshots; if it grows too big for one file, settings says so and Download backup file still works), the focus timer, up to 20 schedules and up to 100 tabs per link. Every install starts with a free Pro trial for 14 days. Pro is not on sale yet: when the trial ends, Pro features pause, and nothing is deleted because of it: snapshots made during the trial are kept for their full 90 days (one copy a day for older days), and restore points made during it stay. If Pro goes on sale, the price will be shown before it opens. Terms: https://kalpalabs.dpdns.org/tab-lifeboat/terms.html

Moving from another tab saver? Step by step guides: https://kalpalabs.dpdns.org/tab-lifeboat/switch-onetab.html and https://kalpalabs.dpdns.org/tab-lifeboat/switch-session-buddy.html
```

### New: if buying stays open in India (₹149 / ₹599 / ₹1,299 on the site, checked live 31 Dec; buying from abroad shows "not on sale yet")

This text can go out only together with a privacy policy that describes the India payments. Today's policy still says "Pro isn't on sale yet" (Pro purchase row, Payments, Who we share with), so text B waits for that policy update. Third check, 31 Dec: friend reward removed (this build refuses every reward), trial copies, asleep, restore point check, Recently deleted, daily file size and sharing apps corrected in A and B.

```
A crash, an update or a cleanup can wipe a whole day of work. Tab Lifeboat keeps a copy of your tabs on your computer, all the time, so you can bring them back in one click. No account to make, no cap on how many tabs you keep, and it never takes over your new tab page.

• Save every window, pinned tab and tab group in one click. Nothing gets closed.
• Automatic snapshots every 5 minutes of every window, pinned tab and group, kept on your computer. A window with 2 or more pages is also saved the moment you close it, and the last 10 closed windows are kept. Private windows are never saved.
• One click brings everything back, with group names, colours and collapsed state. On Chrome 156 or newer, sets of more than 15 tabs reopen asleep, so the browser doesn't freeze.
• After a crash, a restart or an update, the popup offers the tabs from before it, ready to bring back in one click.
• Restore points: a copy kept apart from the 5 minute snapshots when the browser starts, when your open tabs pass a limit you pick, or whenever you ask. Each one is sealed, and "Check them all now" shows any copy that was damaged. Free keeps 3; Pro keeps up to 30 and can add one every day.
• Find a tab inside everything you saved, by its title or address.
• Keep Tab Lifeboat open beside the page in Chrome's side panel.
• Someday: once a day, one tab you saved two weeks ago or more comes back to the popup, to open, mark done or leave for later.
• Send a group or saved set of tabs to a friend by WhatsApp, Telegram, X, email, text message, QR code or a copied link. Email and text message are offered for shorter links, and a QR code fits about 8 tabs. If your friend has Tab Lifeboat, Open all brings every tab back in the same group; without it, they see the list and can open each link. No account needed. The tabs travel inside the link; nothing is kept on our server. When you send by WhatsApp, Telegram, X, email or text message, that service gets the whole link, tabs included. Tracking and sign in codes are taken out of the addresses first, and private pages such as password resets are left out.
• Groups that open on a schedule, like your saved Work group at 9:00 on weekdays. A schedule can also save and close that window later in the day.
• Grouping rules: pages from the sites you pick always go into the group you pick, for example your work sites into the blue Work group.
• Focus timer (Pro): give a group 25 minutes. When time is up, it is saved first, then closed.
• 6 starter packs: ready made groups such as Job hunt, Learn to code and Plan a trip, added in one tap.
• Notes and tags on anything you save ("Client deck, due Friday · #work"), and search by name, note or #tag.
• Spaces: switch one window between Work, Study and Home in one click. Your open tabs are saved first. Free has 3 spaces, Pro up to 12.
• Snooze a tab until later, rest idle tabs to free memory, and group a window's tabs by site. Nothing closes without being saved.
• "What changed?" lists the pages you closed in the last hour, since this morning or since yesterday, with one click reopen. It compares with the copies Tab Lifeboat kept, so on Free it may not reach as far back.
• Move in from OneTab, Session Buddy, Toby, a bookmarks file or a list of links, with a preview before anything is added.
• Export to Markdown, CSV, a list of links, or a bookmarks file that other browsers can import.
• Keyboard shortcut: Alt+Shift+Y saves all tabs. You can also pick keys to save this window, or to save and close it, at chrome://extensions/shortcuts.
• Deleted sessions wait 7 days in Recently deleted. A single tab taken out of a saved session can be undone for 8 seconds.
• Download one backup file that holds every session. Restoring it twice never makes doubles. A reminder comes when your last backup file is 7 days old or more.
• Invite a friend: they get 7 extra days of Pro (one invite per browser).
• In 13 languages: English, Română, Español, Deutsch, Français, Português, हिन्दी, 日本語, Русский, Bahasa Indonesia, Italiano, Türkçe and Polski.

Privacy: your tabs stay on your computer unless you send a link yourself. No account, no ads. Anonymous usage counts are off until you say yes, and never include your tabs, addresses or titles. Feedback is sent only when you press Send. Policy: https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html

Free for ever, with no daily limit: saving, restoring, imports, the backup file, the last 3 automatic snapshots plus windows saved as you close them, sending up to 20 tabs in one link, and 1 schedule.

Pro adds a longer snapshot history (90 days, one copy a day for older days), a backup file saved to Downloads by itself every day (your own sessions, restore points and the newest 3 snapshots; if it grows too big for one file, settings says so and Download backup file still works), the focus timer, up to 20 schedules and up to 100 tabs per link. Every install starts with a free Pro trial for 14 days. When the trial ends, Pro features pause, and nothing is deleted because of it: snapshots made during the trial are kept for their full 90 days (one copy a day for older days), and restore points made during it stay. In India, Pro is sold on the Kalpa Labs website: ₹149 for 30 days, ₹599 for a year or ₹1,299 for life, each one payment with no subscription. Buying from other countries opens later, and its price will be shown first. After paying, type the payment ID from your receipt into Tab Lifeboat's settings (Already paid?) to turn Pro on. Terms: https://kalpalabs.dpdns.org/tab-lifeboat/terms.html

Moving from another tab saver? Step by step guides: https://kalpalabs.dpdns.org/tab-lifeboat/switch-onetab.html and https://kalpalabs.dpdns.org/tab-lifeboat/switch-session-buddy.html
```

**With answer B, three other texts must change too, or Chrome sees a mismatch:**
- The privacy policy's "Payments" section and its "Pro purchase and licence" row both say "Pro isn't on sale yet". These change with a site deploy.
- The extension's own Pro card says "Checkout opens in the next update", while the site sells. Its "Already paid?" box works, so a buyer can still turn Pro on.

Both new texts:
- keep every promise of the live text, except its two false lines ("no servers, no analytics" and the github.io links);
- add the features that already work: restore points, the restart offer, Find a tab, the side panel and Someday;
- correct what the full listing had wrong:
  - "New in 2.7";
  - the share channels and their limits;
  - closed windows (2 or more pages, the last 10);
  - only Alt+Shift+Y has a key;
  - "group by site", not "sort";
  - "30 days of Pro", not "a free month";
  - the trial pausing Pro features.
- Google Drive is left out, because it can't be switched on in this build.
- Length: 5170 and 5415 characters (the limit is 16,000).

Line by line against the code: `/mnt/project-files/tab-lifeboat/store-2.8.1-candidate/features-vs-promises.md`.

### Headline options (promo tile and posts)

1. Never lose your tabs again.
2. Your tabs, saved every few minutes, on your own computer.
3. One click saves every tab and group. Your tabs stay on your computer unless you share them.

## Privacy tab: tick these boxes

| Box | Tick | Why, in one line |
|---|---|---|
| Personally identifiable information | yes | An email address, only if the person types one on the feedback or goodbye page and presses Send. |
| Web history | yes | Tab titles and addresses: kept on the computer, and sent inside a share link when the person presses Share. |
| User activity | yes | Anonymous feature counts (PostHog EU), only after the person says yes. |
| Location | yes | PostHog works out the country from the connection's IP address when counts or feedback arrive (`lib/telemetry.ts` doesn't turn PostHog's GeoIP off), and the policy says so. |
| Financial and payment information | yes | "Already paid?" sends the payment ID to our server once, then once a day (`lib/apppay.ts` restore and recheck). The Firefox build already declares it. |
| Personal communications | yes | The message a person writes on the feedback or goodbye page, sent when they press Send. The Firefox build already declares it. |
| Authentication information | no | The store build has no licence key (`WXT_LICENCE_PUBLIC_KEY` is empty), and the Drive sign-in is off. Tick it if either is switched on. |
| Health, website content | no | Nothing of either kind is read or sent. |
| Privacy policy URL | `https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html` | It is github.io today. |
| The three "not sold / not unrelated / not for credit" | keep ticked | Still true. |

Permissions: the 2.8.1 manifest is the same as 2.8.0's except the version number (compared key by key on 31 Dec). Users get no new warning and the extension is not switched off.

## Sending it

After Akhil's yes, and once the coordinator's and the second reviewer's checks of this exact build are clean:
1. Merge the release branch.
2. Run "Tab Lifeboat store release" on `main` in `publish` mode. It:
   - runs every test and the update test from the live 2.8.0;
   - prints the content hash of the built package, which must match the one in the coordinator's message;
   - sends the package for review.
3. Akhil pastes the chosen description and sets the Privacy tab boxes in the Developer Dashboard. The API only sends the zip.
4. When Google approves it, read the public page and check the following:
   - the version reads 2.8.1;
   - "no analytics" is gone;
   - the links are on kalpalabs.dpdns.org;
   - the Privacy section lists the new boxes.
