# UX check: Kalpa Thali (02-jobcard/apps/thali) · 8 Dec 2026 (A449)

Against `00-hq/design/UX-PATTERNS.md`. ✅ done · ➖ not relevant (why) · ❌ missing (roadmap id).
Proof run 8 Dec: `npm test` (22 pass), `python3 02-jobcard/apps/thali/test/tap_sweep.py` → PASS at 390 px light + dark on 9 screens + 404, `python3 00-hq/tools/eng_check.py thali` 23 pass 0 fail. Private, not live (rule 9).

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Entries, weights and deletes update at once from local state; no server round trip. |
| 2 | Skeleton loaders | ➖ Everything is local and instant; the only wait (AI) shows "Asking AI…" and keeps the screen usable. |
| 3 | Command palette | ➖ Phone app with 4 tabs; the food search box plays that role. |
| 4 | Persistent navigation | ✅ Bottom tab bar (Today, Log, Progress, Settings) in thumb reach; current tab marked with aria-current. |
| 5 | Loading and empty states | ✅ Empty day explains the first step; empty meals say "Nothing logged yet"; no-match search offers "Your own food". |
| 6 | Autosave | ✅ Saved on the phone after every change; warns if the browser is not saving (private mode). |
| 7 | Debouncing | ✅ Food search waits 120 ms after typing. |
| 8 | Throttling | ➖ No scroll or drag work; AI calls are user-tapped and rate-limited on the server. |
| 9 | Smart form validation | ✅ Setup shows each wrong field in plain words; custom food and weight check ranges. |
| 10 | Bulk actions | ✅ "Add all" adds every item read from one spoken meal. |
| 11 | Reusable data table | ➖ Lists are short (one day); the same entry row is reused everywhere. |
| 12 | Advanced filtering | ✅ Vegetarian-only and fasting (vrat) food filters in Settings. |
| 13 | Keyboard shortcuts | ➖ Phone-first; Enter submits forms. |
| 14 | Tier-based UI indicators | ✅ Pro features labelled "Pro feature"; plan and trial days shown in Settings; GLP-1 diary locked card when free. |
| 15 | Onboarding data capture | ✅ Four questions → target with BMI (Asian range) and safety notes before the first log. |
| 16 | Referral pages | ❌ After launch → A334. |
| 17 | Custom 404 | ✅ `404.html`. |
| 18 | Mobile-optimised layout | ✅ Tap sweep PASS at 390 px, light + dark, Telugu and Hindi screens included. |
| 19 | Destructive action protection | ✅ Delete-all needs a confirm and sits next to "Save a copy"; deleting one food has Undo. |
| 20 | Graceful error recovery | ✅ AI, voice, photo, storage and offline failures all keep the app working with a plain message. |
