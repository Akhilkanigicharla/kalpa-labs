# gstack trial (A127, 8 Dec 2026)

Source: `00-hq/vendor/gstack` (MIT, Garry Tan, upstream commit in `UPSTREAM_COMMIT`; vendored unmodified earlier, 6 skills: office-hours, review, qa, cso, plan-ceo-review, retro). Licence read from the vendored `LICENSE` file today. GitHub page could not be fetched in this run (repo not attached), so stars/latest release: unverified.

Test build: Kalpa QR v1 (A448, `08-microapps/qr/`), which had already passed Superpowers code review, ponytail-review, eng_check (21/0), tap sweep, axe and SEO.

## `/review` after the build: 2 real bugs Superpowers missed
gstack's checklist has two habits our Superpowers/Ponytail reviews don't: a **"sideways sweep"** (when one error path does X, check every sibling path does X too) and an explicit **race-condition pass** on async callbacks.

| # | Severity | Finding | Fix |
|---|---|---|---|
| 1 | should | Text that passes the form check but is too big for a QR code showed the error **and kept the previous code on screen**, still downloadable. A shop owner could print the old code. The bad-input path hid the result; its sibling (overflow) did not. | Hide `#out` on overflow too. New browser test (fails before, passes after). |
| 2 | should | PNG download link is made asynchronously (`toBlob`). Tapping "Make" twice fast could let the older callback set the link last, and its blob URL leaked after the clear. | Generation counter: only the newest callback sets the link. |
| 3 | nit | Wi-Fi name is trimmed; a network whose name really ends in a space would not join. Rare; left as is. | none |
| 4 | nit | Wi-Fi name limit is 32 characters; the real limit is 32 **bytes**, so a long Telugu name could pass our check. | none (phones reject it anyway) |

## `/office-hours` before the next build: Kalpa QR v1.1 (dynamic codes, waits C125)
Superpowers `brainstorming` asks what to build; office-hours first asks whether anyone needs it. Its six questions, answered from what the repo knows today:
1. **Demand reality:** no customer has asked us for a QR code yet. Unknown.
2. **Status quo:** every UPI shop already gets a free printed UPI QR standee from its bank/PhonePe/Paytm (common knowledge, not checked today: unverified). So the **UPI** code is our weakest type; **menu link + Wi-Fi** codes have no free never-expiring default.
3. **Desperate specificity:** the person is a café/salon owner whose printed "dynamic" menu code died after a free trial.
4. **Narrowest wedge:** never-expiring menu/Wi-Fi table card, made in Telugu, printable. v1 already does this; v1.1 (editable links) needs a server and only matters once someone asks to change a printed link.
5. **Observation:** watch 3 BotBhai salon owners make a table card before building v1.1.
6. **Future-fit:** static codes can't break, which is the whole pitch; dynamic codes reintroduce the failure we sell against, so v1.1 should be "your link, on your own domain", never our short-link lock-in.

This is information for Akhil, not a product change (CLAUDE.md rule 0).

## Verdict
- **Keep** `review` (its checklist + sideways sweep + race pass) as a second pass after Superpowers `requesting-code-review`, and `office-hours` Q1–Q6 before `writing-plans` for any **new product** (not for fixes).
- **Keep for reference only:** `cso` (overlaps our 113 engineering checks + agent-skills `security-and-hardening`), `qa` (overlaps the 390 px tap sweep).
- **Drop:** `plan-ceo-review`, `retro` (our CEO queue, EGM reviews and daily logs already cover them). gstack's install/telemetry scripts are not used.
