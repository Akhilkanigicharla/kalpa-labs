# Kalpa rules for logo-design (MIT · github.com/kaankiziltug/logo-design-skill, commit 9e92d67)

Use it for Kalpa's own marks (worlds, micro-apps, Tab Lifeboat, exam kits) and, only with a written brief and permission, for a BotBhai customer's glow-up (A199).
- **Akhil picks.** Stop at the skill's concept checkpoint and show him the concept sheet; never build the full kit or swap a live logo without his yes (CLAUDE.md rule 0).
- **Kalpa colours and fonts.** Kalpa marks use `00-hq/design/tokens.css` (Kalpavruksha leaf, bark, fruit-gold and the world's `--lN`); no new palettes (rule 6). Telugu or Hindi wordmarks use an OFL font already in `00-hq/design/fonts/`, never an unlicensed one.
- **The 1,432 library logos are other companies' trademarks.** They are git-ignored; fetch them with `bash 00-hq/tools/logo_library.sh` only to study construction and to run the look-alike (shelf) test. Never copy, trace, ship or commit them. Every new mark must pass the shelf test against its own industry before Akhil sees it.
- **Free and in the cloud.** PNG/ICO export uses Chromium or rsvg-convert in GitHub Actions or this cloud workspace, never on Akhil's PC (rule 2). No paid image generation.
- **Checks before a mark ships:** 16 px favicon test, one-colour and reversed versions, light + dark, and the 390 px tap sweep on the page that shows it. Favicon and app-icon sets replace the old files in the same paths so SEO row 21 (favicon on every public page) keeps passing.
- Nothing goes public until Akhil says "go" (rule 9). Trademark search in India (IP India public search) before a new product name or mark is used for selling; that search and any filing are Akhil's.
