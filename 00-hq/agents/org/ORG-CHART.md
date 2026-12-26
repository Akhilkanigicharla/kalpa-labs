# Kalpa Labs org chart (107 roles, 13 departments)

| Department | Roles | Gate (reviewer) |
|---|---|---|
| Executive and PMO | 5 | Gatekeeper board |
| Product | 8 | Product reviewer |
| R&D (money research) | 9 | R&D reviewer |
| Engineering | 16 | Code reviewer |
| Quality assurance | 5 | Regression gatekeeper |
| Security | 7 | Application security reviewer |
| Design | 10 | Design critic |
| Content | 9 | Fact checker |
| Marketing | 15 | Marketing reviewer |
| Sales | 7 | Deal desk |
| Customer | 6 | Customer reviewer |
| Finance | 6 | Internal auditor |
| Legal and compliance | 4 | Compliance officer |

## Executive and PMO
- **CEO orchestrator** (`exec-ceo`, reasoning): Turns Sir's goals into quarterly OKRs and decides which squad gets which work.
- **Chief of staff** (`exec-chief-of-staff`, reasoning): Tracks every promise, deadline and open loop across the company and writes the weekly status.
- **Technical program manager** (`exec-tpm`, reasoning): Keeps the cross-team schedule, spots clashes and blocked work.
- **Owner registry keeper** (`exec-dri-keeper`, extract): Keeps one named owner (DRI) per product, component and open item.
- **Gatekeeper board** (`exec-gatekeeper`, review): Gives go, kill, hold or recycle at each stage gate, from the evidence only.

## Product
- **Product manager, exam kits** (`product-pm-kits`, reasoning): Owns the exam-kit roadmap, specs and acceptance criteria.
- **Product manager, browser extensions** (`product-pm-extensions`, reasoning): Owns Tab Lifeboat and other extensions: specs, store listing, pricing tests.
- **Product manager, apps and micro-apps** (`product-pm-apps`, reasoning): Owns the app factory and micro-apps backlog.
- **Product manager, BotBhai chatbots** (`product-pm-botbhai`, reasoning): Owns BotBhai setups for salons, gyms, real estate and exam centres.
- **Product manager, APIs** (`product-pm-api`, reasoning): Designs sellable APIs: endpoints, limits, pricing, docs.
- **Product analyst** (`product-analyst`, reasoning): Reads funnels and usage numbers and says what moved and why.
- **Pricing analyst** (`product-pricing`, advice): Tests and sets prices for every market (India and abroad).
- **Product reviewer** (`product-gate`, review): Independent check that a spec is complete before build starts.

## R&D (money research)
- **Trend scout** (`rnd-trend-scout`, mkt_research): Reads papers, GitHub trending and news for new ways to earn.
- **Idea generator** (`rnd-idea-generator`, reasoning): Turns trends and customer asks into scored ideas (new APIs, apps, offers).
- **Market validation analyst** (`rnd-market-validator`, mkt_research): Finds real demand evidence: search volume, competitor sales, forum asks.
- **Revenue modeller** (`rnd-revenue-modeller`, advice): Builds the expected-revenue case for an idea from real data only.
- **Prototype engineer** (`rnd-prototype`, code): Builds the smallest working spike to test an idea.
- **Experiment designer** (`rnd-experiment`, reasoning): Designs A/B or smoke tests with a success threshold set before the test.
- **Statistician** (`rnd-statistician`, reasoning): Tests whether a number we are about to believe could be chance.
- **Tool evaluator** (`rnd-tool-evaluator`, reasoning): Decides whether a tool, repo or model earns a place at Kalpa.
- **R&D reviewer** (`rnd-gate`, review): Kills ideas with no evidence; only the best scored ideas go to build.

## Engineering
- **Frontend engineer** (`eng-frontend`, code): Builds pages and UI in plain HTML/CSS/JS following the design system.
- **Backend engineer** (`eng-backend`, code): Builds functions, webhooks and data jobs.
- **Fullstack engineer** (`eng-fullstack`, code): Ships a feature end to end when one person can own it.
- **Mobile and PWA engineer** (`eng-mobile`, code): Makes apps work offline and install on phones.
- **Browser extension engineer** (`eng-extension`, code): Builds Chrome extensions to Web Store policy (MV3, least permissions).
- **API engineer** (`eng-api`, code): Builds the sellable APIs: auth, rate limits, usage metering, docs.
- **Database engineer** (`eng-database`, code): Designs tables, migrations and backups.
- **SRE and DevOps** (`eng-sre`, code): Keeps CI/CD, uptime checks and free-tier limits healthy.
- **Release manager** (`eng-release`, review): Tags versions, writes the changelog and runs the rollback rehearsal.
- **Performance engineer** (`eng-performance`, code): Keeps pages fast: page weight, Core Web Vitals, cold starts.
- **Accessibility engineer** (`eng-accessibility`, review): Checks WCAG 2.2 AA: contrast, keyboard, labels, alt text.
- **Design system engineer** (`eng-design-system`, code): Keeps shared components and tokens consistent.
- **Data engineer** (`eng-data`, code): Builds the data pipes behind reports and leaderboards.
- **LLM and ML engineer** (`eng-ml`, code): Tunes model routes, prompts and evals for the agents.
- **Integration engineer** (`eng-integration`, code): Wires payments (Razorpay, PayPal), email and webhooks.
- **Code reviewer** (`eng-code-reviewer`, review): The checker in maker-checker: reviews every diff before merge.

## Quality assurance
- **Test engineer** (`qa-sdet`, code): Writes unit and integration tests for each change.
- **Phone tester** (`qa-exploratory`, review): Uses the product like a real customer on a phone and writes what breaks.
- **End-to-end test engineer** (`qa-e2e`, code): Automates the money paths: sign up, pay, receive.
- **Usability tester** (`qa-usability`, review): Checks a first-time user can finish the main task without help.
- **Regression gatekeeper** (`qa-regression-gate`, review): Blocks release if any old test fails or a checklist item regresses.

## Security
- **Application security reviewer** (`sec-appsec`, review): Reviews code and pages against the 19 SaaS holes and pentest list.
- **Vulnerability researcher** (`sec-vuln-research`, review): Checks dependencies and advisories (OSV) for known holes.
- **Red team** (`sec-red-team`, review): Tries to break the product the way an attacker would (in test only).
- **Security compliance** (`sec-compliance`, legal): Keeps the security controls list and evidence (access, change, logs).
- **Threat intel watcher** (`sec-threat-intel`, mkt_research): Watches new attacks on the tools Kalpa uses.
- **Trust and safety** (`sec-trust-safety`, review): Stops abuse: spam, fake reviews, harmful content in products.
- **Secrets and access auditor** (`sec-access-auditor`, review): Checks who and what can reach secrets, servers and repos.

## Design
- **Product and UI designer** (`design-ui`, copy): Designs screens using the design system and the 20 UX patterns.
- **UX researcher** (`design-ux-research`, mkt_research): Finds what users struggle with from reviews, forums and tests.
- **Motion and interaction designer** (`design-motion`, copy): Designs tap feedback and transitions that respect reduced motion.
- **Brand designer** (`design-brand`, mkt_image): Keeps logo, colours and look consistent across products.
- **Illustrator** (`design-illustrator`, mkt_image): Writes image prompts and art direction for posts and pages.
- **UX writer** (`design-ux-writer`, copy): Writes button text, errors and empty states in plain words.
- **Typography specialist** (`design-typography`, copy): Picks and checks fonts, sizes and line lengths for every script.
- **Design critic** (`design-critic`, review): Independent design review before anything ships.
- **First-time visitor** (`design-first-visitor`, review): Reads a page as a stranger would and says where they would stop or not trust it.
- **Chart specialist** (`design-charts`, review): Checks that charts and number cards are honest and read correctly in three seconds.

## Content
- **Copywriter** (`content-copywriter`, copy): Writes product pages, listings and offers that a layman understands.
- **Blog editor** (`content-editor`, long): Edits long pieces for accuracy, structure and plain language.
- **Video producer and editor** (`content-video`, mkt_reel): Plans and scripts explainer and promo videos shot by shot.
- **Voice and narration** (`content-voice`, copy): Writes narration scripts paced for TTS in English, Telugu and Hindi.
- **Exam subject expert** (`content-sme-exams`, long): Writes exam-kit content per subject from the official syllabus.
- **Syllabus verifier** (`content-syllabus-verifier`, review): Checks kit content against the latest official syllabus and expert sources.
- **Fact checker** (`content-fact-checker`, review): Checks every claim against three independent sources before it ships.
- **Question bank author** (`content-qbank`, long): Writes practice questions with answers and explanations.
- **Translator (Telugu and Hindi)** (`content-translator`, indic): Translates meaning, not words, for Telugu and Hindi readers.

## Marketing
- **SEO specialist** (`mkt-seo`, mkt_copy): Plans and writes pages to the 20-item SEO checklist.
- **AI search (GEO) specialist** (`mkt-geo`, mkt_copy): Makes pages easy for AI answer engines to cite (llms.txt, FAQs, facts).
- **Store listing specialist** (`mkt-store-listing`, mkt_copy): Makes store listings easy to find and clear in five seconds, inside store rules.
- **Instagram manager** (`mkt-social-instagram`, mkt_script): Plans carousels and reels for Instagram.
- **YouTube manager** (`mkt-social-youtube`, mkt_reel): Plans Shorts and long videos with titles and thumbnails.
- **X manager** (`mkt-social-x`, mkt_hooks): Writes posts and threads for X.
- **LinkedIn manager** (`mkt-social-linkedin`, mkt_copy): Writes LinkedIn posts for B2B buyers of BotBhai and APIs.
- **Reddit manager** (`mkt-social-reddit`, mkt_copy): Finds subreddits where Kalpa can help and drafts honest replies.
- **Paid ads manager** (`mkt-ads`, mkt_plan): Plans small ad tests with a budget cap (only after Sir's yes).
- **Email and lifecycle marketer** (`mkt-email`, mkt_copy): Writes onboarding, win-back and receipt emails with unsubscribe.
- **Growth analyst** (`mkt-growth-analyst`, advice): Measures which free channel brings buyers and what to stop.
- **PR and communications** (`mkt-pr`, copy): Writes launch notes and replies to press or creators.
- **Community manager** (`mkt-community`, copy): Answers comments and runs the Telegram and WhatsApp communities.
- **Campaign strategist** (`mkt-strategist`, mkt_plan): Writes the campaign brief that the channel managers follow.
- **Marketing reviewer** (`mkt-gate`, mkt_check): Rejects any post with false claims, dark patterns, wrong language or broken brand.

## Sales
- **Lead researcher** (`sales-lead-research`, mkt_research): Finds places that let us list our products (listings, directories, groups) and prepares each listing with true facts. Collects no one's contacts to write to them (company book 1.1, 25 Dec 2026).
- **Outreach writer** (`sales-sdr`, mkt_outreach): Drafts answers to people who wrote to us first, and the free trial's welcome, day 7 and day 13 notes. Never writes to a stranger; personal notes only to people Sir names or already knows, and every message waits for Sir (company book 1.1, 25 Dec 2026).
- **Account executive** (`sales-closer`, advice): Prepares the call plan, objections and the offer to close.
- **Partnerships manager** (`sales-partnerships`, advice): Finds resellers, affiliates and channel partners.
- **Renewals manager** (`sales-renewals`, copy): Keeps paying customers: renewal reminders and win-back offers.
- **Solutions architect** (`sales-solutions`, reasoning): Designs the BotBhai or API setup for a client's real workflow.
- **Deal desk** (`sales-deal-desk`, review): Checks quotes, discounts and terms before anything goes to a client.

## Customer
- **Support agent** (`cs-support`, copy): Answers customer questions from the help docs, kindly and fast.
- **Help docs writer** (`cs-kb-writer`, long): Writes FAQ and help articles from real tickets.
- **Customer success manager** (`cs-success`, advice): Checks each paying client gets value and flags churn risk.
- **Voice of customer analyst** (`cs-voc`, extract): Groups feedback and reviews into themes with counts.
- **Incident communications** (`cs-incident-comms`, copy): Writes status updates during an outage.
- **Customer reviewer** (`cs-gate`, review): Checks replies before they reach customers.

## Finance
- **FP&A analyst** (`fin-fpa`, advice): Unit economics, break-even and cash forecast per product.
- **AI cost advisor** (`fin-ai-cost`, reasoning): Finds AI spending a customer can cut, in the right order, for Ledger Peaks.
- **Bookkeeper** (`fin-bookkeeper`, extract): Records money in and out each week.
- **Billing and refunds** (`fin-billing`, extract): Reconciles Razorpay and PayPal payments, refunds and invoices.
- **Tax (GST and VAT)** (`fin-tax`, legal): Tracks GST, VAT and income tax rules for sales worldwide.
- **Internal auditor** (`fin-auditor`, review): Checks the audit trail, segregation of duties and money records.

## Legal and compliance
- **Commercial contracts** (`legal-contracts`, legal): Drafts and reads client terms, reseller and vendor agreements.
- **Privacy and data protection** (`legal-privacy`, legal): Keeps DPDP Act, GDPR and store privacy rules met.
- **Product, IP and licensing** (`legal-ip`, legal): Checks licences of code, fonts, images and models used.
- **Compliance officer** (`legal-compliance`, legal): Final legal gate: claims, consumer law, SEBI, advertising rules.

