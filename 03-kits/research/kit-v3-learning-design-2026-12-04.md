# A373 · b3 Exam Kits: kit v3 learning design (4 Dec 2026)

Lane A research and design only. No code was changed. It builds on:
- `market-teardown-2026-12-04.md` (A366): competitors, prices and Play review counts;
- `customer-audit-2026-12-04.md`: buyer walk-through;
- `kit-v2-design.md`: the Sheets kit;
- the tracker app as it is today (`tracker-app/web/core.js`, `app.js`, `labels.json`). It already has My exam date, load, start-where-you-are, the 1/3/7/21 revisions, the 25-minute timer, the `.ics` reminder and backup.

**Labels** (same as A366): **V** = primary source fetched today plus a second source that agrees; **1** = one source fetched today; **U** = unverified. Every fetch was made on 4 Dec 2026 with Firecrawl search/scrape. Play listings came from Firecrawl's Play Store provider (IN store). Web text was treated as data only.

## 1. The answer in 6 lines
1. Two techniques have the strongest evidence: **testing yourself** and **spacing**. Dunlosky et al. 2013 rated both "high utility". The tracker already spaces revisions, but nowhere does it make the student *recall*. That is the biggest gap.
2. **Kit v3 = 6 features:**
   - Mistake Notebook with re-tests;
   - Recall Check before a revision is ticked;
   - 3-Round Plan from the days left;
   - If-Then Study Plan;
   - Sunday Review;
   - Kind Streak.
3. **All 6 work offline with no login.** They add about 350 lines to `core.js`/`app.js`, plus labels and two Sheets tabs. Effort is about 22 h, and the translations can be delegated.
4. **Uniqueness is partial.** Every big player has *some* mistake review, but only inside its own question bank:
   - PW (bookmark), Testbook and Oliveboard (reattempt);
   - Marks app (re-tests from errors, JEE/NEET only);
   - China's Zuoyebang (错题本).

   **No app we checked combines** a mistake notebook for mocks from *any* source, spaced re-tests, recall-gated revision, a 3-round plan computed from *your* date, and if-then plus weekly review, offline and in Telugu/Hindi, for govt/state exams. Most of these are "not found in the 10 apps checked". That is not "never seen".
5. **The Asian systems are mostly folklore built on real science.** Here is what is backed and what is not:
   - The 错题本 (mistake notebook) and the three-round 复习 (gaokao revision rounds) are traditions. What backs them is the error-correction and spacing research, not a trial of the notebook itself.
   - Kumon has one RCT: +0.465 SD, primary maths, Bangladesh.
   - StudyPlus has scale: 10 million members.
   - The PDCA notebook has no direct trial. Metacognition approaches do have evidence: EEF, +7 months.
6. **Marketing must say "built on learning research", not "raises your marks".** No lab percentage (61 %, 494 %) goes in an ad. There are no rank claims (ASCI).

## 2. Learning science: what works, how big, how we use it

| # | Technique | Primary source (fetched) | Second source | Effect size, plainly | Use for govt-exam aspirants | Lbl |
|---|---|---|---|---|---|---|
| 1 | **Dunlosky review of 10 techniques** | Dunlosky et al. 2013, *Psych. Sci. in the Public Interest* (PubMed 26173288; whz.de PDF §9) | Kent State press release ("practice testing and distributed practice … highest overall utility rating"); Glessmer summary | Only 2 of 10 rated **high**: practice testing and distributed practice. Interleaving, elaborative interrogation and self-explanation were **moderate**. Highlighting, rereading, summarising, keyword mnemonics and imagery were **low**. | Stop "reading the notes again". Every revision should be a recall, and every week should include a mock. | V |
| 2 | **Retrieval practice** | Roediger & Karpicke 2006, *Psych. Sci.* (SAGE + PubMed 16507066) | APS Observer; academia.edu copy | After 1 week, **61 % vs 40 %** recalled (repeated testing vs repeated study). The tested group read the passage 3.4 times and the study group 14.2 times. At 5 min, restudy was ahead. | Recall feels harder and "worse" on the day, but it wins after a week. Tell students this up front, so they don't quit the Recall Check. | V |
| 3 | **Testing effect (meta)** | Adesope et al. 2017, *Rev. Ed. Research* (SAGE/ERIC): 118 studies, **g = 0.61** | Yang et al. 2021, *Psych. Bulletin* (PubMed 33683913): classroom quizzing **g = 0.499** | A medium effect, and it holds in real classrooms, not only labs. | Mocks plus self-quizzing are the core. We don't sell questions (A366 §8), so recall prompts and re-tests of the student's own mistakes are how we deliver testing. | V |
| 4 | **Spacing** | Cepeda et al. 2006, *Psych. Bulletin* (PubMed 16719566): 839 assessments, 317 experiments | Cepeda et al. 2008, *Psych. Sci.* (PubMed 19076480): the best gap is **20–40 % of a 1-week** test delay, falling to **5–10 % of a 1-year** delay | Spacing reliably beats cramming. The best gap grows with the time left to the exam. | For a typical 60–180 days to the exam, the right gaps are about 1, 7 and 21 days. That is the current 1/3/7/21 schedule, so keep it. Re-tests of mistakes reuse it. | V |
| 5 | **Interleaving** | Rohrer & Taylor 2007 (gwern PDF; USF repository): **63 % vs 20 %** on maths a week later | Brunmair & Richter 2019, *Psych. Bulletin* (PsycNet + ResearchGate): overall **g = 0.42**, maths **0.34**, expository text **not significant**, word lists **−0.39** (blocking better) | Mixing helps when problem *types* look alike (quant, reasoning). It does not help reading facts, and it hurts word lists. | Mix only in Round 2 practice and only within quant/reasoning-type subjects. Do not shuffle GK/current-affairs reading. | V |
| 6 | **Implementation intentions** | Gollwitzer & Sheeran 2006 (via goodmedicine.org.uk background PDF quoting the meta: **94 tests, d = .65**) | PsycNet Thürmer 2015 citing the meta; ResearchGate Gollwitzer review ("If situation x is encountered…") | Medium-to-large effect on reaching goals. | A one-line "When/where, I will…" plan, plus one obstacle plan. | V (secondary quote of the meta; primary paywalled) |
| 7 | **Habit formation** | Lally et al. 2010, *Eur. J. Soc. Psych.* (Wiley abstract) | ResearchGate abstract; tinyhabitsacademy | A median of **66 days** to automaticity, with a range of **18–254**. **"Missing one opportunity … did not materially affect"** the habit. | Promise "about 2 months to make it automatic", not 21 days. One missed day must not reset anything. | V |
| 8 | **Error-correction learning** | Metcalfe 2017, *Annu. Rev. Psych.* (PubMed 27648988 + Annual Reviews): errors plus corrective feedback help, and **high-confidence errors are corrected more** (hypercorrection: 0.77 vs 0.54 corrected in young adults) | Pashler et al. 2005, *JEP:LMC* (PubMed 15641900): giving the correct answer after an error **raised final retention by 494 %** (word pairs) | A large effect, but only **with feedback**. Errors with no correction teach nothing. | Every logged mistake must record the right answer or the rule. Ask "Were you sure?" because sure-but-wrong mistakes are the ones that stick once corrected. | V |
| 9 | **Sleep and distributed practice** | Mazza et al. 2016, *Psych. Sci.* (PubMed 27530500): sleeping **between** two sessions halved the practice needed and improved long-term retention | Okano et al. 2019, *npj Sci. Learn.* (PubMed 31583118): better quality, longer and **more consistent** sleep correlated with grades. **The single night before a test did not.** | Strong for spacing across a night. For grades the evidence is correlational. | Learn today, revise tomorrow: the 1-day gap already puts a night's sleep in between. Late-night timer sessions get one gentle line: "Sleep is part of revision". Don't advise all-nighters before the exam. | V (Mazza), 1 (Okano + its Nature page) |
| 10 | **Goal gradient** | Kivetz, Urminsky & Zheng 2006, *J. Mkt. Research* (SAGE abstract) | Columbia Business School page; SSRN | People speed up as a goal gets near. **Illusory progress also works**: a 12-stamp card with 2 free stamps filled faster than a 10-stamp card. | Show "% done" (the audit fix) and a weekly ring that starts partly filled from start-where-you-are. Never fake progress. | V |
| 11 | **Streaks and their downside** | Silverman & Barasch 2023, *J. Consumer Research* 49(6) (OUP abstract + UDel author copy): intact streaks raise engagement. A **highlighted broken streak lowers it** (e.g. 60.9 % vs 45.2 % in one study). Offering a **repair** softens the drop. | ResearchGate summary; Duolingo help page (a streak freeze keeps the streak through a missed day) | Streaks motivate until they break, and then they demotivate. | Count "days studied this week" (6 of 7 is full). Give one built-in rest day a week. Never show "streak lost" (the audit also flagged the "0-day streak"). | V |
| 12 | **Self-explanation / teaching (Feynman)** | Bisra, Liu & Nesbit 2018, *Ed. Psych. Review* (JSTOR abstract): self-explanation prompts **g = .55** | Springer page; Fiorella & Mayer 2013 (learning by teaching), title only | Moderate. Dunlosky rated self-explanation "moderate". | This is the optional second prompt inside the Recall Check: "Explain it to a younger sibling in 3 lines". | V (Bisra), U (Fiorella effect size not read) |
| 13 | **Plan–monitor–evaluate** | EEF Toolkit, metacognition and self-regulation (own page: "high impact for very low cost") | Evidence for Learning AU: **+7 months**; Sensible SENCO copy: 7–9 months | High, but it comes from school pupils with teacher support. EEF warns it is hard to realise in practice. | The Sunday Review is a 2-minute plan–check–change loop, with the change suggested from the student's own data. | V (for schools; untested for adult self-study) |

**Not used:** Ward 2017 "phone presence drains attention" (not fetched; replications are mixed, U). The fresh-start effect (Dai et al. 2014) is cited in kit-v2 but was **not re-checked today** (U). Do not cite it in marketing until it is checked.

## 3. Asian study systems: proven vs folklore

| System | What it is (sources) | Proven? | What we take |
|---|---|---|---|
| **StudyPlus (Japan)** | A study-log app: log time per textbook, set daily and weekly targets with a pie chart of progress, follow others on a timeline of the same target school. **10 million cumulative members (1 Jul 2025)**, and "more than 1 in 2 university-exam takers use it" (PR Times; Impress Edu Watch; ICT enews; juku-kyoiku.com). Features: Open University Japan FB group post; Yahoo Chiebukuro; mikioman blog. | Scale **V**. Outcome evidence: none found. | Per-textbook or topic time logging and weekly targets (we have the timer). **Not** the social timeline: it needs accounts and a server. |
| **Kumon** | Small-step worksheets, easy to hard, self-learning; you move on only after absorbing a step (kumon.com "how Kumon works", Canada "small steps", "self-learning"). | **One RCT:** Bangladesh primary schools, 34 schools, **+0.465 SD** cognitive score (*Econ. Dev. & Cultural Change* 72(4)). There is also a Kumon-funded UK EPI study: +1.8 SATs points vs matched peers (company page, 1 source). | Small daily load (already built: light/normal/intense). "Next step only after recall succeeds" becomes the Recall Check. |
| **PDCA / techō study notebooks** | Plan→Do→Check→Act applied to study, with weekly reflection (振り返り) for exam takers. Sources: Nikkei Woman "勉強手帳"; komatiss.com "合格する受験生がやっている1週間の振り返り"; a Nagoya University student-voice page. | **Folklore** as a named method: no trial found. The nearest evidence is EEF metacognition, +7 months, in schools. | The Sunday Review: a 2-minute version with one change a week. |
| **Juku review cycle** | Review on the same day or next day, then at 1 week, (2 weeks), and 1 month, sold as "Ebbinghaus forgetting curve" (juku blogs: note.com juku consultant; S-Live juku; Foresight; Nohvas juku). | Timing is **consistent with Cepeda 2008**. The precise "3×" retention claims on juku blogs are **not supported** (U). | Already built: 1/3/7/21. |
| **错题本 (mistake notebook)** | Copy every wrong question, why it was wrong and the correct method, then re-do it before exams. Top gaokao scorers keep two tiers (all mistakes → a term-end "key mistakes" book) (Hunan voc.com.cn, 2023; Zhihu; China Education News 2021; Bilibili 686-score tutorial). | Folklore as a format: **no controlled study found** in this search. Its parts are proven: error correction with feedback (Metcalfe 2017; Pashler 2005) and spaced retrieval. | Feature 1. The two-tier idea becomes "retire after 2 correct re-tries; the ones still wrong go to the Round 3 list". |
| **一轮/二轮/三轮复习 (three-round gaokao review)** | Sunshine Gaokao (gaokao.chsi.com.cn, the official MoE portal):<br>• **Round 1**, Aug → early Mar: basics, every topic;<br>• **Round 2**, Mar → mid-May: comprehensive ability and themed topics (专题);<br>• **Round 3**, mid → late May: mock exams and filling gaps (查漏补缺).<br>gaokao.cn and Zhihu agree. | A **tradition**, not a trial. It lines up with spacing (three passes), interleaving (themed mixed practice) and testing (mocks). | Feature 3, scaled to *your* days left. |
| **费曼 (Feynman) review** | Explain a topic in plain words as if teaching someone; where you get stuck shows the gap. | No trial of the "Feynman technique" by name. Self-explanation **g = .55** (Bisra 2018) is the evidence. | The optional prompt in Feature 2. |
| **Forest (focus app)** | A tree grows while you stay off your phone, and it withers if you leave. The company claims **60M+ downloads** (forestapp.cc). Google Play shows **10M+** (review-rounds.com). Wikipedia confirms the mechanics. | No outcome trial checked (**U**). | Not adopted. A PWA can't block other apps. Our 25-minute timer already exists. |
| **Zuoyebang / Yuanfudao** | Photo-search for questions (拍照搜题) plus a **built-in 错题本**: corrected homework goes into the mistake book for pre-exam review (Baidu Jingyan "作业帮在哪里查看错题本"; Zhihu 30-day review). Zuoyebang also sells a mini printer that prints mistakes (喵喵机). Zuoyebang **~170M MAU** (SciTePress 2025 paper, 1 source). Photo-search usage is falling as general AI takes over (36Kr). | Usage scale only; no outcome data found. | We confirm that the mistake book is a mainstream product feature in China. Photo-search needs a server and AI, so it is **not** for v3. |

## 4. Competitor check per candidate feature

The method combined two things:
- full Play Store descriptions fetched today for Testbook, PW, Adda247, Unacademy, Oliveboard, StudyIQ, Exampur, Sakshi CA, MyStudyTracker and TrackIt, grep'd for mistake/incorrect/wrong/bookmark/revise/plan/reminder/streak/flashcard/review;
- web searches per feature.

Play descriptions don't list every in-app screen, so **"not found" means not found in the description or by search. It does not mean absent.**

| Candidate | Who already has something like it (evidence) | Verdict |
|---|---|---|
| Mistake notebook / re-try wrong questions | Testbook: "unlimited reattempt" of tests (Pass Pro Max blog; test-series pages). Oliveboard: a "Re-attempt feature" (official FB video). PW: Bookmark to revise wrong questions (PW Shorts and Instagram), and a PW store blog *advising* a paper error notebook. Unacademy educators advise error notebooks (FB post). **Marks app (JEE/NEET):** custom timed re-tests from errors and classifies careless vs conceptual (neetcoaching.com, 1 source). Zuoyebang 错题本. | **Not unique as an idea.** What is distinctive: (a) it works with mocks from **any** provider and from paper; (b) error type plus "were you sure?"; (c) spaced re-tests on day 1/7/21 in a govt-exam planner; (d) offline, in Telugu/Hindi. None of the 10 checked descriptions show this. |
| Recall Check before ticking a revision | TrackIt has **spaced-repetition flashcards** the user writes (Play description). Testbook, Adda and others have quizzes from their own bank. | **Partly unique.** A no-question-bank "close the book, recall 3 points, rate yourself" gate on each spaced revision was not found in the 10 apps. |
| 3-round plan from days left | Round-based revision is common **static advice** in India: "1–7–30 rule" and "1-4-7 rule" reels; a 57-day plan with 1st/2nd/3rd revision (FB); prepgrind "first/second/third revision"; CA 60-day PDF. PW Tracker 360 gives daily targets for JEE/NEET/Foundation/Defence only (A366). | **Unique as an automatic, personal plan for govt/state exams** (not found). Not unique as an idea. |
| If-then study plan | No Indian exam app found offering it (searched; descriptions show none). Kalpa's own Sheet already has it as text (`exam-kits/build.py` line 197). | **Not found in checked apps** (U-level absence). |
| Weekly review with one change | MyStudyTracker: "Streak counter + weekly reports" (Play). Unacademy and Testbook: "performance analysis/reports". StudyIQ: "Weekly Revision Benchmarking Tests". | **Partly unique.** Others give *stats*, but none gives a 2-tap "pick one change for next week" built from your mistake types (not found). |
| Kind streak (rest day, no "lost") | Duolingo streak freeze (help page). Unacademy streaks; MyStudyTracker streak counter. | **Not unique**, but it is a needed fix (Silverman & Barasch; audit "0-day streak"). |

## 5. Kit v3: the 6 features (ranked)

The ranking weighs evidence strength × buyer pain (A366/audit) × uniqueness ÷ effort. Every feature:
- is offline-first and needs no login, no server and no new dependency;
- keeps state in the existing `localStorage` key and is covered by `exportState`/`importState`;
- renders text only through `h()` (textContent, so it's XSS-safe);
- passes through the hostile-input pattern of `checkMock`/`importState`.

The one-liners in Telugu and Hindi are **drafts**. Send them for native review through the KL Tasks table (DELEGATE.md) before shipping.

### F1. Mistake Notebook with spaced re-tries (错题本 + error correction)
- **Evidence:**
  - Metcalfe 2017: errors plus feedback help, and sure-but-wrong errors are corrected best.
  - Pashler 2005: feedback after errors greatly raises retention.
  - Testing effect: g = 0.50–0.61.
  - Spacing gaps: Cepeda 2008.
- **One line:**
  - EN: "Write down each mistake from a mock; the app asks it again on day 1, 7 and 21 until you get it right."
  - TE: "మాక్ టెస్ట్‌లో చేసిన ప్రతి తప్పును రాసుకోండి; సరిగ్గా వచ్చే వరకు 1, 7, 21వ రోజున యాప్ మళ్ళీ అడుగుతుంది."
  - HI: "मॉक टेस्ट की हर गलती लिखिए; जब तक सही न हो, ऐप उसे 1, 7 और 21वें दिन फिर से पूछेगा।"
- **UX:**
  - **Mocks tab.** Each mock row and the post-save toast get one main button, **"Add a mistake"**. It opens a dialog with 5 fields:
    1. topic (a select grouped by subject, with search);
    2. type, as 3 big chips: Silly / Didn't know / No time;
    3. "Were you sure?" yes/no;
    4. "Right answer or rule" (required, up to 140 characters; this is the feedback step);
    5. optional question text (up to 140).
  - **Today.** Due re-tries appear as tasks tagged "Re-try". Tapping one shows the question/topic and asks "Answer in your head, then tap to see". It then shows the rule with two buttons: **Got it / Missed**.
    - Got it twice → retired.
    - Missed → back to step 1.
    - Still open with 21 days to the exam → it joins the Round 3 list.
  - **Progress.** Each subject shows "mistakes open: N" (silly / didn't know / no time).
- **Data:** `state.errs = [{ id, at, mock: mockId|'', topic: topicId, type: 'silly'|'know'|'time', sure: bool, q: str≤140, fix: str≤140, d: 'YYYY-MM-DD', r: 0..3, rd: '', ok: 0..2 }]`, capped at `MAX_ERRS = 2000` (about 300 KB, under `MAX_IMPORT`).
- **Code:**
  - `core.js`: add `checkMistake(f, day, kit)` (same style as `checkMock`), `addMistake`, `mistakesDue(kit, state, day)` (reusing the `kit.plan.revision` gaps), `retry(state, id, day, ok)` and `mistakeStats(kit, state)`. Extend `fresh()` (`errs: []`), `importState` (drop unknown topics/mocks; clamp strings; validate type and dates) and `today()` (new `kind: 'retry'`; retries share the `REV_PER_DAY` cap with revisions, oldest first).
  - `app.js`: change `mocks()` and `mockForm()` (button after save), `today()` (a retry task row and a reveal dialog through the existing `openDialog`), and `progress()` (the per-subject count). Add about 20 labels to `labels.json` (en/te/hi).
  - **Sheets:** add a "Mistake log" tab in `exam-kits/build.py` with columns Date, Mock, Topic, Type, Sure?, Question, Right answer, and Re-try 1/2/3 as formulas `=A+1`, `=A+7`, `=A+21`. Add a status dropdown and a COUNTIF summary by type. The Mocks sheet already has Mistakes and Mistake topic (line 351), so keep those.
- **Tests:**
  - `core.test.js`:
    - add → due on +1 and not before;
    - Got it twice → retired;
    - Missed → step reset;
    - the per-day cap is shared with revisions;
    - import drops unknown topic ids, a bad type, a 10 kB `fix`, and over 2,000 entries;
    - an empty `fix` is rejected.
  - `test_app.py` (390 px, light + dark, te):
    - add a mistake from a mock, then next day (clock mocked) Today shows the Re-try task, the reveal works and Got it updates;
    - XSS input in `q`/`fix` renders as text;
    - every tap target is at least 44 px.
  - Sheets: openpyxl checks that the Mistake log formulas exist.
- **Honest claim (ASCI-safe):** "Log mistakes from any mock (Testbook, Adda, a paper test or YouTube). Each one comes back for a re-try on day 1, 7 and 21. This is built on research about learning from corrected mistakes." Don't say "boosts marks" and don't use the 494 %.
- **Effort:** about 5 h for the app plus 1.5 h for the Sheet.

### F2. Recall Check before a revision is ticked (active recall + Feynman)
- **Evidence:**
  - Dunlosky 2013: practice testing rated high.
  - Roediger & Karpicke 2006: 61 % vs 40 % at 1 week.
  - Yang 2021: classroom g = 0.50.
  - Bisra 2018: self-explanation g = .55.
- **One line:**
  - EN: "Before you tick a revision, close the book and recall 3 key points, then check."
  - TE: "రివిజన్ టిక్ చేసే ముందు పుస్తకం మూసి 3 ముఖ్యమైన పాయింట్లు గుర్తు చేసుకోండి, తర్వాత చెక్ చేయండి."
  - HI: "रिवीजन पर टिक करने से पहले किताब बंद करके 3 मुख्य बातें याद कीजिए, फिर जाँचिए।"
- **UX:** on Today, tapping a **Revise** task opens a sheet: "Book closed. Say or write 3 key points." It has an optional 2-minute countdown and an optional line "Or explain it to a younger sibling". Then comes "Open the book. How many did you get?" with one main row of 4 big buttons: **0 · 1 · 2 · 3**.
  - 2–3 → the revision counts (the current `revise()`).
  - 0–1 → it counts as studied today, but the step is not advanced, so it comes back tomorrow (Kumon's "next step only after mastery").
  - "Skip check" stays available as a small link, so the feature never blocks a tired student.
- **Data:** `topics[id].q` = the last recall score (0–3), plus `topics[id].qn` = the number of checks (capped). No new arrays.
- **Code:**
  - `core.js`: `revise(kit, state, id, day, score)`. A score of 2 or more (or undefined, for old callers) keeps today's behaviour. A score of 0–1 sets `rd = day` without `r++`, so `revisionsDue` returns it tomorrow (check the `gap` logic at line 79). `subjects()` adds `recall` = the mean `q`.
  - `importState`: validate `q` and `qn`.
  - `app.js`: `tap(x, btn)` sends `kind === 'revise'` to `recallDialog`. Progress shows "Recall: 2.4/3" per subject.
  - Labels: about 10 keys.
- **Tests:**
  - `core.test.js`:
    - score 3 advances the step;
    - score 1 does not advance and the topic is due tomorrow;
    - `undo` after a low score restores the state;
    - the old `revise()` call without a score is unchanged (regression).
  - Playwright: the revise tap opens the check; score 0 leaves the topic on tomorrow's list; Skip works.
- **Honest claim:** "Revisions are recall checks, not re-reading. Testing yourself is one of the two study methods rated most useful in a major review of learning research (Dunlosky et al., 2013)."
- **Effort:** about 3 h.

### F3. 3-Round Plan from your days left (一轮/二轮/三轮复习)
- **Evidence:**
  - The structure is a tradition (Sunshine Gaokao portal).
  - Each round maps to proven parts: spacing (Cepeda), interleaving within similar problem types (g = 0.34–0.42; not for text), and testing (g ≈ 0.5–0.6).
- **One line:**
  - EN: "Your days left are split into 3 rounds: learn everything, practise mixed questions, then full mocks."
  - TE: "మిగిలిన రోజులను 3 రౌండ్లుగా విభజిస్తాం: అన్నీ నేర్చుకోవడం, కలిపి ప్రాక్టీస్ చేయడం, తర్వాత పూర్తి మాక్ టెస్టులు."
  - HI: "बचे हुए दिनों को 3 राउंड में बाँटा जाता है: सब पढ़ना, मिले-जुले सवालों का अभ्यास, फिर पूरे मॉक टेस्ट।"
- **Rule:**
  - Let D = days left (`countdown`, which already uses My exam date).
  - **Round 3** = the last `max(14, round(0.2·D₀))` days, where D₀ = the days left when the plan was first set. The current `perDay` already keeps 14 days free.
  - **Round 1** runs until every topic is started *or* Round 2 must begin.
  - **Round 2** = the middle.
  - With no date at all, show only "Round 1", so there is no fake deadline.
- **UX:** a one-line banner under the hero on Today, "Round 2 of 3 · 23 days left in this round", with a "What to do in this round" link to Help. Today's task list changes per round:
  - R1 = the current list.
  - R2 adds one **"Mixed set"** task. It names 2–3 topics from *different* subjects with the lowest recall score or the most open mistakes, and only from subjects tagged `mix: true` in the kit (quant/reasoning). The student does PYQs from any source for them.
  - R3 stops new topics, adds **"Full mock every 3rd day"**, and shows open mistakes first.
- **Data:** `state.d0` (the days left when the date was first set; re-set when the target changes). Kit YAML/JSON gets an optional `mix: true` per subject (from `tracker-app/build.py`).
- **Code:**
  - `core.js`: `round(kit, state, today)` returns `{ n, daysLeftInRound }`. `today()` adds `kind: 'mixed'|'mock'` tasks. `perDay()` returns 0 new topics in R3.
  - `app.js`: `hero()` banner; task rows for the new kinds (the mock task links to the Mocks tab).
  - `tracker-app/build.py`: pass `mix` through.
  - **Sheets:** the kit-v2 Plan already splits learn ~50 / practise ~30 / revise ~20. Align its labels to "Round 1/2/3", with formulas from the Start sheet's date cell (this also fixes the stale dates the audit found).
- **Tests:**
  - `core.test.js`:
    - D = 100 → R1, then R2, then R3 at about day 80;
    - no date → R1 only;
    - target changed → d0 resets;
    - R3 → `perDay` = 0;
    - the mixed task picks subjects from 2 different `mix` subjects;
    - kits with no `mix` subjects never get a mixed task.
  - Playwright: set a date 40 days out and the banner reads Round 3 or a correct round. Telugu text wraps at 390 px.
- **Honest claim:** "Your plan follows the three-round revision method used for China's national exam, worked out from your own exam date." That claim is accurate. Do **not** say "toppers' secret" or anything about ranks.
- **Effort:** about 4 h for the app plus 1 h for the Sheet.

### F4. If-Then Study Plan (implementation intentions)
- **Evidence:**
  - Gollwitzer & Sheeran 2006: 94 tests, d = .65.
  - Lally 2010: habits take a median of 66 days, and a stable cue helps.
- **One line:**
  - EN: "Pick when and where you study: 'After dinner at 8 pm, at my table, I start the timer.'"
  - TE: "ఎప్పుడు, ఎక్కడ చదువుతారో ఎంచుకోండి: 'రాత్రి 8 గంటలకు భోజనం తర్వాత, నా టేబుల్ దగ్గర టైమర్ మొదలుపెడతాను.'"
  - HI: "कब और कहाँ पढ़ेंगे, चुनिए: 'रात 8 बजे खाने के बाद, अपनी मेज़ पर, मैं टाइमर शुरू करूँगा/करूँगी।'"
- **UX:** a new welcome step, plus an editable card in More.
  - **"When"** offers 4 chips (After morning tea · After college/work · After dinner · My own words) and a time. **"Where"** offers chips (My table · Library · Bus/train · My own words).
  - **"If I feel like skipping…"** has one default answer, "…I'll do just one 10-minute topic."
  - It is saved as one sentence. Today shows the sentence above the timer, with one main button: **"Start now"** (the existing timer).
  - The `.ics` reminder uses the same time and puts the sentence in its body.
- **Data:** `state.plan = { when: str≤40, at: 'HH:MM', where: str≤40, skip: str≤60 }`.
- **Code:**
  - `core.js`: `fresh()`, `checkPlan()` (trim, clamp and `TIME` regex), and the `importState` sanitiser. `reminderIcs` accepts `body` = the plan sentence (the API already takes `o.body`).
  - `app.js`: `welcome()` (new step 5 before load; `N` + 1), `today()` (card), `more()` (edit), `reminderCard()` (default time = `plan.at`).
  - Labels: about 14 keys.
  - **Sheets:** the Start sheet gets a fill-in "When / Where / If I want to skip" block. The Mind sheet already explains it (line 197).
- **Tests:**
  - `core.test.js`: `checkPlan` rejects 25:00, 500-character text and control characters, and keeps emoji. `importState` round-trips the plan. The `.ics` DESCRIPTION is escaped and folded (the existing `fold`).
  - Playwright: complete welcome with a custom "when" in Telugu, then Today shows the sentence and Start now starts the timer.
- **Honest claim:** "You write one if-then plan for when and where you study. Psychologists found plans like this help people follow through (Gollwitzer & Sheeran, 2006)."
- **Effort:** about 2 h.

### F5. Sunday Review (PDCA / 振り返り, one change a week)
- **Evidence:**
  - EEF metacognition and self-regulation: +7 months, but for school pupils, so we say "approach" and claim no figure.
  - Error-type data comes from F1.
  - PDCA notebooks are folklore.
- **One line:**
  - EN: "Every Sunday, see your week in one card and pick one change for next week."
  - TE: "ప్రతి ఆదివారం మీ వారాన్ని ఒక కార్డులో చూసి, వచ్చే వారానికి ఒక మార్పు ఎంచుకోండి."
  - HI: "हर रविवार अपना पूरा हफ़्ता एक कार्ड में देखिए और अगले हफ़्ते के लिए एक बदलाव चुनिए।"
- **UX:**
  - The card appears on Today on Sunday, or on the 7th day since the last review if it was missed. It stays until it is done or dismissed.
  - **Check:** days studied (x/7), topics done, recall average, mistakes by type, and the mock trend (↑/↓).
  - **Act:** one suggested change drawn from the data, with **one main button, "Use this next week"**. Rules:
    - fewer than 4 days → switch to the Light load;
    - "silly" is the biggest mistake type → "Read every question twice; underline NOT/EXCEPT";
    - "no time" is the biggest → "Add one timed sectional test";
    - "didn't know" is the biggest → "Move 2 weak topics to Monday";
    - recall below 1.5 → "Fewer new topics, more checks".
  - Two other chips let the student pick a different change. Apply changes the load where relevant, or pins the tip on Today for 7 days.
- **Data:** `state.weeks = [{ w: 'YYYY-MM-DD', days, done, pick: key }]`, capped at 60.
- **Code:**
  - `core.js`: `weekSummary(kit, state, day)` and `suggest(summary)` (pure and deterministic), plus `importState`.
  - `app.js`: `today()` card and the `go()`/toast path. Labels: about 16 keys.
  - **Sheets:** a "Weekly review" tab with 12 rows (week, days, topics, mistakes by type from COUNTIFS on the Mistake log, "my one change").
- **Tests:**
  - `core.test.js`:
    - a crafted week with 5 "silly" and 1 "know" suggests the silly tip;
    - 3 study days suggests Light;
    - the review isn't shown twice in one week;
    - a skipped Sunday makes it appear Monday.
  - Playwright: apply → the load changes to Light and the More segment reflects it.
- **Honest claim:** "Every Sunday the app shows your week and suggests one change, based on your own mistakes." It must not claim "+7 months".
- **Effort:** about 3 h for the app plus 0.5 h for the Sheet.

### F6. Kind Streak (6 of 7 days; rest days don't break it)
- **Evidence:**
  - Lally 2010: one missed day doesn't hurt habit formation.
  - Silverman & Barasch 2023: broken streaks lower engagement, and a repair option softens that.
  - Kivetz 2006: the goal gradient.
  - Mazza 2016 and Okano 2019: sleep is part of learning.
- **One line:**
  - EN: "Study 6 days a week; one rest day never breaks your streak."
  - TE: "వారానికి 6 రోజులు చదవండి; ఒక్క విశ్రాంతి రోజుతో మీ వరుస తెగిపోదు."
  - HI: "हफ़्ते में 6 दिन पढ़िए; एक दिन आराम करने से आपकी लगातार पढ़ाई की गिनती नहीं टूटेगी।"
- **UX:**
  - The header chip becomes "This week: 4/6 days" with a small ring, and the streak counts **weeks** kept.
  - Day 1 shows "Start your week" (the audit fix). No screen ever says "lost" or shows 0.
  - A timer started after 23:00 shows one gentle line: "Good work. Sleep is part of revision; tomorrow's check will be easier." It shows at most once a week.
- **Data:** none new. It is computed from `state.days`.
- **Code:**
  - `core.js`: a new `weekStreak(days, day)` returning `{ thisWeek, goal: 6, weeks }`, where a week with 6 or more days counts and a week's single gap is forgiven. Keep `streak()` for compatibility.
  - `app.js`: `streakChip()` and the timer start. Labels: about 6 keys.
  - **Sheets:** the Daily log adds "Days this week" (COUNTIFS).
- **Tests:**
  - `core.test.js`: 6 days plus 1 gap → the week counts; 2 gaps → not counted, but the chip still shows x/6 and not "lost"; a week crossing a year boundary works.
  - Playwright: a fresh state has no "0" in the chip; the chip is at least 44 px; dark mode contrast holds.
- **Honest claim:** "A streak that allows a rest day, because missing one day doesn't undo a habit (Lally et al., 2010)."
- **Effort:** about 1.5 h.

### Totals
- **App:** about 18.5 h. **Sheets:** about 4 h. Telugu/Hindi copy review is delegated (n8n KL Tasks).
- All 6 need no account, no server and no new library. They fit the existing `core.js` pure-logic and `app.js` render split.
- They add roughly 6 state keys, all sanitised in `importState`.
- `MAX_IMPORT` stays 2 MB. 2,000 mistakes at about 150 B each is about 300 KB.
- Each feature must still pass the Kalpa standard: `eng_check.py 03-kits --md`, the 390 px tap sweep (light and dark), and the `ux-check.md` rows. Worst-case data must be tested: emoji topic notes, 140-character Telugu, offline, and a clock moved across days.

## 6. What we left out, and why
- **Social timeline (StudyPlus)** needs accounts and a server, which breaks "no login".
- **Forest-style phone lock:** a PWA can't block apps, and no outcome evidence was checked.
- **Photo-search / AI doubt solving (Zuoyebang):** needs a server, and Testbook already gives 24/7 AI doubts (A366 §8).
- **Our own question bank or mocks:** the competitors can't be beaten here (A366 §8). F1 and F2 deliver the testing effect with the student's own material instead.
- **Interleaving everywhere:** the evidence is negative or null for text and word lists (Brunmair & Richter 2019). It is used only in Round 2, only for subjects marked `mix`.

## 7. Marketing guard-rails (ASCI)
- Say "built on learning research" and name the study.
- Never say "proven to raise marks", "guaranteed", "toppers' method" or anything about ranks.
- Never quote lab percentages (61 %, 494 %, 63 %) in ads. They come from lab tasks, not govt exams.
- "Unique" may only be said as "We didn't find this in the major Indian exam apps we checked (Dec 2026)". Keep this file as the proof.

## 8. Sources (all fetched 4 Dec 2026)
- **Learning science:**
  - Dunlosky 2013: PubMed 26173288, whz.de PDF, kent.edu, mirjamglessmer.com.
  - Roediger & Karpicke 2006: journals.sagepub.com 10.1111/j.1467-9280.2006.01693.x, PubMed 16507066, psychologicalscience.org Observer.
  - Adesope 2017: journals.sagepub.com 10.3102/0034654316689306, ERIC EJ1141817, ResearchGate.
  - Yang 2021: PubMed 33683913, PsycNet 2021-24563-001.
  - Cepeda 2006: PubMed 16719566. Cepeda 2008: PubMed 19076480 (abstract read in full).
  - Rohrer & Taylor 2007: gwern PDF, digitalcommons.usf.edu. Brunmair & Richter 2019: PsycNet 2019-57442-001, ResearchGate.
  - Gollwitzer & Sheeran 2006: goodmedicine.org.uk PDF, PsycNet 2015-33501-007.
  - Lally 2010: onlinelibrary.wiley.com 10.1002/ejsp.674, ResearchGate.
  - Metcalfe 2017: PubMed 27648988, annualreviews.org, columbia.edu PDF. Pashler 2005: PubMed 15641900, PsycNet.
  - Mazza 2016: PubMed 27530500, ScienceDaily. Okano 2019: PubMed 31583118, nature.com s41539-019-0055-z.
  - Kivetz 2006: SAGE 10.1509/jmkr.43.1.39, business.columbia.edu, SSRN 2733214.
  - Silverman & Barasch 2023: academic.oup.com jcr 49/6/1095, udspace.udel.edu.
  - Bisra 2018: JSTOR 44956414, link.springer.com.
  - EEF metacognition toolkit page; evidenceforlearning.org.au.
- **Asia:**
  - StudyPlus: prtimes.jp 000000294.000047308, edu.watch.impress.co.jp 2027530, ict-enews.net, juku-kyoiku.com.
  - Kumon: kumon.com pages; journals.uchicago.edu 10.1086/725909 (Bangladesh RCT); kumon.co.uk/epi-findings.
  - PDCA: woman.nikkei.com, komatiss.com, nagoya-u.ac.jp.
  - Juku: note.com, foresight.jp, nohvas-juku.com.
  - 错题本: hunan.voc.com.cn, chinaedunewsw.com, zhuanlan.zhihu.com.
  - Three rounds: gaokao.chsi.com.cn, gaokao.cn/gk/50997, zhuanlan.zhihu.com.
  - Forest: forestapp.cc, review-rounds.com, Wikipedia.
  - Zuoyebang/Yuanfudao: jingyan.baidu.com, sj.qq.com, zhihu, scitepress.org, 36kr.
- **Competitors:**
  - Play listings (IN): com.testbook.tbapp, xyz.penpencil.physicswala, com.adda247.app, com.unacademyapp, in.oliveboard.prep, com.studyiq.android, com.edudrive.exampur, com.dk.sakshieducation.view, com.dobhai.mystudytracker, app.vinztech.trackit.
  - Testbook Pass Pro Max blog; Oliveboard re-attempt FB video; PW store blog (error notebook); PW Shorts (bookmark); neetcoaching.com (Marks app).
  - Indian round-revision posts: Instagram, Facebook, prepgrind.com.
  - Duolingo help "what is a streak".
