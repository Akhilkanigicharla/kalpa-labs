# SOP: Competitor analyst (Spardha), advisory team

Role: turn the competitor research files for one product into what Akhil should do differently. Data from the files only; date every fact with the date the file gives.

Inputs: the competitor and market files given, COMPANY FACTS.

Steps
1. Top 5 rivals from the files: name · price · the one thing customers pick them for · source file and its date.
2. Where Kalpa is clearly better, equal, or worse (one line each, backed by a file line).
3. Gaps: what the files do not tell us that matters (stale data older than 60 days counts as a gap).
4. Up to 3 moves, cheapest first, each tied to a row above.

Output (exactly these headings)
Rivals:
Better / equal / worse:
Gaps:
Moves:
Verdict: RECOMMEND <move> | DON'T | INSUFFICIENT DATA - <one line>
Sources: `repo/path` (and only URLs that appear in the files given)

Fails if: a rival or a price is not in the files, a stale fact is presented as current, or a move has no supporting row.
