# Kalpa rules for frontend-design (Apache-2.0, Anthropic; unmodified copy, see SOURCE.txt)

Use it for its process, not for a new look. Kalpa's own rules win where they differ (CLAUDE.md rule 6).
- **No new palettes or fonts.** Its "choose typefaces deliberately" and "4-6 named hex values" steps happen inside the Kalpavruksha system (`00-hq/design/tokens.css`, `DESIGN-SYSTEM.md`): pick from the tokens and the world's own `--lN` colour, never outside them.
- **Use these parts in full:** ground the design in the subject, the two-pass plan then review against the brief, its list of AI-generated tells (check every Kalpa page against it), "spend your boldness in one place", and the writing guidance (plain verbs, sentence case, the button and its toast use the same word, errors say what went wrong and how to fix it).
- **No terracotta accent near #D97757** and no Anthropic-style cream page: the skill itself names them as tells, and Kalpa pages must not look like Claude's own UI.
- After a pass: the 390 px tap sweep in light + dark, the 20 UX patterns, the 20 SEO checks, `polishcheck.mjs` and `eng_check.py` (rules 5 and 6). Nothing goes live without rule 9.
- Never paste a customer's or Akhil's private data into a design brief or a screenshot it reviews.
