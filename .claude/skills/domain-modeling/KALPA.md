# Kalpa rules for domain-modeling (MIT, Matt Pocock; unmodified copy, see SOURCE.txt)

Kalpa already has the 15 project docs (`00-hq/PROJECT-DOCS.md`). This skill writes into them instead of starting a second set:
- **ADRs go to `00-hq/DECISIONS.md`**: one table row (date, who, decision, why) and, only when the skill's three tests all pass (hard to reverse, surprising, a real trade-off), a longer note in `00-hq/research/adr-NNNN-<slug>.md` using its ADR-FORMAT.md. Do not create `docs/adr/` at the repo root (CLAUDE.md rule 7: nothing new at the root).
- **The glossary is `00-hq/GLOSSARY.md`** for company-wide words (world, Depth item, standing go, review gate…) and `<world>/docs/GLOSSARY.md` for one world's words (salon, slot, kit, tracker…). Create each only when the first word is settled, using GLOSSARY-FORMAT.md. No `GLOSSARY.md` at the repo root.
- Decisions are Akhil's (CLAUDE.md rule 0): the skill sharpens words and asks; a decision row names who decided and quotes Akhil's own words when it is his.
- Plain English for Akhil (root CLAUDE.md Style): every glossary entry is one short plain sentence a beginner understands.
