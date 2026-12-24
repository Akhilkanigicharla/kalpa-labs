# SearchMyAIChats: does it do what it claims? (23 Dec 2026)

Akhil asked: "are you really able to do what you are claiming". Every promise on the product page
(`00-hq/site/chat-vault/`), in the store text (manifest description) and on the extension's own screens was checked.

How:
- **Real Chrome test.** `tests/e2e/claims.e2e.mjs` runs in a real Chromium with the built extension loaded, on GitHub's
  runner, on every pull request. It writes `design/claims-report.json`.
- **Stand-in pages.** Each AI site is a stand-in page shaped like that site's current markup. We can't sign in to the
  real sites from here, so a real signed-in page could still differ. That last check is by hand (see Open below).
- **Code read.** Every network call goes through `lib/net.ts`. The extension's page rules (CSP) allow only
  kalpalabs.dpdns.org, googleapis.com and huggingface.co, and each needs the person to allow it first.

| Claim (product page / store) | Result | Evidence |
|---|---|---|
| Saves chats from ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity, Copilot | Works on stand-in pages; live pages unconfirmed | 7 of 7 saved with the right roles in 4–5 ms; chat.openai.com too |
| ChatGPT reading still matches the live site | **Was at risk, fixed** | Another maintained exporter (MIT) reports chatgpt.com rebuilt its chat page in Nov 2026. We added the new layout and skip hidden older chats. Not yet seen on a signed-in page |
| Claude, Gemini, DeepSeek, Grok, Perplexity, Copilot markup matches today | Matches (other exporters' current code, Dec 2026) | We now drop thinking blocks and screen-reader labels too |
| Save in one click, side panel, Alt+Shift+S | Works | Same message path tested; the button appears after consent |
| Auto-save for the sites you choose | Works | Saved about 5 s after the reply stopped changing. Off by default |
| Reads nothing before you say yes | Works | A save before consent stored nothing |
| Never changes your chats on the AI site | Works | The page's HTML is identical before and after a save, on all 7 sites |
| Won't slow down the AI sites | Works | A 600-message chat was read in 62 ms, and only on save |
| Find any answer in a second | Works | 5,010 chats: 273–275 ms per search |
| Forgives small typos | Works | "pomegranatwolf" found "pomegranatewolf" |
| Search by site ("sql from deepseek") | Works | Only the DeepSeek SQL chat came back |
| Export as Markdown, JSON, printable page | Works | Code kept in Markdown; the JSON parses; the print page opens |
| Import official export files | Works for ChatGPT (5,000 chats in 2–3 s); Claude, Gemini and Grok readers unit-tested | **Reworded:** DeepSeek removed from the list, because no official DeepSeek export could be confirmed |
| Stays in your browser; no Kalpa Labs server, no analytics | Works | 0 network requests during the whole run. Code: no analytics, no trackers |
| No remote code | Works | The page rules allow only the extension's own scripts |
| Pro check sends only the payment ID | True in code (payments are off) | `lib/pro.ts` |
| Delete everything in Settings | Works | The button is there and labelled |
| (not stated before) "Match meaning" downloads a model | **Added to the page** (superseded 24 Dec: the model is now about 123 MB, see below) | Off until turned on; one download from Hugging Face, after Chrome asks |

## Site terms (read 23 Dec 2026; an AI read, not a lawyer's opinion)
Six of the seven sites ban automatic copying or extraction of content in their terms: OpenAI, Anthropic, DeepSeek, xAI,
Perplexity and Microsoft. Google's ban covers only crawlers that ignore robots.txt. A save that the person clicks for
their own chat is the gentlest case, but it isn't named as allowed anywhere.
- Perplexity is the highest risk: its terms bar copying outputs beyond the browser cache, and new terms start 1 Jan 2027.
- Copilot and Grok are medium-high.
- Importing the sites' own export files is low risk everywhere.

## Open
1. Save one real chat on each of the 7 sites from a signed-in account, and check that the saved chat matches the page.
   No test page can prove this.
2. Decide whether to keep auto-save offered on Perplexity, Copilot and Grok, given their terms.
3. Get a lawyer's read of the terms risk before Pro goes on sale.

## 23 Dec 2026, later: making the claims real (Akhil: "make it happen … chats need to connect to links")

Two ways in that copy no AI page were added, so a buyer can get every chat, searchable, each linking back to where it lives.

| Site | Official export file (with words) | Link back from an export | Browser-history list (title + link) |
|---|---|---|---|
| ChatGPT | Settings › Data controls › Export data; zip by email, link lasts 24 h, needs sign-in. Split files (conversations-000.json…) read | Exact chat: chatgpt.com/c/<id> | Yes, chat title |
| Claude | Settings › Privacy › Export data (computer); email link 24 h, may work once; a small manifest.json is explained | Exact chat: claude.ai/chat/<uuid> | Yes, chat title |
| Gemini | Google Takeout › My Activity › Gemini Apps; HTML (default) and JSON both read | Exact chat only when the file carries titleUrl; otherwise gemini.google.com/app | Yes, but the tab says only "Gemini", so named by date |
| DeepSeek | Settings › Data › Export data | Exact chat: chat.deepseek.com/a/chat/s/<id> | Yes, chat title |
| Grok | accounts.x.ai/data › Download account data | Exact chat: grok.com/c/<id> | Yes, chat title |
| Perplexity | perplexity.ai/account/details › Export my data (email) | perplexity.ai/search/<first entry uuid> (one source; check on a real export) | Yes, words from the address |
| Copilot | account.microsoft.com/privacy › Copilot › Export all activity history (CSV, no email) | copilot.microsoft.com (the CSV has no chat id) | Yes, but generic tab title, so named by date |

Decisions, with the research behind them (three sources each where they exist):
- **Gmail route: not built.** Reading the "export ready" email needs gmail.readonly, a Google restricted scope: Google verification, likely a yearly CASA security assessment (TAC Security from about $540), and Google's Gmail policy lists no allowed use that fits ("export email on a one-time or manual basis" is named as not allowed). It also saves nothing: ChatGPT's and Claude's download links only work while signed in to that AI site (help.openai.com 7260999; support.claude.com 9450526). The import screen instead links each site's export page and opens the file chooser in Downloads.
- **History list: built, optional.** `history` is an optional permission asked on a button press (Chrome warns "Read and change your browsing history on all signed-in devices"). Only addresses and tab titles of the 7 sites are kept; no site is contacted, so the sites' bans on scraping or automated access to their services aren't touched. Chrome keeps ~90 days; links found stay in the vault, and Chrome start and each visit add new ones. Store listing must describe it (Chrome Web Store Limited Use).
- **Saving on visit:** still off by default; turning it on now names that site's terms first (all but Gemini).

Tests: tests/exports.test.ts (2026-shaped export files from MIT/Apache repos, credited in tests/fixtures/exports/README.md, one a real cleaned ChatGPT export), tests/history.test.ts, and tests/e2e/routes.e2e.mjs in real Chrome (history list from real Chrome history, all 7 exports in one go, merge with a history link, search, auto-save warning, removal, no network).

Still open: one real export per site from a real account (Akhil's or a test account) to confirm Gemini's titleUrl, Perplexity's link rule and Grok's delivery; real signed-in tab titles per site.

## 24 Dec 2026: product page and store listing rebuilt so every claim is proven

The product page (`00-hq/site/chat-vault/`), the store listing (`STORE-LISTING.md`, with a sentence-by-sentence claims
table), the manifest summary and the privacy notice (`/privacy#chat-vault`, version 1.2) were rewritten from the facts
measured in CI on 24 Dec 2026. What changed in the claims, and why:

| Claim | Now | Evidence and honest limits |
|---|---|---|
| DeepSeek in the import list | **Kept, with a note** | The 23 Dec audit removed it because no official DeepSeek export could be confirmed. DeepSeek offers Settings › Data › Export data (one third-party guide, Sep 2026, in the legal read 2.4), and our reader passes 2026-shaped test files (`tests/exports.test.ts`, `routes.e2e.mjs`). Still not checked against a real DeepSeek export file; the page does not claim more than "import its export file". |
| Perplexity export file | **Page and listing say "no export file"** (owner's brief) | The legal read found no self-serve export (single source). The code still reads a Perplexity-shaped file (`lib/importers.ts`) and the Import screen still shows Perplexity export steps (`lib/export-guides.ts`) and "Import its export file instead" in the sync card. **Open:** make the app match (hide the Perplexity export steps) or confirm a real export and change the page. |
| Optional account sync (ChatGPT, Claude, Gemini) | **Added**, worded as "optional, on your click" | Off by default, per site, after the notice; runs only on Sync now; one request at a time, 2.5 s apart (Claude 4 s) plus jitter; at most 300 chats a site a day; stops on sign-in, check page or unexpected answer (`tests/sync*.test.ts`). **Not yet run on a real signed-in account, and `tests/e2e/sync.e2e.mjs` has not run on GitHub yet.** Never described as automatic, as cloud sync or as tested live. DeepSeek and Grok: "not yet"; Perplexity and Copilot: no. |
| Meaning search | **Proven in real Chrome** | `tests/e2e/meaning.e2e.mjs` downloads the pinned model (IBM Granite Embedding 97M, Apache-2.0, 123,173,845 bytes, SHA-256 checked) on GitHub's runner and finds the sourdough chat for "bread recipe". The size on every page is "about 123 MB". The in-app Privacy line still said "about 23 MB"; fixed to read `MODEL_MB` (`lib/access.ts`). |
| Meaning search quality | **Stated without a percentage** | CI step "Search quality" (`scripts/eval-search.ts`): top 3 for 11 of 12 questions phrased without the chat's words in most runs, words alone 6 of 12. **The eval is flaky** (the count varies from run to run), so pages say only "finds chats by meaning, even when you don't remember the words". |
| Search speed | **"Results appear as you type", about 20 ms per key with 5,000 chats** | `keys.e2e.mjs` (median per key, 5,000 chats). The older "273-275 ms per search" row above was a different measure (whole-history search in the claims run). |
| Import speed | **5,000-chat ChatGPT export in about 5.5 s; re-import skips duplicates** | `claims.e2e.mjs`; `tests/import-flow.test.ts`. The 12 MB Takeout zip (about 11 ms CPU, `tests/import-files.test.ts`) is said only as "a fraction of a second" where used. |
| Auto-save on visit | **Not advertised** | It exists (off by default, per site, names the site's terms first; `routes.e2e.mjs`). It is disclosed in the privacy notice and the FAQ "Will it slow down the AI sites?", but not sold as a feature. |
| Prices and Pro | **Removed from the page, listing and catalog text** | `PAYMENTS_ON = false`. The catalog offers keep their amounts (guarded by `app-pay.test.mjs`) with `on_sale: false`; their customer-facing text now says the extension is free. |
| "Private" | **No absolutes** | Pages list the three network uses (model download, sync to the AI site, the on/off list) instead of "100% private". |
