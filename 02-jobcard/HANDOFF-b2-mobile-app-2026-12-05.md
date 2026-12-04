# World b2 (mobile app) handoff, 5 Dec 2026: JobCard and the 3 app prototypes

Read this first in a new chat. Akhil (5 Dec, on mobile): "I want to build a new thing which I can sell."

## 1. What b2 is (00-hq/VISION.md)
**Mobile app (worldwide):** Claude finds the best app idea people will pay for, worldwide (India included), then builds it, deploys it, promotes it and gets customers. **Akhil picks the idea.** Never pick, swap or narrow a product without his yes (CLAUDE.md rule 0).

## 2. JobCard: PARKED (Akhil, 6 Nov 2026)
- **What it was:** voice note → job card + GST invoice PDF + 6-month service reminder for AC/appliance technicians, in Telugu, Hindi and English.
- **Why parked:** Claude picked it on 12 Oct without asking, and Akhil dropped it. The code stays for reference only; there are no tasks for it (A92, C33, C34, C44 are parked).
- **Built, tested, reusable:**
  - GST invoice maths and bilingual invoice PDF: `lib/invoice.mjs`
  - voice-note parser: `lib/parse.mjs`
  - WhatsApp bot function: `bot/functions/jobcard.js`
  - Expo app scaffold with offline voice and a SQLite outbox: `src/`
  - "My customers" PWA: `web/`
  - Supabase schema with RLS: `supabase/`
- **The plan that was:** `PLAN.md`. Free / ₹149 / ₹299 a month, compared against myBillBook, Vyapar, FieldWeb and Zoho.

## 3. The 3 apps Akhil chose (C80, 7 Nov): private prototypes, NOT live
Ideas from `research/a152-app-ideas.md` §4. All three are offline PWAs, 390 px first, light and dark, and pass the Kalpa standard (`python3 00-hq/tools/eng_check.py b2 --md` showed 0 FAIL on 21 Nov).

| App | Folder | What it does | Tests | What's left before "go" |
|---|---|---|---|---|
| **Kalpa Jyotish** | `apps/jyotish/` | Birth star (rasi, nakshatra, pada), naming syllable in Telugu, Hindi and English, 239 own names with meaning and number, up to 92 good days (tithi, nakshatra, weekday). Disclaimer: "Traditional guidance". | 26 pass | **A257:** deeper market research (AstroSage, Astrotalk, Kundli, baby-name apps, Telugu-first apps), find the gap, then pricing |
| **Kalpa Photo Studio** | `apps/photo-studio/` | Passport and visa photos on the phone. Photos never leave the device: the CSP blocks every outside request. | 15 pass | Akhil's look; a country-size check against official rules |
| **Kalpa Bhasha Kids** | `apps/bhasha-kids/` | Telugu and Hindi practice for NRI kids aged 4–10, with "Say it" speech practice | 19 pass | **C94:** test "Say it" on a real Android phone (A331 crash risk); a **native speaker must check the words** |

- **Run any of them:** `cd 02-jobcard/apps/<app> && npm test && python3 -m http.server 8080`, then open it at 390 px.
- **After Akhil's "go" for each app:** A334 (uptime, error alerts, pen-test scan, accessibility and tap sweep on the live URL).

## 4. "A new thing to sell": how to start (A152)
- **A152 [ ]:** a fresh worldwide app idea search. Cover where people actually pay (top-grossing categories, subscription niches, unmet demand), with **10 candidates scored on demand, willingness to pay, competition, build effort and promotion path.** Use data with sources only, cross-checked 3 times (Akhil's rule). Include ideas from his reels.
- The earlier search is in `research/a152-app-ideas.md`; extend it, don't repeat it.
- **Show Akhil the scored table, and he picks.** Then build with the full standard: the 153 checks, the 20 UX patterns, the 20 SEO checks, the 390 px tap test in light and dark, and simple enough for a layman.

## 5. Akhil's open b2 items
- **C94:** Bhasha Kids "Say it" test on Android (5 min).
- **C93:** backup secrets for BotBhai/JobCard (10 min, laptop).
- **C16:** Play Console ($25, one time) is needed only if an app goes to the Play Store. A PWA needs no store.

## 6. Rules
- Free tiers only.
- Nothing live without his "go".
- No passwords or keys in chat.
- Commit as `Akhilkanigicharla <84580207+Akhilkanigicharla@users.noreply.github.com>`.
- **Lanes:** check `00-hq/TEAM.md` and claim before building.
