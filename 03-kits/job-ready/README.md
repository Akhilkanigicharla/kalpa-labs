# Job-Ready Kit (A140)

Paste a job post, fill your profile once, get: a fit score out of 100 with the reason, a CV with the job's skills first, a cover letter, 20 interview questions with tips, and a 4-week plan for the gaps. English or Telugu (`--lang te`; CV and letter stay in English, as Indian employers read them).

```
python3 jobready.py --job post.txt --profile me.json --lang te --out my-kit
```

- Method: ai-job-search (MIT, © 2026 Mads Lorentzen), `00-hq/vendor/ai-job-search/job-application-assistant/04-job-evaluation.md`: skills 30 %, experience 25 %, soft skills 15 %, career match 30 %; location pass/fail; 75 / 60 / 45 / 30 thresholds.
- Rule-based, no network, no AI call. The user pastes the post (no scraping). Nothing is saved unless `--out` is given; Kalpa keeps no CV (DPDP).
- Samples in `samples/` are made up. Tests: `python3 test_jobready.py`.
- `--out` also writes `job-ready-kit.xlsx`: open it in Google Sheets (Drive > upload > open with Sheets). Tabs: Fit, CV, Letter, Questions (type your answers), Plan (Done? dropdown). Text from the job post is stored as plain text, never as a formula.
- Samples: 6 posts. `job-support`, `job-tester`, `job-sales` came from a free model (K262) and keep its odd characters (non-breaking hyphens and spaces, markdown bold) on purpose: the parser now turns them into plain ones, reads "0-2 years" as open to freshers, and counts the languages a student speaks as skills.
- Open: Telugu lines read by a native speaker (C107). K264 labels used (నా సమాధానం, పూర్తయిందా?); "Step" kept as చేయాల్సిన పని (the suggested దశ reads as "stage").

## Open the kit on a phone (Google Sheets)
Button names can differ a little between phone versions.
1. Open the Google Drive app. / Google Drive యాప్ తెరవండి.
2. Tap +, then Upload, and pick `job-ready-kit.xlsx`. / + నొక్కి, Upload ఎంచుకుని `job-ready-kit.xlsx` ఫైల్ ఎంచుకోండి.
3. Tap the file's three dots, then Open with, then Google Sheets. / ఫైల్ పక్కన మూడు చుక్కలు నొక్కి, Open with, తర్వాత Google Sheets ఎంచుకోండి.
4. Questions tab: type in the "My answer" column. / Questions ట్యాబ్‌లో "నా సమాధానం" కాలమ్‌లో మీ సమాధానం రాయండి.
5. Plan tab: in "Done?" pick Yes or No each week. / Plan ట్యాబ్‌లో "పూర్తయిందా?" దగ్గర ప్రతి వారం Yes లేదా No ఎంచుకోండి.

Your CV goes only to your own Drive; Kalpa never sees it. / మీ CV మీ సొంత Driveలో మాత్రమే ఉంటుంది; Kalpa దాన్ని చూడదు.
