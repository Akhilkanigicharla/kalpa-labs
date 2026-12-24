# SearchMyAIChats (working name) · feature plan, 19 Dec 2026

Akhil, 19 Dec 2026: "Ai chat vault focus on this and include all the best features out there add some more go through and read research papers … build it money worthable." Picked from the ranking in `../research/next-extensions-2026-12-19.md`. Full research: `research/` in this folder.

**Status:** v0.1 built and tested in this repo. NOT on the Chrome Web Store and not public (root CLAUDE.md rule 9). Payments are wired but switched off.

## Who it is for, in one line
People who use ChatGPT, Claude, Gemini and other AI chats every day and can't find that answer or code snippet from last month.

## Why people will pay (data, see research/)
- Rivals already charge **$2–15 a month** (Superpower $15/mo or $120/yr; AI Toolbox $9.99/mo per AI; Echoes $3.99/mo; LLMnesia £8/mo; AI Exporter $3.88–5.88/mo).
- The big ones cover **one site** (ChatGPT Exporter 200K users, Superpower 100K). Multi-site organisers are small (Sortbase 10K, Echoes 9K, LLMnesia 2K). Cross-site search is free only in LLMnesia and paid-only in AI Toolbox.
- Top complaints about rivals: newsletter spam and pinned tabs (18, Superpower), breaks after site changes (~17), slow pages (8), aggressive paywalls (~9), privacy fears (~9), data loss (5).
- Privacy is a real worry: in 2025, extensions with 8M+ users (Urban VPN family) and ~900K users (two fake AI sidebars) were caught sending people's AI chats to outside servers (The Register, Malwarebytes, OX Security, The Hacker News).
- HCI research (arXiv 2612.08625, Dec 2026): people re-find old answers by search, scrolling and remembered dates; they rated re-finding 2.5/5; they never rename auto titles; they want natural-language search with filters taken from the query, previews with the prompt and nearby messages, and a jump back to the original chat. Older studies (cited in arXiv 2608.12888): search and threading beat elaborate folders.

## The promise (what makes it Kalpa's)
1. **One search box for 7 AI sites**: ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity, Copilot.
2. **Private by design**: no Kalpa server ever sees a chat. Permissions only for those 7 sites (never "all websites", never "tabs"). No remote code, no analytics, no newsletter, no pinned tabs.
3. **Never lose a chat**: save as you go, import the official export files, and keep a backup file (Pro: locked with your own passphrase).

## Features

| Feature | Free | Pro | Rivals that have it | Source of the idea |
|---|---|---|---|---|
| Save the open chat with one click, a keyboard shortcut or the side panel | ✅ | ✅ | most | must-have |
| Auto-save chats on sites you choose (off until you turn it on, per site) | ✅ | ✅ | some | backup wish (Reddit) |
| Import official exports: ChatGPT, Claude, Gemini (Takeout), DeepSeek, Grok, Perplexity (beta); zip or json, several files at once | ✅ | ✅ | few | lowest-risk way to bring in history (site terms) |
| **One search across all sites** with BM25 ranking, typo tolerance and prefix match | ✅ | ✅ | LLMnesia; AI Toolbox paid | papers: BM25 is a strong base (BEIR) |
| **Smart filters read from the query**: `claude`, `code`, `today`, `last week`, `in March`… become removable chips | ✅ | ✅ | none seen | arXiv 2612.08625 |
| Results show the prompt, the answer, the date and the site, with **Open original** | ✅ | ✅ | rare | arXiv 2612.08625 |
| Folders and tags | 5 folders | unlimited | most (caps of 2–5 common) | must-have |
| Pin chats; **star single answers** (Saved answers view) | ✅ | ✅ | pins common; answer stars rare | users save answers outside (arXiv 2612.08625) |
| Export one chat: Markdown, JSON, printable page / PDF made on your computer | ✅ | ✅ | most (PDF often on a server or 3 a day) | must-have; privacy |
| **Code snippet library**: every code block from every chat, searchable by language, one-click copy | 10 newest | ✅ | none seen | Reddit: "can't find that function" |
| **Smart tags**: suggested topic tags worked out on your computer | — | ✅ | AI Toolbox | KeyBERT / TF-IDF papers |
| **Export everything for Obsidian/Notes**: a zip of Markdown files with front-matter, folders kept | — | ✅ | none seen | r/ObsidianMD (5 threads) |
| Prompt library (save, search, copy) | 10 prompts | unlimited | 7 rivals | arXiv 2610.26485 |
| Backup file and restore | plain file | **locked with your passphrase** (AES-256-GCM, PBKDF2 600,000 rounds, OWASP) | few | data-loss complaints |
| Bulk select: move, tag, export, delete (with Undo) | ✅ | ✅ | some | UX pattern 10 |
| Privacy proof page: what it can read, what it never sends | ✅ | ✅ | none seen | privacy incidents |
| Demo vault (sample chats) to try before saving anything | ✅ | ✅ | none seen | onboarding |
| Light and dark, keyboard shortcuts (Ctrl+K search, ? help) | ✅ | ✅ | most | UX patterns 3, 13 |

### Next (v0.2+, written down so nothing is promised early)
- **Meaning search** (finds "fix login bug" when the chat said "auth error"): on-device model all-MiniLM-L6-v2 (Apache-2.0, 23 MB int8) mixed with keyword search by Reciprocal Rank Fusion (k=60, Cormack 2009). Optional download; multilingual-e5-small (MIT, 118 MB, has Hindi and Telugu) for Indian languages.
- Encrypted sync through the user's own Google Drive app folder (`drive.appdata` scope, reusing Tab Lifeboat's Drive code); needs Akhil's Google OAuth client id.
- Summaries with Chrome's built-in Summarizer where the computer supports it (desktop, 16 GB RAM or 4 GB+ GPU; English and 4 other languages only).
- Hindi and Telugu screens.
- Firefox and Edge builds.

## Prices (Akhil said yes 22 Dec 2026)
| Plan | India (Razorpay) | Abroad (PayPal) | Why |
|---|---|---|---|
| Monthly | ₹199 | — | Under Superpower ($15) and AI Toolbox ($9.99 per AI), near Echoes ($3.99) and AI Exporter ($3.88–5.88), and covers 7 sites |
| Yearly | ₹1,499 | — | About 2 months free; Echoes $49.99/yr, Superpower $120/yr |
| For life | — | $9.99 once | Worldwide pass (00-hq/worldwide-readiness.md §3): ChatExports $10 once, ChatGPT Exporter $19.99 lifetime, ChatShelf $20 once |

Abroad, Pro is one payment for life ($9.99, Akhil's yes 22 Dec 2026), matching what rivals charge there; India keeps monthly and yearly. The free plan is useful on its own: saving, searching and single exports never stop working, and Pro ending deletes nothing.

## How each site is read (risk, from the site terms read 19 Dec 2026)
1. **Import the official export file**: lowest risk; the user owns their chats on every site's terms (OpenAI and Anthropic assign Output to the user).
2. **Save the chat on screen when the user clicks**: low to medium; reads only the page they are looking at, sends nothing to the AI site, no extra requests.
3. **Auto-save** (opt-in per site): same reading, only when the user has the chat open.
4. Never: private APIs, bulk fetching of all history, or anything that sends requests to the AI sites.

Name: "SearchMyAIChats" is a working name. Products called "Chat Vault – AI Chat Backup & Export" (112 users) and "ChatVault" (31 users) already exist, so Akhil picks the final name before the store. OpenAI's brand rules ban "ChatGPT"/"GPT" in the product name; the description can say "works with ChatGPT, Claude, Gemini…".
