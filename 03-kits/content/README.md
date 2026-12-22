# Study chapters (b3 exam kits)

Full exam chapters, one file per syllabus section: `<kit>/<name>.en.md` (English, written and source-checked) and
`<name>.te.md` (Telugu, written by a free model in the `kit-content` workflow, then checked for meaning).

Front matter: `units:` = the official syllabus items the chapter covers, word for word from `engine/exams/<kit>.yaml`;
`also_for:` = the same chapter used by other kits; `partial_for:` = kits whose unit it covers only in part.
`research/coverage/audit_coverage.py` reads these to grade every syllabus unit READY / PART / THIN / MISSING.

Every fact: two independent sources in `research/<topic>/sources-*.md`, then the free-model pass
(`research/factcheck/claims/<unit>.jsonl`, workflow `kit-factcheck`). Drafts are not sold or published until Akhil says yes.
