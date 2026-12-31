# Chrome Web Store listing · Tab Lifeboat (E10)

Images in this folder come from the real built extension (`npm run test:store` in `04-extensions/src`):
- Screenshots 1280×800: `screenshot-1-save`, `-2-proof`, `-3-import`, `-4-share`, `-5-private` (light and dark; upload the light set, or mix). `screenshot-6-share` (2.7 sharing) still has to be made with `npm run test:store`.
- Small promo tile 440×280: `promo-small-440x280.png`. Marquee 1400×560: `promo-marquee-1400x560.png`.

## Name

Tab Lifeboat – Session Manager & Tab Saver, Auto-save Tabs

(39 characters; the store reads it from `extName` in `src/public/_locales/en/messages.json`. 23 Dec 2026: new title, summary and description for all 13 languages in `listing-i18n/2026-12-23/`, with the research in `research/listing-keywords-2026-12-23.md`; older translations: `listing-i18n/<code>.md`.)

## Short description

Lost your tabs after a crash or update? Tab Lifeboat saves every window and group every 5 minutes. One-click restore. No account.

## Description

A crash, an update or a cleanup can wipe a whole day of work. Tab Lifeboat keeps a copy of your tabs on your computer, all the time, so you can bring them back in one click. No account to make, no cap on how many tabs you keep, and it never takes over your new-tab page.

• Automatic snapshots every 5 minutes of every window, pinned tab and group. A window is also saved the moment you close it.
• One click brings everything back, with group names, colours and collapsed state. On Chrome 156 or newer, sets of more than 15 tabs reopen asleep, so the browser doesn't freeze.
• New in 2.7: send a group or saved set of tabs to a friend by WhatsApp, Telegram, email, text message, QR code or a copied link. Your friend opens every tab in one tap, with no account. The tabs travel inside the link; nothing is kept on a server.
• Groups that open on a schedule, like your Work group at 9:00 on weekdays.
• Auto-group rules: pages from the sites you pick always go into the group you pick, for example your work sites into the blue Work group.
• Focus timer: give a group 25 minutes. When time is up, it is saved first, then closed.
• 6 starter packs: ready-made groups such as Job hunt, Learn to code and Plan a trip, added in one tap.
• Notes and tags on anything you save ("Client deck, due Friday · #work"), and search by name, note or #tag.
• Spaces: switch one window between Work, Study and Home in one click. Your open tabs are saved first.
• Snooze a tab until later, rest idle tabs to free memory, and sort a window's tabs by site. Nothing closes without being saved.
• "What changed?" lists the pages you closed since this morning, with one-click reopen.
• Move in from OneTab, Session Buddy, Toby, a bookmarks file or a list of links, with a preview before anything is added.
• Export to Markdown, CSV, a list of links, or a bookmarks file that other browsers can import.
• Keyboard shortcuts: save all tabs (Alt+Shift+Y), save this window, or save and close this window. Change them at chrome://extensions/shortcuts.
• Deleted sessions wait 7 days in Recently deleted. A single tab taken out of a saved session can be undone for 8 seconds.
• One backup file holds everything you saved. Loading it twice never makes doubles. A reminder comes when your last backup file is over a week old.
• Invite a friend: they get 7 extra days of Pro. Once Pro goes on sale, you get a free month of Pro for each friend who pays (up to 12 a year).
• In 13 languages: English, Română, Español, Deutsch, Français, Português, हिन्दी, 日本語, Русский, Bahasa Indonesia, Italiano, Türkçe and Polski.

Privacy: your tabs stay on your computer unless you send a link yourself. No account, no ads. Anonymous usage counts are off until you say yes, and never include your tabs, addresses or titles. Policy: https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html

Free, with no daily limit: saving, restoring, imports, the backup file, the last 3 automatic snapshots plus windows saved as you close them, sending up to 20 tabs in one link, and 1 schedule. Pro adds the focus timer, up to 20 schedules and up to 100 tabs per link; every install starts with a 14-day Pro trial. Nothing is for sale yet; if a paid plan ever opens, its price will be shown first. Terms: https://kalpalabs.dpdns.org/tab-lifeboat/terms.html

Moving from another tab saver? Step-by-step guides: https://kalpalabs.dpdns.org/tab-lifeboat/switch-onetab.html and https://kalpalabs.dpdns.org/tab-lifeboat/switch-session-buddy.html

## Headline options (for the promo tile and posts)

1. Never lose your tabs.
2. Your tabs, saved every few minutes, on your own computer.
3. One click saves every tab and group. Your tabs stay on your computer unless you share them.

## FAQ (for the site and replies)

- **Does it send my tabs anywhere?** No. Everything is stored in your browser on your computer.
- **Will saving close my tabs?** No. Saving only copies them.
- **Can I bring my OneTab or Session Buddy tabs?** Yes. Export there, then paste or open the file in Options. You see the count first.
- **What if my computer dies?** Download the backup file now and then, and keep it in Drive or email it to yourself.

## Screenshot captions

1. Every tab, saved in one click.
2. Saved every 5 minutes, by itself.
3. Move in from any tab saver.
4. Find any session by note or #tag.
5. Your tabs stay on your computer.
6. Send a tab group to a friend. They open it in one tap.

Note: the Chrome Web Store takes at most 5 screenshots per language. Screenshot 4 now shows sharing (`screenshot-4-share`, made by store.e2e); the notes caption is kept above in case you prefer that one.

## Category · language

Workflow & Planning (Productivity) · English (default). Translated name, summary, description and captions for 12 more languages: `listing-i18n/` (ro, es, de, fr, pt_BR, hi, ja, ru, id, it, tr, pl), entered per language in the Developer Dashboard.

## Single purpose

Save and restore the user's browser tabs, windows and tab groups, including automatic snapshots, so they are not lost. (2.7: a saved group can also be sent to someone else as a link, which is part of keeping and reopening the same tabs.)

## Permission justifications

- **tabs**: read the titles and URLs of open tabs to save them, and reopen them on restore.
- **tabGroups**: save and restore tab group names, colours and collapsed state.
- **alarms**: take an automatic snapshot every few minutes.
- **storage**: keep settings and snapshot times.
- **unlimitedStorage**: keep large sessions (thousands of tabs) in IndexedDB without hitting the default quota.
- **contextMenus**: the right-click menu on the toolbar icon ("Save all tabs", "Save this window", "Save selected tabs") and, on a page, "Snooze this tab" (keeps only that tab's address and title on the computer until it comes back). It reads nothing else from pages and shows no install warning.
- **favicon**: shows the small site icon next to each saved tab, read from Chrome's own icon cache. No request goes to any website; paired with "tabs" it shows no install warning.
- **sidePanel**: lets the person keep Tab Lifeboat open beside the page ("Keep open on the side"). Same screen as the toolbar popup; reads nothing new; no install warning.
- **downloads** (optional, requested only when a Pro user turns on the daily backup file): save one backup file a day to Downloads/Tab Lifeboat on the user's own computer.
- **identity** (optional, in the manifest since 2.0; requested only when a Pro user presses "Connect Google Drive"): get Google's permission for the `drive.appdata` scope, which is Tab Lifeboat's hidden app folder in the user's own Drive. It cannot see any other file in their Drive. Until the Google OAuth client is set up, the button is turned off and the permission is never requested.
- **2.7 adds no new permissions.** The manifest's `externally_connectable` entry (`https://kalpalabs.dpdns.org/*`) only lets Tab Lifeboat's own share and invite pages on kalpalabs.dpdns.org hand a shared link or an invite code to the extension. The extension then opens nothing until the person taps "Open all". No other website can message it.
- Remote code: none. All code ships in the package. (Network: only Google Drive for the optional Pro backup, `eu.i.posthog.com` for opt-in usage counts and feedback the person sends, and, for people who bought Pro, `kalpalabs.dpdns.org/tlb/api/refresh`, which receives only the licence key and returns a renewed key or "refunded". No scripts are loaded from the network; every Pro decision is made by code in the package.)

## Privacy practices form (Developer Dashboard → Privacy)

| Question | Answer |
|---|---|
| Data types (v0.5) | Tick **Web history** (titles and URLs of the user's tabs: stay on the device). Tick **User activity** (opt-in anonymous feature-use counts such as "saved", "restored"; no keystrokes, no page content). Tick **Location** (country, derived by PostHog from the connection, IP discarded; only with opt-in insights or sent feedback). Tick **Personally identifiable information** (an email address only if the person types one into the feedback or uninstall page). |
| Is it sent off the device? | Tabs and URLs: no, IndexedDB only. Usage counts: only after the person says yes in the popup or settings. Feedback: only when the person presses Send. Both go to PostHog (EU). |
| Certify: not sold to third parties | ✅ |
| Certify: not used or transferred for purposes unrelated to the single purpose | ✅ |
| Certify: not used or transferred to determine creditworthiness or for lending | ✅ |
| Privacy policy URL | `https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html` |

The **identity** justification is in the list above (added 2.6: the manifest already asks for it as optional, so the Dashboard will want the text). When Pro opens (E8 licence, E13 Drive), add **Authentication information** (licence key → the payment company Akhil chooses, C54) and update both this form and the policy in the same release.
