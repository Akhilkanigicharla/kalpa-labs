# Next sellable Chrome extensions: research and ranking (19 Dec 2026)

Akhil, 19 Dec 2026: "search for other sellable chrome extension". This note continues A217 / C98 (`extension-2-review-mining.md`), which closed the "rebuild a removed extension" route and pointed to the "money route" (tools for people whose time earns money, working only on their own pages). **Nothing is built or published. Akhil picks first.**

How this was made: public pages only, read on 18–19 Dec 2026 (Chrome Web Store, chrome-stats.com, makers' own pricing pages, developer.chrome.com, GitHub search API, Reddit and Indie Hackers posts). Every number has its source. "Self-reported" = the maker's own claim. "1 source" = not yet confirmed elsewhere. Numbers marked ✓✓ were read on two or more separate pages.

## 1. What the data says before picking anything

| Fact | Number | Source |
|---|---|---|
| Revenue-verified extensions earning $0 | 57.1% of 112 | bigideasdb.com/how-to-monetize-a-chrome-extension (Sept 2026; re-read 19 Dec) ✓✓ (also in our 11 Nov note) |
| Share clearing $1,000/month | 6.3% (vs 10.3% for all startups); average $295/month; top $9,742/month | same |
| Several top-10 earners in that set | exam-cheating and AI-detector-bypass tools (we will not build these) | same |
| Who pays more | big consumer extensions (100K–500K users) charge $2–6; small business-user extensions (~10K users) charge $17–49: "price depends on who your user is" | Ext Watch survey, reddit.com/r/chrome_extensions/comments/1ymft4w (16 Dec 2026), 1 source |
| Free-to-paid conversion | about 2–4% (7 extensions, self-reported); about 4% (721 of 18K, ChatGPT Toolbox, self-reported) | dev.to/ktg0215/monetizing-chrome-extensions-with-freemium-real-numbers-from-7-paid-extensions-5cj; reddit.com/r/microsaas/comments/1sgj9kp |
| Chrome Web Store payments | shut down: no new paid items from 21 Sep 2020, no charges from 1 Feb 2021; Google names no replacement | Google's deprecation page (source in github.com/GoogleChrome/developer.chrome.com) ✓✓ |
| Store slots | every publisher has a default of **two** extension slots; more can be requested in the Developer Dashboard ("immediate response in most cases") | developer.chrome.com/blog/cws-review-updates-2026 (20 Aug 2026), re-read 19 Dec ✓✓ (also `04-extensions/BUSINESS.md` rule 7) |

**What this means:** Tab Lifeboat uses slot 1, so **one more extension fits now**; a third needs a slot request (Akhil, laptop, a few minutes). Most extensions earn nothing, so we pick by **who pays and how much**, not by installs.

## 2. Chrome rules that shape the choice (developer.chrome.com, read 19 Dec)

- **Single purpose:** one narrow job per extension; two clearly separate jobs = two extensions (program-policies/policies, upd. 22 May 2025).
- **Data:** collect only what the single purpose needs; browsing activity only for a user-facing feature; consent screen **inside** the extension, not just in the store text (policies + user-data FAQ; tightened by the July 2026 update, blog/cws-policy-updates-2026).
- **No remote code** (Manifest V3); server-side processing of data is allowed with disclosure.
- **Paid features:** say in the description if payment is needed for basic use; post terms of sale and refund policy; say that we, not Google, are the seller. No rule found against an outside checkout, so Razorpay + PayPal through our site fits.
- **Affiliate links:** must be disclosed, need a user action each time, and must give the user a real discount or benefit (enforced from 10 June 2025).
- **No sending messages for the user** without letting them confirm content and recipients. WhatsApp's terms ban "bulk messaging, auto-messaging, auto-dialing".
- **Extra risk:** anything touching passwords or PINs ("authentication information" is sensitive data), financial data, screen capture (needs a user click), AI tools that send page text to a server (disclosure + consent).
- **Free on-device AI:** Chrome's built-in Summarizer, Translator and Language Detector are stable in extensions from Chrome 138, but need 16 GB RAM or a GPU with more than 4 GB, and don't run on Android/iOS (docs/ai/prompt-api). Many Indian laptops won't qualify, so it can only be an extra.

## 3. Ten candidates, scored

Scores 1–5 (5 = best for us): **Demand**, **Competition** (5 = few strong rivals), **Pay** (proven willingness to pay), **Effort** (5 = quickest to build), **Policy** (5 = lowest Chrome/legal risk), **Fit** (India + world). Max 30.

| # | Candidate | Evidence (users, price, source) | Dem | Comp | Pay | Eff | Pol | Fit | Total |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **AI Chat Vault**: save, organise, search and export chats from ChatGPT, Claude and Gemini in one place, stored on the user's computer | Superpower for ChatGPT: 100K users, 4.6★ (3.7K ratings), Pro **$15/mo or $120/yr** (spchatgpt.com/pricing, read 19 Dec ✓✓ with CWS/chrome-stats). AI Toolbox: **$7K MRR**, 721 paying of 18K users, $9.99/mo, $99 lifetime (Reddit 9 Apr 2026, self-reported; ai-toolbox.co/pricing). "AI Exporter" +100K users in one week (chrome-stats trending 17 Dec, 1 source). At least 8 folder/export rivals in CWS search. | 5 | 2 | 4 | 3 | 4 | 4 | **22** |
| 2 | **Step-by-step guide maker**: click through a task once, get a guide with screenshots and text, exported as PDF/HTML, all on the user's computer | Scribe: 1M users, 4.39★ (chrome-stats); Pro Personal **$35/mo**, Pro Team **$17/user/mo** (scribe.com/pricing, read 19 Dec). Tango: 400K users, 4.57★ (chrome-stats); Pro about **$16–20/user/mo** (guidde.com comparison, 1 source). Open-source base: westpoint-io/mimik, MIT, 2.6K stars (licence to be re-checked before copying). | 4 | 3 | 5 | 2 | 4 | 4 | **22** |
| 3 | **Study notes from YouTube lectures** for exam aspirants: notes, key points and practice questions in English, Telugu or Hindi, saved to the exam-kit tracker | Glasp: 2M+ users (own site), Pro **$15/mo or $12.50/mo yearly** (wave.co, opus.pro ✓✓). Eightify: 500K+ users (own site), **$9.99/mo or $59.99/yr** (hokai.io; notelm.ai ✓✓); $540K/yr (Starter Story, self-reported, undated). TubeOnAI $6.67/mo yearly (wave.co). None found aimed at Indian exams or Telugu. Cross-sells our exam kits. | 4 | 2 | 3 | 3 | 4 | 5 | **21** |
| 4 | **Screen-share privacy blur** (PinVeil's brand family): blur names, numbers, Aadhaar/PAN/UPI IDs before a Zoom/Meet share | ContextBlur **$1.50/mo or $15/yr**; DataBlur **$4.99/mo or $49 once**; Blur It **$49.99 lifetime** (511 users); BlurScreen $19 once (contextblur.app and datablur.app comparison pages ✓✓). Blurweb.app (Indian solo founder) $1,000+/mo (Starter Story, self-reported). At least 10 rivals incl. free ones (Page Blur, ZeroBlur, BlurGuard, ScreenVeil, BlurShield, BlurPilot). No rival seen that names Aadhaar/PAN (search snippets only, unverified). | 3 | 1 | 2 | 5 | 5 | 4 | **20** |
| 5 | **Etsy/marketplace seller helper** (own listing quality, keywords, fees) | EverBee: 200K+ users, 4.7★, Growth **$24.99/mo**, Business $69/mo (everbee.io/pricing; optimsy.com ✓✓). Business buyers pay well, but useful data means reading other sellers' pages (scraping risk) and EverBee dominates. Indian marketplaces (Meesho, Flipkart): demand unverified. | 4 | 2 | 5 | 2 | 3 | 3 | **19** |
| 6 | **Offline grammar checker** on Harper (Apache-2.0) | Grammarly 40M users, 3.84★; LanguageTool 2M, 3.29★ (chrome-stats). Harper itself is free, so paying for ours is a hard sell. | 4 | 1 | 2 | 3 | 4 | 3 | **17** |
| 7 | **Telugu/Hindi typing with AI rewrite** | Google Input Tools: 4M users, 3.7★ (CWS + chrome-stats ✓✓), free. Paid demand not found. | 3 | 2 | 1 | 3 | 4 | 4 | **17** |
| 8 | **Amazon.in / Flipkart price history** (earns through our `kalpalabs21-21` affiliate tag) | Buyhatke: 1M users, 5.0★ (8.2K ratings) ✓✓; Flipshope 100K; Keepa 5M; all free. Affiliate rules need disclosure, a user action and a real benefit. | 4 | 1 | 1 | 3 | 3 | 4 | **16** |
| 9 | **WhatsApp Web / Naukri helpers** | WA Web Plus: 2M users, 4.8★, $14.99–34.99/mo ✓✓, but WhatsApp's terms ban automation and warn of bans. Naukri helpers: under 100 users each, Naukri's terms ban crawling. Only read-only privacy features would be safe. | 3 | 3 | 3 | 3 | 1 | 3 | **16** |
| 10 | **PinVeil keypad as an extension** | An extension can't change a bank's or shop's own PIN pad. Putting our keypad into other sites' PIN fields means handling "authentication information" (sensitive data, extra review) and the site still gets the real PIN. PinVeil already works better as a web component sites embed (`08-microapps/pinveil`). | 1 | 4 | 2 | 3 | 2 | 3 | **15** |

**Not a new extension, but the cheapest win:** make Tab Lifeboat crash-proof (automatic backups) and add tab suspending. OneTab (2M users, 3.8★) and Session Buddy (1M, 3.3★) have "lost all my tabs" as their top complaint (11 of 25 two-star OneTab reviews on its Firefox page; 5 Reddit threads). It uses no new slot. Side note: Tab Lifeboat's $12 lifetime is far below lifetimes seen elsewhere ($40 Night Eye, $49–120 CSS Scan, $99 AI Toolbox).

**Avoid (rules or law):** IRCTC Tatkal automation (IRCTC added CAPTCHA against "automation software", PIB 2020); WhatsApp bulk sending; LinkedIn/Naukri auto-apply; ad blocking (uBlock Origin Lite is free with 23M users); GST invoice tools (4 and 32 users on CWS); VPNs; exam-cheating or AI-detector bypass tools.

## 4. Top 3 for Akhil to pick from

### Pick 1 · AI Chat Vault
- **Pitch:** "Every ChatGPT, Claude and Gemini chat in one searchable vault on your own computer, with folders and one-click export."
- **Price (proposal):** Free (3 folders, 10 exports a month); Pro **$4.99/mo or $39/yr**, lifetime $59; India **₹199/mo or ₹1,499/yr**. Below Superpower ($15/mo, $120/yr) and AI Toolbox ($9.99/mo, $99 lifetime), above single-site exporters ($1.99–5.88, Ext Watch survey), because it covers three AI sites.
- **First version needs:** a side panel that saves the open chat from chatgpt.com, claude.ai and gemini.google.com into folders and tags; search across all saved chats; export to Markdown, PDF and JSON; local storage with a backup file; host permissions for those three sites only; an in-extension consent screen; "not affiliated with OpenAI, Anthropic or Google" in the listing.
- **Reuses from Tab Lifeboat:** WXT + TypeScript setup, backup/restore, the Pro licence gate and the Razorpay/PayPal checkout pages.
- **Main risk:** the three sites change their pages often, so the reader breaks. Plan: keep page selectors in one file and test them weekly against saved pages.

### Pick 2 · Step-by-step guide maker
- **Pitch:** "Do a task once in Chrome and get a ready guide with screenshots, for one price, saved on your own computer."
- **Price (proposal):** Free (3 guides with a small Kalpa mark); Pro **$8/mo or $69/yr**, lifetime $99; India **₹299/mo or ₹2,499/yr**. Far under Scribe ($35/mo Pro Personal; $17/user/mo Team) and Tango (about $16–20/user/mo), because there is no team cloud.
- **First version needs:** a Record button (screen capture only after the user clicks, as Chrome requires); a screenshot and an auto-written line per click ("Click Save"); edit, reorder and blur steps; export to PDF, HTML and Markdown; everything stored locally. Buyers are trainers, support teams, teachers and IT staff: business users, who pay more (Ext Watch: $17–49).
- **Reuses:** WXT setup and checkout from Tab Lifeboat; possibly mimik (MIT) after a licence re-check.
- **Main risk:** the biggest build of the three (editor + export).

### Pick 3 · Study notes from YouTube lectures (for exam aspirants)
- **Pitch:** "Turn any YouTube class into short notes and practice questions in English, Telugu or Hindi, saved to your exam plan."
- **Price (proposal):** Free (3 videos a day); Pro **₹99/mo or ₹699/yr** in India, **$4.99/mo or $39/yr** abroad; free Pro month with any Kalpa exam kit. Below Eightify ($9.99/mo, $59.99/yr) and Glasp ($15/mo).
- **First version needs:** a side panel on YouTube watch pages; uses the video's captions; notes, key points and 10 practice questions; language choice (English, Telugu, Hindi); save to the exam-kit tracker; AI on Kalpa's free model router (disclosed, with consent), plus Chrome's built-in Summarizer when the user's computer supports it.
- **Main risks:** free AI models have rate limits (OpenRouter free: 20 requests a minute); YouTube's terms on captions must be read before building (not yet checked); a crowded global market, so the edge is Indian exams and languages.

**Runner-up if Akhil wants the fastest build:** #4 privacy blur (smallest build, lowest risk, PinVeil brand), but it's crowded and cheap ($1.50–4.99/mo).

## 5. What Akhil decides (no code until then)
1. Which one goes into slot 2: Pick 1, 2 or 3 (or another row).
2. Whether to also request more store slots (needed for a third extension).
3. Whether Tab Lifeboat gets the crash-proof + suspend upgrade first.

## Sources (all read 18–19 Dec 2026)
- bigideasdb.com/how-to-monetize-a-chrome-extension
- reddit.com/r/chrome_extensions/comments/1ymft4w · reddit.com/r/microsaas/comments/1sgj9kp
- dev.to/ktg0215/monetizing-chrome-extensions-with-freemium-real-numbers-from-7-paid-extensions-5cj
- ai-toolbox.co/pricing · spchatgpt.com/pricing · scribe.com/pricing · guidde.com/tool-comparison/camtasia-vs-tango-pricing-comparison-2026
- wave.co/compare/best-youtube-video-summarizers · opus.pro/blog/best-ai-video-summarizers · hokai.io/hub/tools/eightify · notelm.ai/blog/youtube-summary-chrome-extension · eightify.app · glasp.co/youtube-summary-vs-eightify
- contextblur.app/blog/best-chrome-extensions-screen-sharing · datablur.app/blog/blur-screen-guide · starterstory.com/ideas/chrome-extension/success-stories
- everbee.io/pricing · optimsy.com/en/compare/everbee
- extensionpay.com/articles/browser-extensions-make-money · gettoby.com/pricing · workona.com/pricing · nighteye.app/pricing · getcssscan.com
- chrome-stats.com/d/&lt;id&gt; pages and chromewebstore.google.com listings for OneTab, Session Buddy, Toby, Workona, Superpower, Scribe, Tango, Grammarly, LanguageTool, Google Input Tools, Buyhatke, Flipshope, Keepa, WA Web Plus, Simplify, Naukri helpers, TatkalMate, GST tools, uBlock Origin / Lite
- addons.mozilla.org/en-US/firefox/addon/onetab/reviews/?score=2 · 9to5google.com (Great Suspender removal, 4 Feb 2021)
- developer.chrome.com: docs/webstore/program-policies/policies · docs/webstore/program-policies/user-data-faq · docs/webstore/troubleshooting · docs/webstore/review-process · blog/cws-review-updates-2026 · blog/cws-policy-updates-2026 · blog/cws-policy-update-affiliate-ads-2025 · docs/extensions/develop/migrate/mv2-deprecation-timeline · docs/ai/built-in-apis · docs/ai/prompt-api
- whatsapp.com/legal/terms-of-service · pib.gov.in/PressReleasePage.aspx?PRID=1605236
- GitHub search API (public): topic:chrome-extension, topic:browser-extension, topic:manifest-v3, sorted by stars
