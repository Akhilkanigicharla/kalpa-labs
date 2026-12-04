# Tab Lifeboat (b4) handoff, 4 Dec 2026

Read this first in a new chat. No passwords or keys are written here.

## 1. What it is and where it stands
- **What it does:** a Chrome extension (MV3) that saves and restores tabs, windows and tab groups, takes auto-snapshots, imports, and backs up. It is **free**; a Pro plan is planned for later.
- **Live on the Chrome Web Store:** item id `kkdmhgljkdoclnifiegbiaklgjmnbfcc`. Live version 0.2.x, about **300+ installs** (from Akhil's store screenshot, late Nov).
- **Developer account:** business Gmail `aakhiil51458@gmail.com`. Akhil logs in himself, on a laptop only.
- **Code:** `04-extensions/src/` (WXT + TypeScript, version **0.3.0** in package.json). Plans and gap map: `PLAN.md`, `DEPTH.md`, `BUSINESS.md`. Store assets: `store/`. Site: `site/`.
- **Commands** (run in `04-extensions/src`):
  - `npm test` (vitest), `npm run test:e2e`, `test:screens` (390 px + 1280 px, light + dark), `test:store`
  - `npm run lint`, `npm run compile`
  - `npm run zip` makes the store zip in `.output/`

## 2. Built and done
- **v0.2 (live):** save / rename / search, restore with group names and colours, OneTab and Session Buddy import, 5-minute auto-snapshots (Free keeps 3), backup file plus restore. Also built: the Pro features (90-day history, daily backup file, duplicate/stale cleanup with undo, tab timeline) and an honest upgrade nudge. Pro features stay locked until a licence exists.
- **A355, real-user feedback, no server:**
  - "Tell us what you need →" opens a Google Form.
  - Uninstall opens a "Why did you leave?" form.
  - A rating ask after 3 restores (asks at most twice, snoozes 30 days).
  - `lib/feedback.ts` has `FEEDBACK_FORM_URL` and `UNINSTALL_FORM_URL` **empty** until Akhil makes the forms (C99). Only Google Forms links are accepted.
- **A356 + A357, v0.3 free features and hardening:**
  - stale-snapshot warning; restore skips tabs already open;
  - popup search across all saved tabs;
  - save this window or picked tabs, with a name; right-click menu plus the **Alt+Shift+Y** shortcut;
  - edit a saved session;
  - importers for Pocket, Toby, bookmarks HTML and Edge;
  - Markdown / plain-text export;
  - restore-UI banner;
  - updatedAt conflict check, explicit CSP, 100 MB gunzip cap.
- **Research (27 Nov, "research thrice"):** `research/pain-mining-…`, `willingness-to-pay-…`, `feature-ideas-…`, `verification-…`, `pro-plan-2026-11-27.md`, `v03-hardening-…`.
  - **Rule:** save, restore, import and export stay free forever.
  - **Pro price idea:** $2.99/mo (₹149), $19/yr (₹999), $24 lifetime (₹1,499). Expect about 1% to convert, so grow installs first.

## 3. Waiting on Akhil (laptop tasks, nothing on mobile)
- **C103 (he said "go" on 28 Nov):** upload the zip. **Now 0.7.0** (4 Dec, 22:30: 7 interface languages, 11 review fixes, translated goodbye page, Romanian privacy policy; see log). Earlier 0.5.0 (4 Dec, 14:40): 14-day Pro trial, launch prices with "Choose" buttons (records interest; checkout opens next update), in-extension feedback page, opt-in anonymous usage insights to PostHog EU (dashboard https://eu.posthog.com/project/309944/dashboard/1178647), uninstall reason page on the site. Store form: tick User activity, Location, Personally identifiable information (see `store/listing.md`). Next week: payment provider (C54) → licence check (A53) → checkout buttons. Before that, 0.4.0 (4 Dec rebuild after competitor teardown, `research/competitor-teardown-2026-12-04.md`): new popup, tab lists with site icons, Save & close, Open here, Star, Copy links. Adds the `favicon` permission (no install warning with `tabs`); add its justification from `store/listing.md` and upload the new store screenshots. Web Store dashboard → Tab Lifeboat → Package → Upload new package. Then, under Privacy practices, add the contextMenus justification, and Submit.
  - The old zip in `/tmp` was lost with the old session. Rebuild it with `npm ci && npm run zip` in `04-extensions/src`, check that the version is 0.3.0, then send Akhil the zip.
- **C102 (important):** protect `aakhiil51458@gmail.com` with a passkey or security key.
- **C99:** make the 2 feedback Google Forms exactly as `docs/feedback-forms.md` says, and send the forms.gle links. Claude then puts them in `lib/feedback.ts` and ships the next version.
- **C75:** the store shows the personal email as the publisher. Set a publisher name in the dashboard.
- **C76:** paste the new listing texts from `store/listing.md` and post the launch drafts when ready.
- **C77:** create the Google sign-in (OAuth) client for the Pro Drive backup. It is free; never paste the key in chat.
- **C98:** choose the route for extension #2 (table in `research/extension-2-review-mining.md`).
- **C54 → A53:** the payment provider for Pro, then the signed-licence check (A53 is blocked until then).
- **C35:** approve the privacy/terms pages and the store images.

## 4. Open build items (agent queue)
- **A234 [~]:** Pro hourly backup to the user's own Google Drive (appdata scope, no server). Needs C77.
- **A90:** the Depth item. Every DEPTH.md row built, tests green, Firefox build run-tested (A111).
- **A232:** move the site to a host with real security headers (needs Akhil's yes).
- **A299:** launch kit for the 22 free launch sites (copy only; submitting needs his logins).
- **A106–A113:** pick and build extensions #2–#5, the store kit for each, a promotion engine and a listen-and-improve loop.
- **A61:** public smoke tests include the Tab Lifeboat site.

## 5. Rules
- Real customers: test like a user, with the 390 px tap sweep in light and dark.
- The full Kalpa standard (153 checks) applies: `python3 00-hq/tools/eng_check.py b4 --md` must show 0 FAIL.
- Store policy: minimum permissions, no remote code, honest data-use answers.
- Feedback is opt-in only, with nothing collected automatically and no server of ours.
- Nothing is published without Akhil's "go" for that specific release.
- Commit as `Akhilkanigicharla <84580207+Akhilkanigicharla@users.noreply.github.com>`.

## 6. Next steps, in order
1. Rebuild the 0.3.0 zip and send it to Akhil for C103.
2. When he sends the form links (C99), wire them in and bump to 0.3.1.
3. Read store reviews and the uninstall answers weekly (A113) and turn them into a fix list.
