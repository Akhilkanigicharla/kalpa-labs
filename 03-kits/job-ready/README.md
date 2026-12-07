# Job-Ready Kit (A140)

Paste a job post, fill your profile once, get: a fit score out of 100 with the reason, a CV with the job's skills first, a cover letter, 20 interview questions with tips, and a 4-week plan for the gaps. English or Telugu (`--lang te`; CV and letter stay in English, as Indian employers read them).

```
python3 jobready.py --job post.txt --profile me.json --lang te --out my-kit
```

- Method: ai-job-search (MIT, © 2026 Mads Lorentzen), `00-hq/vendor/ai-job-search/job-application-assistant/04-job-evaluation.md`: skills 30 %, experience 25 %, soft skills 15 %, career match 30 %; location pass/fail; 75 / 60 / 45 / 30 thresholds.
- Rule-based, no network, no AI call. The user pastes the post (no scraping). Nothing is saved unless `--out` is given; Kalpa keeps no CV (DPDP).
- Samples in `samples/` are made up. Tests: `python3 test_jobready.py`.
- `--out` also writes `job-ready-kit.xlsx`: open it in Google Sheets (Drive > upload > open with Sheets). Tabs: Fit, CV, Letter, Questions (type your answers), Plan (Done? dropdown). Text from the job post is stored as plain text, never as a formula.
- Open: Telugu lines read by a native speaker (C107); 3 more sample posts (K262); new sheet labels + phone steps (K264). Question bank reviewed by K261 (7 Dec).
