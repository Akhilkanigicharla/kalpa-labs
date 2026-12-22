# UX check: SearchMyAIChats (vault page, side panel, page button) · 22 Dec 2026

Against `00-hq/design/UX-PATTERNS.md` (20 patterns) and the launch-exposure-20 standard (19 Dec 2026). Checked in code and by
`tests/e2e/vault.e2e.mjs`, which runs the built extension in real Chrome on GitHub's runner (`.github/workflows/chat-vault.yml`):
consent, save from a ChatGPT-shaped page, search, open, Markdown export, delete + Undo, sample chats, every screen at 1280 px and 390 px
in light and dark, no sideways scroll and 44 px targets at 390 px, fonts loaded, no page errors or CSP violations, no network requests.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Star an answer: the star fills at once, rolled back with a message if the save fails. |
| 2 | Skeleton loaders | ✅ Grey blocks while the vault and side panel load; plain blocks under reduced motion. |
| 3 | Command palette | 🟡 Ctrl+K or / jumps to the one search box, which also takes filters ("from claude last week"). No separate action list. |
| 4 | Persistent navigation | ✅ Side nav on desktop, bottom bar under 760 px, same on every screen. |
| 5 | Loading and empty states | ✅ Empty vault says how to save and offers Import or 6 sample chats; "No matches. Try fewer words, or remove a filter." |
| 6 | Autosave | ✅ Chat title renames on blur, prompt drafts save as you type, settings save on change. |
| 7 | Debouncing | ✅ Search waits 250 ms (vault) / 200 ms (side panel); snippet search is debounced. |
| 8 | Throttling | ✅ Page Save button and Pro restore can't fire twice; side panel Save is disabled while saving. |
| 9 | Smart form validation | ✅ Backup passphrase needs 10+ characters with the reason shown; payment ID format checked with a plain message. |
| 10 | Bulk actions | ✅ Chats list: select many → move, export (Pro), delete with count and Undo. |
| 11 | Reusable data table | 🟡 One chat list component (stacks on phone); no sortable columns, sorted by last saved. |
| 12 | Advanced filtering | ✅ Site, time, "with code", starred, "i asked" read from the search text and shown as removable chips. |
| 13 | Keyboard shortcuts | ✅ Ctrl+K, /, ?, Esc in the vault; Alt+Shift+S saves on the AI page; listed on "?". |
| 14 | Tier-based UI indicators | ✅ Pro features carry a "Pro" label and say what Pro adds; free saving, search, stars and single exports are never limited. |
| 15 | Onboarding data capture | ✅ One screen: what it reads in plain words, one unticked consent box, Start or try sample chats. No account, no email. |
| 16 | Referral pages | ➖ Not until the product is live. |
| 17 | Custom 404 | ✅ Unknown screen goes to search; a missing chat shows "This chat isn't in your vault" with a way back. |
| 18 | Mobile-optimised layout | ✅ 390 px light + dark checked in the e2e (no sideways scroll, 44 px targets, 16 px inputs). |
| 19 | Destructive action protection | ✅ Delete moves to trash with Undo for 10 s; "Delete my whole vault" needs DELETE typed; trash kept 30 days. |
| 20 | Graceful error recovery | ✅ Every failing action says what happened and that nothing was lost; the page Save says "Your chat on this page is untouched". |

## Launch-exposure 20 (what applies to an extension that stores nothing on a server)
- Privacy (1), data minimisation (7), deletion (20): the extension sends nothing anywhere; Settings › Privacy reads the real permissions from the manifest; export and delete-all are in Settings. A store privacy policy page is still to write before upload.
- Terms / refund (2, 3): the site's existing terms and refund pages cover Kalpa app payments; Pro is off sale until Akhil's go.
- Cookies (4, 5): none used.
- Consent (6): one unticked box on the welcome screen; nothing is read from any AI page before it is ticked (e2e checks this).
- Third-party code (8): fflate, idb, MiniSearch (all MIT), Fontsource fonts (OFL). No analytics, no remote code; CSP allows only the licence-check host.
- Dark patterns, hidden fees, fake reviews, unsupported claims (9-12): no timers, no nagging, prices shown in full; no reviews or numbers claimed.
- Alt text, contrast, keyboard (13-15): icons are aria-hidden with text labels; Kalpa tokens; skip link, visible gold focus ring, Esc closes.
- Business details (16): support email only, no street address.
- Kids (17), unsubscribe (18): no accounts, no marketing mail.
- Licences (19): fonts OFL via Fontsource; icon drawn in-house (`tools/icons.py`).
