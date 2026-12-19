# UX check: PinVeil (08-microapps/pinveil) · 19 Dec 2026 (v0.1)

Against `00-hq/design/UX-PATTERNS.md`. ✅ done · ➖ not relevant (why) · ❌ missing (next step).
Proof: `npm test` (22 pass: core maths + every mode in jsdom), `test:browser` (390 px Chromium, light + dark, full set + unlock in all three modes, runs in `.github/workflows/pinveil.yml`), `eng_check.py pinveil` 0 FAIL, `test_seo.py` PASS, `polishcheck.mjs` 8/8.

| # | Pattern | Status |
|---|---|---|
| 1 | Optimistic UI | ✅ Dots fill on the same frame as the tap; the whole pad pulses the same way for every key. |
| 2 | Skeleton loaders | ➖ Nothing loads from a network (CSP `connect-src 'none'`). |
| 3 | Command palette | ➖ One keypad, three modes. |
| 4 | Persistent navigation | ✅ Mode switch always above the pad; steps "1. Pick / 2. Unlock" show where you are. |
| 5 | Loading and empty states | ✅ "Saving your test PIN…", "Checking…", camera panel says "nothing yet"; phone view says "Waiting for the keypad…". |
| 6 | Autosave | ➖ On purpose nothing typed is saved; only the theme is remembered. |
| 7 | Debouncing | ➖ No typing-driven work. |
| 8 | Throttling | ➖ No scroll/drag handlers. |
| 9 | Smart form validation | ✅ Only ASCII digits, 4-8 long; wrong PIN says how many tries are left. |
| 10 | Bulk actions | ➖ Single entry. |
| 11 | Reusable data table | ✅ One comparison table, scrolls sideways inside its card on phones. |
| 12 | Advanced filtering | ➖ No lists. |
| 13 | Keyboard shortcuts | ✅ Digits, Backspace, Escape on a physical keyboard (off in Phone Veil, where the screen shows no labels). |
| 14 | Tier-based UI indicators | ✅ Free / Starter / Pro cards say what each adds; no payment yet. |
| 15 | Onboarding data capture | ➖ No account; the demo is the first screen. |
| 16 | Referral pages | ➖ Not live yet. |
| 17 | Custom 404 | ✅ `404.html` with a 48 px button home. |
| 18 | Mobile-optimised layout | ✅ 390 px light + dark, no sideways scroll, every control ≥ 44 px (browser test). |
| 19 | Destructive action protection | ✅ "Clear" only clears the entry; "Pick a new test PIN" is a separate ghost button. |
| 20 | Graceful error recovery | ✅ No speech engine → tells you to use Phone Veil; no BroadcastChannel → tells you to use Earphones; old browser without secure hashing → plain message. |
