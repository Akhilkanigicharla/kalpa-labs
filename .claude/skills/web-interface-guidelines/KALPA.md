# Kalpa rules for web-interface-guidelines (MIT, credit: Vercel Labs, github.com/vercel-labs/web-interface-guidelines)

This skill is a second pair of eyes on top of Kalpa's own checks; it never replaces them. Where a rule in `references/command.md` differs, the Kalpa rule wins:
- **Touch targets:** Kalpa needs 44 px (CLAUDE.md rule 5, DESIGN-SYSTEM.md rule 1), larger than the guide's 24 px minimum.
- **Look:** colours, fonts, radii and motion come only from `00-hq/design/tokens.css` and DESIGN-SYSTEM.md (rule 6). Ignore any styling advice that adds a palette or a font.
- **Punctuation:** "…" and curly quotes are fine in UI strings, but no em dashes in sentences (`vibecheck.mjs`).
- **Zoom:** never disable pinch zoom (`user-scalable=no` or `maximum-scale=1`), as the guide's anti-pattern list says. No Kalpa HTML page set it when this skill was added (19 Dec 2026); keep it that way.
- **Numbers and dates:** `Intl.NumberFormat("en-IN")` for rupees (lakh/crore grouping) and show times in IST while storing UTC (CLAUDE.md style).
- After a review: run the 390 px tap sweep (light + dark), the 20 UX patterns, the 20 SEO checks, `eng_check.py`, `polishcheck.mjs` and `vibecheck.mjs` before anything is ticked or shipped.
