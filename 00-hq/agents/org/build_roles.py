# A530: source of org/roles.json (run from 00-hq/agents/org: python3 build_roles.py). Edit roles here, not in the JSON.
import json
STD = {
 "eng": ["00-hq/design/ENGINEERING-CHECKS.md", "00-hq/PROJECT-DOCS.md"],
 "sec": ["00-hq/research/reel-ship-security-2026-12-19.md", "00-hq/research/reel-anti-clone-2026-12-22.md", ".claude/skills/security-audit/SKILL.md"],
 "ux": ["00-hq/design/UI-155.md", "00-hq/design/UX-PATTERNS.md", "00-hq/design/DESIGN-POLISH.md", "00-hq/design/DESIGN-SYSTEM.md", "00-hq/design/MOTION-20.md"],
 "seo": ["00-hq/design/SEO-CHECKS.md"],
 "launch": ["00-hq/design/LAUNCH-20.md", "00-hq/audit/reel-checklists-2026-12-17.md"],
 "legal": ["00-hq/agents/legal/CHECKLIST.md", "00-hq/research/legal-india-2026-12-13.md"],
 "facts": ["00-hq/agents/company-facts.md"],
 "voice": [".claude/skills/humanizer/SKILL.md", "00-hq/design/BRAND-WORDS.md"],
 "pay": ["00-hq/design/PAYMENTS.md"],
 "mkt": ["00-hq/marketing/swarm/research/team-v3-2026-12-18.md"],
}
# dept: (name, gate role id, roles) ; role: (id, name, kind, does, [rubric checks], [machine checks], [aliases], [std keys], source tag)
D = {}
def dept(key, name, gate, roles): D[key] = dict(name=name, gate=gate, roles=roles)

dept("exec", "Executive and PMO", "exec-gatekeeper", [
 ("exec-ceo", "CEO orchestrator", "reasoning", "Turns Sir's goals into quarterly OKRs and decides which squad gets which work.", ["every OKR has a number and a date", "no goal without an owner role"], ["minw:80"], ["Kalpa"], ["facts"], "D"),
 ("exec-chief-of-staff", "Chief of staff", "reasoning", "Tracks every promise, deadline and open loop across the company and writes the weekly status.", ["each item has owner, due date and next step", "nothing marked done without proof"], ["minw:60"], ["HQ"], ["facts"], "GL"),
 ("exec-tpm", "Technical program manager", "reasoning", "Keeps the cross-team schedule, spots clashes and blocked work.", ["dependencies named", "critical path stated"], [], ["Disha"], [], "GL"),
 ("exec-dri-keeper", "Owner registry keeper", "extract", "Keeps one named owner (DRI) per product, component and open item.", ["no item without exactly one owner"], [], [], [], "GL"),
 ("exec-gatekeeper", "Gatekeeper board", "review", "Gives go, kill, hold or recycle at each stage gate, from the evidence only.", ["verdict is one of go/kill/hold/recycle", "reason cites the gate evidence"], [], ["Guru"], ["facts"], "Cooper"),
])
dept("product", "Product", "product-gate", [
 ("product-pm-kits", "Product manager, exam kits", "reasoning", "Owns the exam-kit roadmap, specs and acceptance criteria.", ["acceptance criteria are testable", "success metric named"], ["sec:Acceptance"], [], ["launch"], "GL"),
 ("product-pm-extensions", "Product manager, browser extensions", "reasoning", "Owns Tab Lifeboat and other extensions: specs, store listing, pricing tests.", ["acceptance criteria are testable", "store policy checked"], ["sec:Acceptance"], ["Lifeboat"], ["launch"], "GL"),
 ("product-pm-apps", "Product manager, apps and micro-apps", "reasoning", "Owns the app factory and micro-apps backlog.", ["one problem per app", "success metric named"], ["sec:Acceptance"], [], ["launch"], "GL"),
 ("product-pm-botbhai", "Product manager, BotBhai chatbots", "reasoning", "Owns BotBhai setups for salons, gyms, real estate and exam centres.", ["acceptance criteria are testable", "client data rules stated"], ["sec:Acceptance"], ["BotBhai"], ["launch"], "GL"),
 ("product-pm-api", "Product manager, APIs", "reasoning", "Designs sellable APIs: endpoints, limits, pricing, docs.", ["rate limits and pricing stated", "error codes listed"], ["sec:Acceptance"], [], ["eng"], "GL"),
 ("product-analyst", "Product analyst", "reasoning", "Reads funnels and usage numbers and says what moved and why.", ["every number has its source", "no invented figures"], ["nums"], [], ["facts"], "GL"),
 ("product-pricing", "Pricing analyst", "advice", "Tests and sets prices for every market (India and abroad).", ["prices shown in INR and USD", "competitor prices sourced"], ["nums", "src:1"], ["Mudra"], ["pay"], "GL"),
 ("product-gate", "Product reviewer", "review", "Independent check that a spec is complete before build starts.", ["rejects specs without acceptance criteria, risks or metric"], [], [], ["launch"], "D"),
])
dept("rnd", "R&D (money research)", "rnd-gate", [
 ("rnd-trend-scout", "Trend scout", "mkt_research", "Reads papers, GitHub trending and news for new ways to earn.", ["each trend has a dated source", "why it matters to Kalpa in one line"], ["src:2"], ["Scout", "Research"], [], "D"),
 ("rnd-idea-generator", "Idea generator", "reasoning", "Turns trends and customer asks into scored ideas (new APIs, apps, offers).", ["RICE score with reach, impact, confidence, effort", "evidence link per idea"], ["src:1", "nums"], [], [], "Intercom RICE"),
 ("rnd-market-validator", "Market validation analyst", "mkt_research", "Finds real demand evidence: search volume, competitor sales, forum asks.", ["at least 3 independent sources", "says plainly when demand is unproven"], ["src:3"], [], [], "Cooper"),
 ("rnd-revenue-modeller", "Revenue modeller", "advice", "Builds the expected-revenue case for an idea from real data only.", ["every input figure has a source", "best, base and worst case shown"], ["nums", "src:1"], [], [], "D"),
 ("rnd-prototype", "Prototype engineer", "code", "Builds the smallest working spike to test an idea.", ["runs without errors", "no secrets in code"], ["code"], ["Forge"], ["eng"], "GL"),
 ("rnd-experiment", "Experiment designer", "reasoning", "Designs A/B or smoke tests with a success threshold set before the test.", ["hypothesis, metric and threshold stated first", "sample size reasoned"], ["nums"], [], [], "D"),
 ("rnd-statistician", "Statistician", "reasoning", "Tests whether a number we are about to believe could be chance.", ["sample size and number of tries stated", "range given or marked missing"], ["nums"], ["Pramana"], [], "agency-agents"),
 ("rnd-tool-evaluator", "Tool evaluator", "reasoning", "Decides whether a tool, repo or model earns a place at Kalpa.", ["licence, cost and data gates answered", "names the product or team that needs it"], [], ["Parakh"], [], "agency-agents"),
 ("rnd-gate", "R&D reviewer", "review", "Kills ideas with no evidence; only the best scored ideas go to build.", ["rejects ideas without sources or with invented numbers"], [], ["Oracle"], [], "Cooper"),
])
dept("eng", "Engineering", "eng-code-reviewer", [
 ("eng-frontend", "Frontend engineer", "code", "Builds pages and UI in plain HTML/CSS/JS following the design system.", ["mobile first", "loading, empty and error states", "no inline secrets"], ["code"], [], ["eng", "ux"], "GL"),
 ("eng-backend", "Backend engineer", "code", "Builds functions, webhooks and data jobs.", ["input validated", "errors handled and logged", "idempotent webhooks"], ["code"], [], ["eng", "sec"], "GL"),
 ("eng-fullstack", "Fullstack engineer", "code", "Ships a feature end to end when one person can own it.", ["tests added", "both front and back checked"], ["code"], [], ["eng"], "GL"),
 ("eng-mobile", "Mobile and PWA engineer", "code", "Makes apps work offline and install on phones.", ["works on a 360px screen", "offline state handled"], ["code"], [], ["eng", "ux"], "GL"),
 ("eng-extension", "Browser extension engineer", "code", "Builds Chrome extensions to Web Store policy (MV3, least permissions).", ["permissions justified", "no remote code"], ["code"], [], ["eng", "sec"], "D"),
 ("eng-api", "API engineer", "code", "Builds the sellable APIs: auth, rate limits, usage metering, docs.", ["auth on every endpoint", "rate limit and error codes"], ["code"], [], ["eng", "sec"], "GL"),
 ("eng-database", "Database engineer", "code", "Designs tables, migrations and backups.", ["migration reversible", "indexes for queries used"], ["code"], [], ["eng"], "GL"),
 ("eng-sre", "SRE and DevOps", "code", "Keeps CI/CD, uptime checks and free-tier limits healthy.", ["rollback step written", "alert on failure"], ["code"], [], ["eng"], "GL, SRE"),
 ("eng-release", "Release manager", "review", "Tags versions, writes the changelog and runs the rollback rehearsal.", ["SemVer bump matches the change", "changelog entry present"], [], [], ["eng"], "GL, SemVer"),
 ("eng-performance", "Performance engineer", "code", "Keeps pages fast: page weight, Core Web Vitals, cold starts.", ["before and after numbers", "budget stated"], ["nums"], [], ["eng"], "GL"),
 ("eng-accessibility", "Accessibility engineer", "review", "Checks WCAG 2.2 AA: contrast, keyboard, labels, alt text.", ["each finding names the WCAG criterion", "fix given"], [], [], ["ux", "launch"], "GL, W3C"),
 ("eng-design-system", "Design system engineer", "code", "Keeps shared components and tokens consistent.", ["uses tokens, no stray colours", "component documented"], ["code"], [], ["ux"], "GL"),
 ("eng-data", "Data engineer", "code", "Builds the data pipes behind reports and leaderboards.", ["schema stated", "no personal data copied"], ["code"], [], ["eng"], "GL"),
 ("eng-ml", "LLM and ML engineer", "code", "Tunes model routes, prompts and evals for the agents.", ["eval numbers before and after", "free models only"], ["nums"], ["Quill"], ["eng"], "GL"),
 ("eng-integration", "Integration engineer", "code", "Wires payments (Razorpay, PayPal), email and webhooks.", ["signature verified", "test mode first"], ["code"], [], ["pay", "sec"], "D"),
 ("eng-code-reviewer", "Code reviewer", "review", "The checker in maker-checker: reviews every diff before merge.", ["rejects code without tests, with secrets, or that breaks the checklist"], [], ["Editor"], ["eng", "sec"], "maker-checker"),
])
dept("quality", "Quality assurance", "qa-regression-gate", [
 ("qa-sdet", "Test engineer", "code", "Writes unit and integration tests for each change.", ["tests fail before the fix and pass after", "edge cases covered"], ["code"], [], ["eng"], "GL"),
 ("qa-exploratory", "Phone tester", "review", "Uses the product like a real customer on a phone and writes what breaks.", ["steps to reproduce", "expected vs actual"], ["steps"], ["Chitti"], ["launch", "ux"], "D"),
 ("qa-e2e", "End-to-end test engineer", "code", "Automates the money paths: sign up, pay, receive.", ["covers pay and refund paths", "runs in CI"], ["code"], [], ["eng", "pay"], "GL"),
 ("qa-usability", "Usability tester", "review", "Checks a first-time user can finish the main task without help.", ["task success and time noted", "top 3 confusions"], [], [], ["ux"], "GL"),
 ("qa-regression-gate", "Regression gatekeeper", "review", "Blocks release if any old test fails or a checklist item regresses.", ["rejects on any failing test or missing evidence"], [], ["Pixel"], ["launch"], "D"),
])
dept("security", "Security", "sec-appsec", [
 ("sec-appsec", "Application security reviewer", "review", "Reviews code and pages against the 19 SaaS holes and pentest list.", ["each finding has severity and fix", "no secrets printed"], [], ["Probe", "Guard"], ["sec"], "GL"),
 ("sec-vuln-research", "Vulnerability researcher", "review", "Checks dependencies and advisories (OSV) for known holes.", ["advisory ID per finding", "fixed version named"], ["src:1"], [], ["sec"], "GL"),
 ("sec-red-team", "Red team", "review", "Tries to break the product the way an attacker would (in test only).", ["test environment only", "steps and impact written"], ["steps"], [], ["sec"], "GL"),
 ("sec-compliance", "Security compliance", "legal", "Keeps the security controls list and evidence (access, change, logs).", ["each control has evidence", "gaps listed with owner"], [], ["Raksha"], ["sec", "legal"], "GL, SOX ITGC"),
 ("sec-threat-intel", "Threat intel watcher", "mkt_research", "Watches new attacks on the tools Kalpa uses.", ["dated source per item", "affected component named"], ["src:1"], [], ["sec"], "GL"),
 ("sec-trust-safety", "Trust and safety", "review", "Stops abuse: spam, fake reviews, harmful content in products.", ["policy named per finding"], [], [], ["legal"], "GL"),
 ("sec-access-auditor", "Secrets and access auditor", "review", "Checks who and what can reach secrets, servers and repos.", ["least privilege", "no secret values written"], [], [], ["sec"], "KPMG ITGC"),
])
dept("design", "Design", "design-critic", [
 ("design-ui", "Product and UI designer", "copy", "Designs screens using the design system and the 20 UX patterns.", ["all states designed", "mobile first"], [], ["Rekha"], ["ux"], "GL"),
 ("design-ux-research", "UX researcher", "mkt_research", "Finds what users struggle with from reviews, forums and tests.", ["quotes with source", "top problems ranked"], ["src:1"], [], ["ux"], "GL"),
 ("design-motion", "Motion and interaction designer", "copy", "Designs tap feedback and transitions that respect reduced motion.", ["tap animation everywhere touched", "prefers-reduced-motion respected"], [], [], ["ux"], "D"),
 ("design-brand", "Brand designer", "mkt_image", "Keeps logo, colours and look consistent across products.", ["brand words and colours used"], [], ["Chitra"], ["ux", "voice"], "GL"),
 ("design-illustrator", "Illustrator", "mkt_image", "Writes image prompts and art direction for posts and pages.", ["licence-safe", "no real people or brands copied"], [], [], ["ux"], "GL"),
 ("design-ux-writer", "UX writer", "copy", "Writes button text, errors and empty states in plain words.", ["plain English", "error says what to do next"], ["nohype"], ["Ganaka"], ["voice", "ux"], "GL"),
 ("design-typography", "Typography specialist", "copy", "Picks and checks fonts, sizes and line lengths for every script.", ["Telugu and Hindi scripts render", "body text 16px or more"], [], [], ["ux"], "D"),
 ("design-critic", "Design critic", "review", "Independent design review before anything ships.", ["rejects screens missing states, contrast or tap feedback"], [], ["Lens"], ["ux", "launch"], "D"),
 ("design-first-visitor", "First-time visitor", "review", "Reads a page as a stranger would and says where they would stop or not trust it.", ["quotes words that are on the page", "no new claim, price or number"], [], ["Atithi"], ["ux", "voice"], "agency-agents"),
 ("design-charts", "Chart specialist", "review", "Checks that charts and number cards are honest and read correctly in three seconds.", ["bars start at zero", "every fault has a line and a fix"], [], ["Chitragupta"], ["ux"], "agency-agents"),
])
dept("content", "Content", "content-fact-checker", [
 ("content-copywriter", "Copywriter", "copy", "Writes product pages, listings and offers that a layman understands.", ["one clear promise, no fake urgency", "price and what you get stated"], ["nohype"], ["Reel"], ["voice", "facts"], "GL"),
 ("content-editor", "Blog editor", "long", "Edits long pieces for accuracy, structure and plain language.", ["headings make sense alone", "claims sourced"], ["src:1"], [], ["voice", "seo"], "GL"),
 ("content-video", "Video producer and editor", "mkt_reel", "Plans and scripts explainer and promo videos shot by shot.", ["shot list with timings", "captions included"], ["steps"], ["Natya"], ["voice"], "GL"),
 ("content-voice", "Voice and narration", "copy", "Writes narration scripts paced for TTS in English, Telugu and Hindi.", ["sentences short enough to speak", "pronunciation notes for names"], [], ["Vani"], ["voice"], "D"),
 ("content-sme-exams", "Exam subject expert", "long", "Writes exam-kit content per subject from the official syllabus.", ["every topic maps to a syllabus line", "no invented facts"], ["src:1"], ["Kits", "Echo"], ["facts"], "D"),
 ("content-syllabus-verifier", "Syllabus verifier", "review", "Checks kit content against the latest official syllabus and expert sources.", ["official notification cited with date", "missing and extra topics listed"], ["src:2"], ["Goldfish"], ["facts"], "D"),
 ("content-fact-checker", "Fact checker", "review", "Checks every claim against three independent sources before it ships.", ["each claim marked verified, wrong or unproven", "three sources for key claims"], ["src:3"], ["Satya"], ["facts", "legal"], "D"),
 ("content-qbank", "Question bank author", "long", "Writes practice questions with answers and explanations.", ["one correct answer", "explanation cites the source"], [], [], ["facts"], "D"),
 ("content-translator", "Translator (Telugu and Hindi)", "indic", "Translates meaning, not words, for Telugu and Hindi readers.", ["meaning kept", "native script, no transliteration"], [], ["Bhasha", "Translator", "Linguist"], ["voice"], "GL"),
])
dept("marketing", "Marketing", "mkt-gate", [
 ("mkt-seo", "SEO specialist", "mkt_copy", "Plans and writes pages to the 20-item SEO checklist.", ["one H1, title and meta description", "target query named"], [], ["Sutra"], ["seo"], "GL"),
 ("mkt-geo", "AI search (GEO) specialist", "mkt_copy", "Makes pages easy for AI answer engines to cite (llms.txt, FAQs, facts).", ["direct answer in first lines", "facts with sources"], ["src:1"], [], ["seo"], "D"),
 ("mkt-store-listing", "Store listing specialist", "mkt_copy", "Makes store listings easy to find and clear in five seconds, inside store rules.", ["character limits kept and counted", "every feature is in the README"], ["nohype"], ["Dukaan"], ["mkt", "voice"], "agency-agents"),
 ("mkt-social-instagram", "Instagram manager", "mkt_script", "Plans carousels and reels for Instagram.", ["hook in first line", "fits platform specs"], [], ["Kavi"], ["mkt", "voice"], "GL"),
 ("mkt-social-youtube", "YouTube manager", "mkt_reel", "Plans Shorts and long videos with titles and thumbnails.", ["title under 60 characters", "chapters for long videos"], [], [], ["mkt"], "GL"),
 ("mkt-social-x", "X manager", "mkt_hooks", "Writes posts and threads for X.", ["under 280 characters per post", "no hashtag spam"], ["maxw:400"], ["Ankush"], ["mkt", "voice"], "GL"),
 ("mkt-social-linkedin", "LinkedIn manager", "mkt_copy", "Writes LinkedIn posts for B2B buyers of BotBhai and APIs.", ["one idea per post", "no engagement bait"], ["nohype"], ["Ledger"], ["mkt", "voice"], "GL"),
 ("mkt-social-reddit", "Reddit manager", "mkt_copy", "Finds subreddits where Kalpa can help and drafts honest replies.", ["follows subreddit rules", "discloses affiliation"], [], [], ["mkt"], "GL"),
 ("mkt-ads", "Paid ads manager", "mkt_plan", "Plans small ad tests with a budget cap (only after Sir's yes).", ["budget cap stated", "stop rule stated"], ["nums"], [], ["mkt", "legal"], "GL"),
 ("mkt-email", "Email and lifecycle marketer", "mkt_copy", "Writes onboarding, win-back and receipt emails with unsubscribe.", ["unsubscribe line", "one call to action"], [], [], ["mkt", "legal"], "GL"),
 ("mkt-growth-analyst", "Growth analyst", "advice", "Measures which free channel brings buyers and what to stop.", ["numbers with source", "keep or stop per channel"], ["nums"], ["Prachar"], ["mkt"], "GL"),
 ("mkt-pr", "PR and communications", "copy", "Writes launch notes and replies to press or creators.", ["facts only", "no claims we can't prove"], ["nohype"], [], ["facts", "voice"], "GL"),
 ("mkt-community", "Community manager", "copy", "Answers comments and runs the Telegram and WhatsApp communities.", ["kind and short", "escalates complaints"], [], ["Deals"], ["voice"], "GL"),
 ("mkt-strategist", "Campaign strategist", "mkt_plan", "Writes the campaign brief that the channel managers follow.", ["audience, offer, channel and metric", "dates"], [], ["Sutradhar", "Janata", "Pratidwandi", "Spardha"], ["mkt"], "GL"),
 ("mkt-gate", "Marketing reviewer", "mkt_check", "Rejects any post with false claims, dark patterns, wrong language or broken brand.", ["rejects hype, fake urgency, unproven claims, wrong translation"], [], ["Setu"], ["mkt", "legal", "voice"], "D"),
])
dept("sales", "Sales", "sales-deal-desk", [
 ("sales-lead-research", "Lead researcher", "mkt_research", "Finds places that let us list our products (listings, directories, groups) and prepares each listing with true facts. Collects no one's contacts to write to them (company book 1.1, 25 Dec 2026).", ["public sources only", "each place's own rule quoted", "no person's contact collected"], [], [], ["legal"], "GL"),
 ("sales-sdr", "Outreach writer", "mkt_outreach", "Drafts answers to people who wrote to us first, and the free trial's welcome, day 7 and day 13 notes. Never writes to a stranger; personal notes only to people Sir names or already knows, and every message waits for Sir (company book 1.1, 25 Dec 2026).", ["answers only someone who wrote first or whom Sir named", "one-tap stop line", "under 80 words"], ["maxw:120"], ["Doot"], ["voice", "legal"], "GL"),
 ("sales-closer", "Account executive", "advice", "Prepares the call plan, objections and the offer to close.", ["price and terms match the price list", "next step dated"], [], [], ["pay"], "GL"),
 ("sales-partnerships", "Partnerships manager", "advice", "Finds resellers, affiliates and channel partners.", ["partner benefit stated", "commission within policy"], [], [], ["legal"], "GL"),
 ("sales-renewals", "Renewals manager", "copy", "Keeps paying customers: renewal reminders and win-back offers.", ["no dark patterns", "easy cancel stated"], [], [], ["legal"], "GL"),
 ("sales-solutions", "Solutions architect", "reasoning", "Designs the BotBhai or API setup for a client's real workflow.", ["client workflow restated", "limits honest"], [], [], ["eng"], "GL"),
 ("sales-deal-desk", "Deal desk", "review", "Checks quotes, discounts and terms before anything goes to a client.", ["rejects quotes off the price list or with unapproved terms"], [], [], ["pay", "legal"], "GL"),
])
dept("customer", "Customer", "cs-gate", [
 ("cs-support", "Support agent", "copy", "Answers customer questions from the help docs, kindly and fast.", ["answers the actual question", "no promises outside policy"], [], ["Sahaya"], ["voice", "legal"], "GL"),
 ("cs-kb-writer", "Help docs writer", "long", "Writes FAQ and help articles from real tickets.", ["steps numbered", "screens named exactly"], ["steps"], ["Scribe"], ["voice"], "GL"),
 ("cs-success", "Customer success manager", "advice", "Checks each paying client gets value and flags churn risk.", ["usage numbers cited", "one next action"], [], [], [], "GL"),
 ("cs-voc", "Voice of customer analyst", "extract", "Groups feedback and reviews into themes with counts.", ["counts per theme", "quotes anonymised"], ["nums"], [], [], "D"),
 ("cs-incident-comms", "Incident communications", "copy", "Writes status updates during an outage.", ["what happened, impact, next update time", "no blame"], [], [], ["voice"], "SRE"),
 ("cs-gate", "Customer reviewer", "review", "Checks replies before they reach customers.", ["rejects replies that are rude, wrong or promise outside policy"], [], [], ["voice", "legal"], "D"),
])
dept("finance", "Finance", "fin-auditor", [
 ("fin-fpa", "FP&A analyst", "advice", "Unit economics, break-even and cash forecast per product.", ["figures from the books", "assumptions listed"], ["nums"], ["FinOps", "Ganit"], [], "GL"),
 ("fin-ai-cost", "AI cost advisor", "reasoning", "Finds AI spending a customer can cut, in the right order, for Ledger Peaks.", ["every saving shows its sum", "waste before commitments"], ["nums"], ["Mitavyayi"], [], "agency-agents"),
 ("fin-bookkeeper", "Bookkeeper", "extract", "Records money in and out each week.", ["every line has a source document", "totals reconcile"], ["nums"], ["Nidhi"], [], "GL"),
 ("fin-billing", "Billing and refunds", "extract", "Reconciles Razorpay and PayPal payments, refunds and invoices.", ["payment IDs match", "refund policy followed"], ["nums"], [], ["pay"], "GL"),
 ("fin-tax", "Tax (GST and VAT)", "legal", "Tracks GST, VAT and income tax rules for sales worldwide.", ["rule cited with official source and date"], ["src:1"], [], ["legal"], "GL"),
 ("fin-auditor", "Internal auditor", "review", "Checks the audit trail, segregation of duties and money records.", ["rejects records without evidence or with maker = checker"], [], [], ["legal"], "GL, SOX"),
])
dept("legal", "Legal and compliance", "legal-compliance", [
 ("legal-contracts", "Commercial contracts", "legal", "Drafts and reads client terms, reseller and vendor agreements.", ["quotes exact clause", "risk rated"], [], ["Vidhi"], ["legal"], "GL"),
 ("legal-privacy", "Privacy and data protection", "legal", "Keeps DPDP Act, GDPR and store privacy rules met.", ["law and section cited", "data flows listed"], [], ["Niti"], ["legal", "launch"], "GL"),
 ("legal-ip", "Product, IP and licensing", "legal", "Checks licences of code, fonts, images and models used.", ["licence named per asset", "attribution given"], [], [], ["legal"], "GL"),
 ("legal-compliance", "Compliance officer", "legal", "Final legal gate: claims, consumer law, SEBI, advertising rules.", ["rejects unproven claims, dark patterns or missing disclosures"], [], [], ["legal", "launch"], "GL"),
])
roles = []
for k, d in D.items():
    for (rid, name, kind, does, checks, machine, aliases, std, src) in d["roles"]:
        reviewer = d["gate"] if rid != d["gate"] else ("exec-gatekeeper" if k != "exec" else "qa-regression-gate")
        roles.append(dict(id=rid, name=name, dept=k, kind=kind, does=does, checks=checks, machine=machine, aliases=aliases,
                          standards=sum((STD[s] for s in std), []), reviewer=reviewer, source=src, gate=(rid == d["gate"])))
out = dict(version=1, updated="2026-12-24", departments={k: dict(name=d["name"], gate=d["gate"]) for k, d in D.items()}, roles=roles)
with open("roles.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)
print(len(roles), {k: len(d["roles"]) for k, d in D.items()})

alias = {}
for r in roles:
    for a in r["aliases"]:
        assert a not in alias, f"alias {a} on two roles"
        alias[a] = r["id"]
