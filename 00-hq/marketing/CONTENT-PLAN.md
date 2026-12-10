# Content + SEO plan per world (11 Dec 2026)

Who uses this: **Sutra** (SEO page drafts) and **Kavi** (social posts) in `00-hq/agents/recurring.json`, and Akhil when he
approves. Each world lists target search words, the evidence behind them, and the first pages to write, in order. Sutra takes the
first row whose status is `todo`, drafts it, and the draft waits in `00-hq/knowledge/` for Akhil (rule 9: nothing goes live
without his "go"). Every page must still pass `python3 00-hq/site/tests/test_seo.py` and claim only what is built.

**Honest about demand.** Absolute search volumes are not available for free from this cloud (Google autocomplete and Keyword
Planner need access we don't have). Evidence below is one of: **T** = Google Trends, relative 0–100 (via Firecrawl, 10 Dec);
**S** = rival pages already rank for it (a search on 10 Dec); **A** = a counted audience (applicants, users); **R** = repo
target words from that world's `design/seo-check.md`. Once Search Console is set up (C66, laptop, 10 min) the real queries
replace these guesses; Ganaka's weekly scorecard then reports clicks per page.

## b3 Exam kits (first priority: the biggest counted audience)
Evidence: TGPSC Group 2 5,51,943 applicants; APPSC Group 2 4,83,525; AP Mega DSC 5,77,675 applications; TG TET 3–15 Jan 2027 (A, see `gtm/`).

| # | Page (English + Telugu) | Target words | Evidence | Status |
|---|---|---|---|---|
| 1 | TG TET January 2027: 20-day revision plan + countdown | "TG TET 2027 syllabus", "TS TET preparation plan", "టెట్ సిలబస్" | A (2,37,754 last cycle) + S | todo |
| 2 | TGPSC Group 2 study plan with a free tracker | "TGPSC Group 2 syllabus", "Group 2 study plan Telugu" | A (5,51,943) + S | todo |
| 3 | APPSC Group 2 syllabus checklist (tick-off) | "APPSC Group 2 syllabus pdf", "APPSC Group 2 preparation" | A (4,83,525) + S | todo |
| 4 | AP DSC: what to revise first | "AP DSC syllabus", "AP DSC preparation in Telugu" | A (5,77,675) | todo |
| 5 | How to remember what you read (exam memory method, native language + English) | "how to remember what I study", "చదివింది గుర్తుండాలంటే" | R (kits method) | todo |
Rules: syllabus lines only from the official notification (rule: exam kits need the latest official syllabus, checked against
expert sources). Link every date to the official site. Never promise ranks or selection.

## b1 BotBhai
| # | Page | Target words | Evidence | Status |
|---|---|---|---|---|
| 1 | Salon booking assistant that replies in Telugu and English | "salon booking app Hyderabad", "salon appointment chatbot" | S (Zylu, Salonist, MioSalon rank) | todo |
| 2 | Missed calls are lost customers: what a salon can do (with the free pilot) | "missed call customers salon", "salon no show reduce" | R | todo |
| 3 | Gym enquiries after 9 PM: an answering assistant for Hyderabad gyms (January rush) | "gym management software Hyderabad", "gym enquiry follow up" | S | todo |
| 4 | Telugu chatbot for small businesses | "Telugu chatbot", "Telugu WhatsApp assistant" (say web chat until WhatsApp is live) | R | todo |
Rules: no WhatsApp claim until a number is live; pilot is free; prices only from `01-botbhai/PLAN.md` §2.

## b8 Kalpa QR (strongest measured search signal)
| # | Page | Target words | Evidence | Status |
|---|---|---|---|---|
| 1 | Do QR codes expire? Static vs dynamic, in plain words | "do qr codes expire", "qr code expired" | T (real but small) + S + 37 Reddit threads | todo |
| 2 | Free UPI QR code that never expires | "upi qr code generator" | T India 7 vs 85 for "qr code generator" + S | todo |
| 3 | Static QR code generator, free, no sign-up | "static qr code generator" (India rising +60%), "qr code generator without sign up" | T + S | todo |
| 4 | My printed QR code stopped working: what happened and how to fix it | "qr code stopped working", "qr code not working" | S + Reddit (238-comment r/smallbusiness thread) | todo |
| 5 | Wi-Fi QR code for your shop | "wifi qr code generator" | T India 3 | todo |
Rules: never name a rival as a scam; say what their own help pages say, with the link.

## b4 Tab Lifeboat (store listing first, then site)
| # | Page | Target words | Evidence | Status |
|---|---|---|---|---|
| 1 | Chrome store listing rewrite (title + first 2 lines) | "save chrome tabs", "restore tabs after crash", "tab backup extension" | R + S (OneTab 2M, Session Buddy 1M rank for these) | todo |
| 2 | Switch from OneTab (import page already built: `switch-onetab.html`) | "onetab alternative" | S | todo |
| 3 | Chrome closed all my tabs: how to get them back | "chrome lost all tabs", "restore previous session chrome" | S | todo |
Rules: English only; fix the listing vs privacy-form mismatch first (see `gtm/README.md`).

## b6 AI FinOps + guardrails
| # | Page | Target words | Evidence | Status |
|---|---|---|---|---|
| 1 | What does an LLM cost per customer? A worked example in rupees | "LLM cost per customer India", "OpenAI bill in rupees" | R | todo |
| 2 | DPDP Act for AI startups: the dates that matter (May 2027) | "DPDP rules AI startups", "DPDP compliance checklist" | S + official PIB dates | todo |
| 3 | AI cost audit: what we check (sample X-ray) | "AI cost audit India", "reduce OpenAI costs" | R | todo |
Rules: never "certified"; DPDP dates only from PIB / official text.

## b5 Telugu Deals
| # | Page | Target words | Evidence | Status |
|---|---|---|---|---|
| 1 | Income tax calculator 2026-27, new vs old regime (Telugu + English) | "income tax calculator 2026-27", "ఆదాయపు పన్ను కాలిక్యులేటర్" | R | todo |
| 2 | Salary in hand calculator | "salary in hand calculator" | R | todo |
Rules: `#ad` on line one of every deal (ASCI). Channel quality over volume (a 146,542-member Telugu deals channel exists).

## Social (Kavi, existing daily recipes) for launch week
- Instagram + WhatsApp status line, English + Tenglish: b1 Mon–Sat (rotate gyms, salons, real estate).
- Telegram (own channel) daily item for b3: countdown, today's topic, official date changes.
- Build-in-public post for HQ once a week (Saturday), facts only.
