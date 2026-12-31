# UX check: Tab Lifeboat (popup, options page, store site) · 9 Nov 2026

Against `00-hq/design/UX-PATTERNS.md`. The free-model draft K051 was rejected by Vigil, so Claude audited the code row by row.
Tests (all PASS): `npm test` (34), `npm run test:screens` (real built extension, light + dark, 390 px + 1280 px, now 44 px buttons, plus new popup checks), `npm run test:e2e`, `npm run test:store`, `tsc`, tap sweep on the store site (index, privacy, terms, 404) at 390 px light + dark, `test_seo.py` on the site. CI: the site workflow now runs the tap sweep before publishing.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Save shows "Saved N tabs" on the button; fixed 9 Nov: Restore says "Opened N tabs" or "Could not open" in the popup too. |
| 2 | Skeleton loaders | ✅ Fixed 9 Nov: "Loading…" row in the popup and options lists until data arrives (local storage answers in milliseconds, so a row is enough). |
| 3 | Command palette | ➖ A small popup with one main action; the options page has two search boxes instead. |
| 4 | Persistent navigation | ✅ Popup → "Backups and settings" opens options; options sections in one scrolling page. |
| 5 | Loading and empty states | ✅ "Nothing saved yet.", "No session matches.", "No saved tab matches." |
| 6 | Autosave | ✅ The product itself: snapshots every 5 minutes; pasted import text is kept if an import fails (fixed 9 Nov). |
| 7 | Debouncing | ✅ Saved-tab search waits 200 ms; fixed 9 Nov: import preview waits 250 ms after a paste (popup + options). |
| 8 | Throttling | ✅ Save button disabled while saving; Import stays off until the preview is valid. |
| 9 | Smart form validation | ✅ Import preview tells how many tabs/groups and what was skipped before importing; 14 Nov (A213): Session Buddy CSV and title/URL lists import too, and a CSV without a URL column is refused with a plain reason; backup files over 50 MB refused with a reason. |
| 10 | Bulk actions | ✅ Cleanup closes all duplicates / unused tabs in one step (Pro), after saving them first. |
| 11 | Reusable data table | ➖ Session lists are short cards; a table would not fit a 360 px popup. |
| 12 | Advanced filtering | ✅ Search by session name; search across every saved tab; "where did this tab go" timeline. |
| 13 | Keyboard shortcuts | ➖ Not yet: Chrome's own shortcut page can bind the toolbar button. Later idea, not needed for launch. |
| 14 | Tier-based UI indicators | ✅ Free / Pro badge, limits shown ("free keeps N snapshots"), Pro tools hidden on Free. |
| 15 | Onboarding data capture | ➖ No account, no sign-up: works the moment it is installed (privacy promise). |
| 16 | Referral pages | ➖ Not in v1. |
| 17 | Custom 404 | ✅ Store site has a branded 404 (A191). |
| 18 | Mobile-optimised layout | ✅ Store site passes the 390 px tap sweep (fixed 9 Nov: header logo link 32 → 44 px). Popup/options: no sideways scroll at 390 px; buttons raised from 36 px to 44 px (fixed 9 Nov). |
| 19 | Destructive action protection | ✅ Delete moves a session to "Recently deleted" for 7 days with a 10 s Undo bar (A231; no confirm box to click through); "Delete forever" asks first; cleanup saves "Before cleanup" first so it can be undone. |
| 20 | Graceful error recovery | ✅ Fixed 9 Nov: if the background is busy or asleep, popup and options show "Tab Lifeboat is busy. Try again." instead of failing silently; import and restore errors are shown in words. |

No ❌ left.

## 2.0 to 2.2 (triple check, 12 Dec 2026)
New: price cards, locked + checked Drive backups, tidy tools (snooze, group by site, rest), side panel, spaces, sync, restored-tab setting, What changed?. Checked in a real browser by `tests/e2e/v2.e2e.mjs`, all 6 languages by `i18n.e2e.mjs`, WCAG 2.1 AA by `a11y.e2e.mjs` (all in CI).

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Every tool answers in words at once ("Grouped 7 tabs into 2 groups", "Switched to Work. The 2 tabs you had are saved in Study"). |
| 2 | Skeleton loaders | ✅ Unchanged lists; What changed? fills in under a second from local snapshots. |
| 5 | Loading and empty states | ✅ "Nothing snoozed.", "No snapshot from that time yet…", "Nothing closed since…"; an empty Spaces section shows the name box with "e.g. Work" and the Save as space button (the one next action). |
| 6 | Autosave | ✅ Switching spaces saves the window first; auto-archive saves before it closes anything. |
| 8 | Throttling | ✅ Space buttons, snooze menu, Group and Rest are disabled while they run; the background refuses a second space switch until the first ends. |
| 9 | Smart validation | ✅ Space names: empty, duplicate (any case) and the Free/Pro limit refused with a plain reason. |
| 13 | Keyboard shortcuts | ✅ Enter in the space name box saves; quick switch keeps Enter / arrows. |
| 14 | Tier indicators | ✅ Pro list on the price cards names sync, auto-archive and "Up to 12 spaces (Free has 3)"; the archive setting says "(Pro: …)"; a Free user hitting the 4th space is told their spaces stay. |
| 19 | Destructive protection | ✅ Nothing closes unsaved: spaces and archive save first; switching keeps tabs it can't save open (fixed 12 Dec). The 5 settings-page confirmations still use the browser's own box; fixed 12 Dec: they are now in the person's language. |
| 20 | Error recovery | ✅ Drive, sync and lock errors are named; sync without Google sign-in says so instead of failing. |
| 18 | Layout | ✅ Popup at 390 px light + dark in `screens.e2e`; no sideways scroll. |
| 3, 4, 10, 11, 12, 15, 16, 17 | — | Unchanged from the table above. |

## 2.3 (17 Dec 2026): notes and tags, welcome page, tap feedback
| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ "Note saved." at once; the list redraws with the note and tags. |
| 5 | Loading and empty states | ✅ Tag chips appear only when a tag exists; the welcome page says "First copy saved just now" or when it will be. |
| 6 | Autosave | ✅ The welcome page takes the first snapshot itself. |
| 8 | Throttling | ✅ Save note is disabled while saving. |
| 9 | Smart validation | ✅ 500-character note with a live count; tags cleaned (no #, no duplicates in any case, at most 8 of 30 characters). |
| 12 | Advanced filtering | ✅ Search by name, note or #tag; tag chips filter the list and show their count; a second tap clears. |
| 13 | Keyboard | ✅ Esc closes the note form; Enter in the tags box saves. |
| 15 | Onboarding | ✅ Welcome page on a fresh install only: what already works, 3 optional steps (pin, import, backup), the 14-day Pro trial, the privacy promise. No sign-up. |
| 18 | Layout | ✅ No sideways scroll at 390 px (welcome page checked in `v2.e2e.mjs`); 44 px buttons and fields, 16 px inputs. |
| 19 | Destructive protection | ✅ Saving empty fields removes the note and tags, and says so; nothing else changes. |
| 20 | Error recovery | ✅ If saving fails, the form stays open with the text ("Your text is still here."). |
| — | Tap feedback | ✅ Kalpa tap ripple (00-hq/design/tap.js) on every button of the popup, settings, feedback and welcome pages. |
## 2.4 (17 Dec 2026) · rival cross-check
Rival check (research/v24-rivals-2026-12-17.md): gaps closed here are export to a browser bookmarks file, a save-and-close shortcut,
a problem-first store listing with 5 screenshots (notes and tags added), and a no-account / no-cap / no new-tab takeover line.
Left for later: live cross-device sync beyond Drive backup, Firefox store listing, Tabs Outliner / Tab Session Manager import (formats not verified).

## 2.7 additions (22 Dec 2026): share panel, friend's preview page, invite card, schedules, focus timer, starter packs, welcome demo
| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Share panel says "Making the link…" then the tab count; Open all / Save for later say what happened. |
| 2 | Skeleton loaders | ✅ Share preview list shows "Loading…" (aria-busy); the site share page has a skeleton. |
| 5 | Loading and empty states | ✅ "No schedules yet."; empty or broken links get a plain reason and what to do. |
| 8 | Prevent double submit | ✅ Schedule save, invite, rewards, Open all, Save for later and pack buttons disable while working. |
| 10 | Smart form validation | ✅ Invite code forgives spaces, dashes and lower case; schedule form says which field is missing. |
| 13 | Destructive-action protection | ✅ Removing a schedule asks first and keeps the saved session; nothing from a shared link opens without a tap. |
| 16 | Mobile-optimised layout | ✅ Every new button 44 px; share buttons wrap; the site pages work at 390 px (tap sweep in CI). |
| 20 | Graceful error recovery | ✅ Copy falls back to showing the link; a link too big for a QR code says so; server unreachable keeps the code and says try again. |
| — | Other rows | Same as the page they live on (popup / options / welcome); no new patterns needed. |

## 2.8 additions (23 Dec 2026): restore points, locked backup file, Someday card
| # | Pattern | Status |
|---|---|---|
| 5 | Loading and empty states | ✅ "No restore points yet. The first is kept when the browser next starts or when your tabs pass the limit." |
| 8 | Prevent double submit | ✅ Keep now, Check all, Download locked file and Open disable while working; one restore point is taken at a time. |
| 10 | Smart form validation | ✅ Number and time inputs with min/max; the background says which setting is wrong; passphrase: length, match and "written down" checks before locking. |
| 13 | Destructive-action protection | ✅ Nothing is deleted by these features: "Done with it" only hides a page from the card; extra restore points over the limit go, starred ones never. |
| 16 | Mobile-optimised layout | ✅ New buttons use the 44 px button styles; the restore point line wraps in the 380 px popup (checked in `v28.e2e.mjs`). |
| 19 | Trust signals | ✅ "Checked" next to the last restore point; a damaged copy says "Needs a look" instead of hiding. |
| 20 | Graceful error recovery | ✅ Wrong passphrase, busy background, no web pages open: each gets one plain sentence and nothing changes. |
| — | Other rows | Same as the popup and options page they live on. Light + dark and 12 languages: CI (`screens.e2e.mjs`, `i18n.e2e.mjs`); not run in this session. |
