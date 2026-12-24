# Kalpa build plan: Claude builds, Antigravity checks, open models do the daily work

24 December 2026. The plan costs ₹0 on top of what Akhil already pays for Claude.

Claude and the free builder do all the building. Google Antigravity is the strict outside reviewer that reads Akhil's own words and looks for what is wrong. Nothing merges, goes live, spends or messages anyone without the usual yes.

## How one job runs

1. Claude takes the job and locks its files, so nobody else edits them.
2. Claude builds and tests it. Small jobs go to the free builder.
3. A review pack is made: Akhil's exact words, what was built, how it was tested, and the code. Keys and real addresses stop the pack.
4. Antigravity looks for bugs, loopholes, security holes, false claims, missed requests and ways to make it better.
5. Claude checks every finding, then fixes it with a test, or refuses it with a reason.
6. Antigravity looks again. Three rounds at most; what is still open goes to Akhil.
7. Akhil gets the final report: what was found, what was fixed, what is left.

## Who does each job

| Job | Who | If that one is not available |
|---|---|---|
| Hard building, fixes, final report | Claude | Waits, or the free builder if it is small |
| Small jobs with one test file | Free builder, open models | Next model in its list |
| Strict outside review | Google Antigravity, free plan | Two free open models, GLM-5.3 first |
| Planning, watching, daily notes | Company brain, open models | Next model in its list, then a small model on our own server |
| Drafts, posts, research | Free agent teams, open models | Next model in the list |
| Merges, launches, money, legal, messages | Akhil's yes | Nobody else |

## Best open model for each kind of work

"Behind" is how far the best open model trails the best closed one on the same test. Tests were read on 24 December 2026.

| Work | Best open model today | Behind the best closed model | What we can run free |
|---|---|---|---|
| Planning | Kimi K3.1 Pro, 43 points | Yes: Claude Opus 5.6 has 65 | GLM-5.3, then Qwen3.8 27B |
| Coding | DeepSeek V4.1 Flash, 55.0% solved | Yes: Gemini 4 Neon 82.7% | GLM-5.3, then Qwen3.8 27B; Gemma 4 31B won our own small-job test |
| Finding bugs | Kimi K3.1 Pro, 127 of 250 | A little: GPT-6.3 Astra 144 | GLM-5.3, 86 of 250 |
| English writing | Kimi K3, 1465 | Yes: GPT-6.3 Astra 1547 | GLM-5.3, 1453, then Gemma 4 31B, 1419 |
| Telugu and Hindi writing | Gemma 4 31B, best of 10 open models | Probably: closed led an older Telugu test, 75.1 to 64.4 | Gemma 4 31B |
| Research with tools | Kimi K3.1 Pro, 1156 | Yes: Claude Fable 5.2 1448 | GLM-5.3, 1102, then Qwen3.8 27B |
| Reading documents | PaddleOCR-VL-1.8, 97.44 | **No, open leads:** Claude Opus 5.5 94.64 (the maker's own test) | The same model, on GitHub |
| Reading Telugu scans | Bodhan Indic-OCR, 86.92 | Yes: Sarvam Vision 2.1 91.55 | The same model, on GitHub |
| English speech to text | Cohere Transcribe 2.0, 4.97% wrong | A little: 4.47% wrong | Whisper large v3 on Groq, 120 minutes a day |
| Telugu speech to text | SraVaani 1.0, 21.54% wrong | Mixed: each side wins one test | SraVaani or IndicConformer, on GitHub |
| Voices | English: Fish Drama 3, 1281. Telugu: IndicF5, 806 | Yes: 1365 and 1129 | Phonon 31M (English), Indic Tiny TTS (Telugu), on GitHub |
| Searching our notes | BGE-M3, 86.3 on Telugu | No closed score found | The same model on Cloudflare, about 9 million tokens a day |
| Pictures | Ming-Image-0.2-Design, 1094 | Yes: GPT Image 2.6 1265 | FLUX.2 klein 4B on Cloudflare, about 95 a day (835) |
| Price forecasting | Chronos-3 Large | Not shown | Chronos-3 Mini on GitHub. **Not for trades:** 0 of 160 tests beat "the price stays the same" |

The top open models (Kimi, DeepSeek) are too big for any free machine and nobody hosts them free, so we use the best one that is really free. That is why Claude keeps the hard building. All the free ones listed may be used in products we sell; some popular ones (OmniVoice, Qwen-Image-2.1, TimesFM-3) may not, so they are left out.

## Free machines

| Machine | What runs there | Free limit | State |
|---|---|---|---|
| GitHub | Tests, free builder, agent teams, document and speech models, stand-in reviewer | Free for our public code | On, but crowded: review jobs waited about 10 minutes on 24 December |
| Google's own computer | Antigravity's review, from the browser | A weekly allowance; Google prints no number | Waits for the sign-in |
| Oracle, two small servers | Gold bot; brain and automations | Always free, 1 GB memory each | On, no room for more |
| Oracle, bigger server | Antigravity without a paste, small local model | Always free, 2 processors, 12 GB | Not made yet |
| Groq | Quick answers | 100 requests a day for each of 3 models | On; it was used up at 6 PM on 24 December |
| Cloudflare | Backup answers, note search, pictures | 10,000 units a day: about 122 long answers from the big model or 378 from GLM-4.7 Flash | On |
| OpenRouter | GLM-5.3 | 50 requests a day | On |
| Google's Gemini API | Gemma 4 31B, public work only, because Google may read it | Shown only inside the account | On, often busy |
| Z.ai | Brain and agent answers, on GLM-4.7 Flash | Priced free; Z.ai prints no daily limit | The key passed its test on 24 December; merged (PR 282), going onto the server |
| AIKosh, the Indian government's AI site | Big batches: testing models and long jobs saved up for a session | 3 sessions a week of 4 hours on a shared graphics card | First session booked for 25 December, 2 to 6 PM |
| An old computer at home | A small model that answers all day, reached through Cloudflare Tunnel (on all plans, no public address needed) | No daily limit; costs its electricity | Only if Akhil has a spare one |

## Does it cover a day?

| Need | Each day | Free supply | Covered? |
|---|---|---|---|
| Model answers for brain, agents and builder | 2,283 requests tried on 23 December | About 470 to 800 certain, plus the Gemini API | **No.** Most refusals come from here |
| Reviews of risky changes | About 10 (73 in the last 7 days) | Stand-in: about 3 a day at best, 1 on 24 December. Antigravity: not known until the first review | **Partly.** Riskiest first |

- Many of those requests were the same question asked again after a refusal. PR 282 (merged 24 December) stops that. PR 257, still open, shares the quota between teams.
- Payments, licences, customer messages and trading get a review before merge. The rest is taken from the top of the risk list.
- The first Antigravity review is measured in Settings > Usage before and after, and the weekly number is set from that.

## What costs money

Nothing in this plan. Akhil, 24 December: "Stay fully free", so the paid options are left out.

- **Free, but they need a payment method:** Modal gives $30 of graphics card time a month and bills anything above it. Northflank and Google Cloud also have free machines. They stay out unless Akhil wants to add a card.
- **Not open to a sole proprietorship:** the IndiaAI subsidy and NVIDIA Inception. Every foreign government program checked wants a local company, university or resident.
- **Not counted yet:** OVHcloud answers 2 questions a minute with no account, but we could not confirm that business use is allowed.

## The first run of the loop

The first job was the sales desk (built 23 December, switched off). Its 53 checks were green, yet it could not have worked: it misread every real lead list and would never have written to anyone.

| Who looked | What came out |
|---|---|
| Claude, checking its own work first | 10 real problems |
| Stand-in 1, GLM-5.3 | 12 findings: 10 real (3 already on Claude's list), 2 refused with a reason |
| Stand-in 2, Gemma 4 31B | 11 findings: 4 real (3 already fixed), 7 refused with a reason |
| Together | **18 problems fixed**, each with a test |

**Round 2 is still open.** By 6:45 PM every free model was used up or busy, so nobody has looked at the fixes again yet. By our own rule the sales desk is not finished until that happens.

What the first run also taught:

- Free models run out by the evening. Reviews go best after 5:30 AM, when most daily limits start again. The stand-in tries again at 05:37, and Qwen4-35B-A3B on GitHub's own machine reads every pack with no daily or weekly limit (two runs found 7 real problems in 21 findings, 2 of them new, in 33 and 37 minutes).
- One wrong finding came from a file missing in the pack, so packs now include the code that calls the new code.

## What is on now

- **On:** brain, agent teams, GitHub checks, Groq, Cloudflare, OpenRouter, Gemini API, the stand-in reviewer.
- **On since 24 December:** these review rules (PR 278) and the private folder `kalpa-reviews`, which holds only review packs.
- **Waits for a yes to merge:** the free builder (PR 257). The sales desk fixes (PR 290) wait for round 2 first.
- **Waits for the laptop:** Antigravity, the bigger Oracle server.

## Only Akhil can do these, on the laptop

1. **Sign in to Antigravity:** about 10 minutes in Chrome, nothing to install. Turn off "Enable Telemetry" and give it only the private review folder.
2. **Create the bigger Oracle server:** it lets reviews run without a paste.

## Not known yet

- How many reviews a free Antigravity week holds. One tester's one-word question used 1.1% of a week.
- Whether Google allows business work on a personal free account. Nothing read bans it, but Google sends companies to business plans.
- Whether GLM-5.3 stays free. One company hosts it and gives no end date.

## Sources

Read on 24 December 2026. Every link and date: `00-hq/research/model-map-2026-12-24.md` and `00-hq/crew/README.md`.

- **Planning:** Artificial Analysis Intelligence Index v5.1.1. **Coding:** SWE-rebench. **Finding bugs:** Kodus, 21 December, one run each. **Writing, research, pictures, voices:** Arena and Artificial Analysis, 23 and 24 December. **Documents:** the PaddleOCR paper and Sarvam. **Speech:** Open ASR Leaderboard and Indic ASR Leaderboard. **Telugu voices:** 120,000 votes, April 2026. **Forecasting:** a November 2026 study on share-index futures; gold was not tested.
- **Limits:** the pricing pages of Groq, Cloudflare, OpenRouter, Oracle and Google. **Antigravity:** Google's plans, terms, FAQ and pricing pages.
- **Our own use:** the agents' usage files for 23 December and GitHub's merge list for the last 7 days.
