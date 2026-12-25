# Kalpa Labs handover, 25 Dec 2026 (1 PM IST, updated 1:45 PM)

Akhil, 25 Dec 12:37 PM: "See we are about to hit weekly limit ... so do all the pending works and enhance the brain to handel
company without you prepare for that". This page is for the company brain, the free teams and any session that starts with no memory
of today. When a Claude session comes back, Akhil says "read the 25 Dec handover".

It was read from the open pull requests, the `open-work` branch and each job's own notes. **The live list wins over this page**, since
it changes by the hour: `python3 00-hq/crew/open_work.py list`. The rules, standards and how to run each server are still in
[HANDOVER-23DEC.md](HANDOVER-23DEC.md), sections 2 and 3. No key, address, private figure or open security fault is written here.

**Who:** *builder* = the free builder (`autoship.yml`). *teams* = the free agent teams (`agents.yml`). *timer* = the clock on the Oracle
server. *brain* = the company brain on that server. *Akhil* = only he can. *Claude* = waits until a Claude session is back.

**Akhil, 1:40 PM: nothing new gets built; what is left of the limit finishes pending work.** Merged since 12:50 PM: 332, 330, 333, 335, 331, 327.

## 1. What runs by itself, with no Claude

| Job | When (IST) | Who |
|---|---|---|
| Build one small tested task, merge it when every check passes | 10 starts a day, first at 5:40 AM | timer, builder |
| Work the team queues, drafts only | twice an hour | timer, teams |
| Health of every product page and job | every hour | timer |
| Take over open work when Claude has been quiet for 40 minutes, one Telegram note | every 2 hours | timer |
| Company loop: hand out open work, keep promises, morning message | 8:15 AM, report 8:45 PM | brain |
| Money note and up to 3 money tasks | 9:10 AM | timer |
| Deals channel, checked deals only | 5 slots a day | timer |
| Telangana and Andhra job alerts | every 2 hours, 7:15 AM to 9:15 PM | timer |
| Morning councils and the CEO update | 7:30 AM and 9 PM | n8n |
| Gold demo and its daily line; crypto practice (pretend money) | market hours; 5:40 AM | their own server |
| Marketing: posts written, approval cards, taps read | 6 AM, 6 PM, every 30 minutes | GitHub's clock, **often late** until 340 and 299 are in |
| Map Story orders for paying buyers | every 15 minutes | GitHub's clock, **often late** until 346 is in |

**What stops without Claude:** merging anything that isn't the builder's own work, site updates, bigger builds, finishing the books,
gold research, and answering a second reader's findings. Free models share daily limits: most start fresh at 5:30 AM,
Gemini's at 1:30 PM.

**GitHub was the bottleneck today:** hundreds of test jobs waited in line. Push once per pull request, and merge 324 first.

## 2. Yes already given: merge as soon as the checks are green
In this order, because 324 shortens the line for the rest. Each has its own entry on the open-work list.

| # | What it does | Exact next step |
|---|---|---|
| 324, 323 (327 is in) | faster tests; the 155 UI rules as a gate; checkers open again | merge 324; merge main into 323 and push once; merge 323; start `agents.yml` once and count the checked jobs |
| 332, 330 | the brain's hand-offs aren't cancelled; answers don't wait on spent limits; every clock right | both merged: `brain.yml` action `install`, then the 11 readings (`status`) |
| 340, 299 | marketing on time from the Oracle timer; taps saved at once | merge, run `n8n-oracle-deploy.yml`, read the first timer-started plan and tap run |
| 346 | Map Story orders on time | merge after 340, run `n8n-oracle-deploy.yml`, see four starts in a row 15 minutes apart |
| 347 | one card for all coming posts, a posts line in the evening numbers | approved 1:42 PM: merge after 340 |
| 285 | an older try at 324 | close it once 324 is in (his yes) |
| 335 | Chart Story skill reads 2,5 as 2.5 | merged: start `map-story-orders.yml` with `self_test=false`, compare the chart zip |
| 319 | the brain looks at every product page daily | merge, start `brain-eyes-hands.yml` on main once, read the first EYES jobs |
| 321 + one site update | white pages and the new home page (303 is in) | re-run its cancelled checks, merge, deploy once with `autoship-deploy.yml`. It is this month's last update. Look at the live site on a phone and a desktop before saying done |
| 331 (merged) | the old Tab Lifeboat address only forwards to our site | run `extension-site.yml` with `what=redirect`, open each old page |
| 306 | craft skills for the agents, no black theme can ship | fix the one red check, merge |
| 286 | deals channel: single, checked products only | merge, lift the hold, read the channel after the next run |

**If Claude is gone before these are in:** nobody merges them by guessing. Pull request 349 lets the brain send Akhil a
plain-words Telegram card for each finished change, and his tap merges it. He sees 349 before it is switched on. The free builder never touches them.

## 3. Waiting for Akhil's yes

| # | What he would be saying yes to | State |
|---|---|---|
| 318 | n8n: Oracle is the main copy, Render stands by, no false n8n Cloud alarm at 9 PM | test run waiting, see section 4 |
| 304, 295, 290 | free outside reviewers, a phone-number test, 28 sales desk repairs (the desk stays off) | green |
| 339, 341, 342, 344 | small faults: checkout, the 155 code checks, BotBhai, Tab Lifeboat | checks waiting |
| 345 | Tab Lifeboat to the 155 UI rules | he has the pictures and the question since 12:51 PM |
| 312, 316 | Kalpa QR with a picture inside; new Photo Studio look | he looks at the new screens first |
| 349 | his own yes by Telegram card while Claude is away; never on money or keys; undone when main breaks | being fixed; ask him first of all once it is green, so the rest can follow by tap. 351 is being fixed too |
| 336, 337, 348, 320 | start and due dates; shared count of free limits; job check twice a day; company map | checks waiting |
| 343 | marketing checker fails wrong product claims | remove `agents-redo.yml`, then ask |
| 328, 238 | a small free model learns from a strong one | green; useful before 5:32 AM on 26 Dec |
| 307 | crypto practice bot (it already runs; the merge starts its daily line) | nearly green |
| 309 | BotBhai's free WhatsApp test | green; two keys and one message are his |
| 256, 288, 313 | money finder; a backup that saved nothing says so; shorts cutter | green |
| 264, 273, 272, 269, 270, 279, 280, 277, 240 | smoother bars, clear buttons, product videos, page parts, library docs, micro-interactions | most need main merged in |

## 4. Every open job

| Job | Done | Exact next step | Carries on without Claude |
|---|---|---|---|
| **Company brain** (332, 330, 349, 337, 348, 320) | installed and running; hands out open work each morning; job check and company record being built | section 2, then test it with 20 owner questions and show the score | brain runs; the upgrade waits for the merges |
| **Free builder** (333) | built and merged a real task alone on 25 Dec (314) | 333 is in; the next run picks up the finished AI-spend explainer | yes, builder: 36 small tasks are on its list, about four days at 10 starts a day if every one passes |
| **Teams** (327, 323) | first-sale gaps, Map Story buyer page, tab-saver complaints, help pages and 16 book outlines are on their list | see that a checker reads their drafts after 327 | yes, teams |
| **n8n** (318) | Oracle updated to 2.50.20 with two proved backups and both daily jobs loaded. Cause of the failed test found: one of the four addresses behind GitHub's file host never answers that server; the jobs now read through GitHub's API | read `n8n-oracle-deploy` run 51745158522. "status: success": run `n8n-sync.yml` from branch `n8n-fix` with `runs_only=no`, then ask to merge 318. Not success: change nothing, Render's copy still does both jobs. n8n Cloud has no free plan, so it is not used | yes. Until the sync has run, both copies start the two daily notes, so a note can come twice |
| **Marketing** (340, 299, 347, 343) | writers, checker, cards and queue work; posts expired because GitHub's clock starts them late | section 2, then 347 and 343 | teams write; every post waits for his tap |
| **Website** (321) | home page merged; white pages ready | one site update, section 2 | no |
| **Map Story, Chart Story** (335, 346, 334, 338, 259, 260) | both on sale in India at ₹299; rebuilds drafted | fixes in section 2; rebuilds: merge main in, then he looks | orders: yes |
| **Tab Lifeboat** (331, 344, 345) | 2.7.1 went to the Chrome store on 23 Dec; the newer version with the shared checkout is merged, not uploaded, nothing on sale | his look, then store upload and Firefox listing (his sign-ins) | builder has small tasks for it |
| **Kalpa QR, Photo Studio** (312, 316) | new screens and pictures ready, off sale | his look | no |
| **BotBhai** (342, 309) | booking pages merged; WhatsApp replies ready to test | his yes to the free test | builder has small tasks for it |
| **Exam kits** (203, 210) | free trackers live, paid kits closed until he sees one worth buying; GATE CS mock 1 checked twice | write GATE mocks 2 and 3 and the ten subject tests; re-run the Telangana fact check after 1:30 PM | exam alerts and link checks only |
| **Amazon books** (254) | the drone guide goes first and alone, as soon as it is finished (his word, 1:22 PM); 4 chapters written, facts checked. The budget planner is finished but held: he doubts people will buy it. Nothing is on Amazon yet | paused until the limit resets, with the scam safety book. Then drone chapters 6 and 1 and 3 mock exams; the other planners only after a demand check on Amazon's own pages. Files stay in the private folder | teams prepare 16 outlines; he publishes |
| **SearchMyAIChats** (247) | rebuilt, meaning search works in real Chrome | merge main in, one live sync test per site, store text | no |
| **Ledger Peaks, agent template, PinVeil** (261, 262, 263) | rebuilt, off sale | merge main in, then his look and prices | no |
| **155 code checks** (341) | list written, first scores done | merge on his yes, then fix product by product | builder has small tasks for it |
| **Gold demo** (275) | version 2.6 on practice money: only the stop closes a losing trade, clock fixed | Monday: check lot sizes and the first stop lines in the log | yes, on practice money |
| **Gold quant brain** (326) | honest test running | read run 51742757137; table to Akhil on Sunday evening | the run finishes; nobody installs it |
| **Crypto practice** (307) | runs daily on pretend money | merge on his yes | yes |
| **Reel tools** (319) | tools in; daily look built | section 2 | after 319, yes |
| **Outside reviewers** (304, 295, 290) | Antigravity and two free readers set up; three rounds done on the sales desk | merge on his yes | after the merge, yes |
| **Old drafts** | 28 older drafts | one list for Akhil: close or keep. 324 replaces 285, the new home page replaces 173, 247 replaces 216 | no |

## 5. Laptop list for Akhil (nothing here works from the phone)
1. Render: set n8n's image to version 2.50.20.
2. GitHub: add the server variable, so a merge installs the brain, the timer and n8n by itself. Until then every install needs the host typed in.
3. Chrome Web Store: the new privacy link for Tab Lifeboat. Mozilla: sign in for the Firefox listing.
4. PayPal: add the keys once PayPal has verified the account.
5. BotBhai's WhatsApp test: two keys, only after his yes to 309.
6. Replit: choose what to keep before 9 January.

## 6. Rules that hold with or without Claude
- Money, accounts, terms, secrets, legal, public posts and messages to customers wait for Akhil. So does real money in trading.
- When he has called something good, nothing is removed from it: add or improve only.
- Never fake a number. Say whether a trading figure is the demo's record or a simulation. Real sales so far: none.
- "Done" means someone looked at the live result, not that a job turned green.
- Stay fully free. White pages. For the whole world. Never his address, never a link to this repository.

## 7. First hour of the next Claude session
1. `open_work.py list`, then the pull requests of section 2 still open, in that order.
2. Akhil's newest messages, then the brain's 8:45 PM report and the job check.
3. The `n8n-oracle-deploy` and `brain.yml` runs since this page, then the live site on a phone.
