# Exam kits engine (A159)

Akhil's pick (6 Nov 2026, C62): **Andhra + Telangana state exams, teachers, banks and central government**. One engine builds every kit from a data file, so a new exam is just a new `exams/<id>.json`.

| Family | Kits built (27) | Added in A161 (3 Dec) |
|---|---|---|
| State PSC · Telangana | `tgpsc-group-1`, `tgpsc-group-2`, `tgpsc-group-3`, `tgpsc-group-4` | — |
| State PSC · Andhra Pradesh | `appsc-group-1`, `appsc-group-2` | — |
| Police | `tslprb-constable` (Telangana) | `ap-police-constable` |
| Teachers | `ctet`, `tg-tet`, `ap-tet` | `ts-dsc-sgt`, `ts-dsc-sa`, `ap-dsc-sgt`, `ap-dsc-sa` (School Assistant = your subject) |
| Banks | `ibps-po`, `sbi-po`, `ibps-clerk` | `ibps-rrb-po`, `ibps-rrb-clerk` |
| Central Government | `ssc-cgl`, `ssc-chsl`, `ssc-mts`, `ssc-gd`, `rrb-ntpc`, `rrb-group-d`, `upsc-cse` | — |

**What each kit has (Akhil's list):** tracker (Syllabus sheet), reminders (spaced revisions; Telegram/WhatsApp alerts come in A163), status/progress (Start sheet), exam dates and alerts (Dates sheet), best material and YouTube videos (the link column per topic, filled in A160).

**Final Stretch (A365):** when the next `Exam…` row for a kit in `dates.json` (or an `exam_date` in its JSON) is 0–90 days from the build date, the kit gets a "Final Stretch" sheet: day-by-day plan to exam day (topics ranked live by marks × weakness, so Not started and low-confidence topics come first), 1-3-7 day revision, mock schedule with score / accuracy / time / mistake-topic rows, exam-week + exam-day checklist, English + Telugu labels. GATE 2027 Kit/Pro use the same sheet with GATE's subject weights and the official exam-hall rules.

**Run:** `python3 03-kits/exam-kits/build.py` → `03-kits/products/` (git-ignored, never committed). **Test:** `python3 03-kits/exam-kits/test_build.py` (LibreOffice recalculation, pinned date).

**Rules:** syllabi are checked against the official site plus 2 more sources (listed in each file and on the kit's Sources sheet). Dates are typed from the official notice, never guessed. We link to videos and official PDFs; we never re-host coaching material. The kits are "not affiliated with the exam body". Telugu labels reviewed and fixed (C64, 6 Nov).

## Exam alerts (A163)
`alerts.py` reminds 7, 3 and 1 days before each date in `dates.json` (official page + checked date per row; a bad row stops the run). Telegram first: users opt in by joining the exam channel, so no numbers are stored. `python3 alerts.py` = dry run; `--test` = one sample to Akhil's private chat only; `--channel` needs `EXAM_ALERTS_GO=1` (Akhil's "go"). Daily in `.github/workflows/exam-alerts.yml`. Tests: `python3 -m pytest -q test_alerts.py`. WhatsApp opt-in templates come after the channel proves demand.
