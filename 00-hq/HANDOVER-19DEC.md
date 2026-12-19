# Handover, 19 Dec 2026

## AI Chat Vault

Full handover: `04-extensions/chat-vault/HANDOVER.md`. Feature plan: `04-extensions/chat-vault/PLAN.md`. Research: `04-extensions/research/next-extensions-2026-12-19.md`. Branch `research/next-extensions-2026-12-19`, draft PR 143 (not merged). Core code (site readers, importers, search, export, encryption, Pro off) is written but not yet compiled or tested; next: vault screens, side panel, icons, tests, then Akhil's go.

Akhil picked AI Chat Vault on 19 Dec 2026 ("focus on this … include all the best features … build it money worthable"). Claude usage ran low mid-build, so this file says exactly what exists, what is left, and in what order. **Nothing is on the Chrome Web Store, nothing is public, payments are off** (root CLAUDE.md rule 9).

## 1. What is done (in this branch, `research/next-extensions-2026-12-19`, draft PR 143)
| Part | File | State |
|---|---|---|
| Market research and ranking (10 ideas, top 3) | `04-extensions/research/next-extensions-2026-12-19.md` | done |
| Feature plan, Free vs Pro, prices, risk read of each site's terms | `04-extensions/chat-vault/PLAN.md` | done |
| Manifest: only 9 AI-site hosts, storage, unlimitedStorage, sidePanel; Kalpa site optional | `wxt.config.ts`, `lib/hosts.ts` | written, not yet built |
| Data model, message keys, merge of repeated saves (keeps stars, no duplicates) | `lib/model.ts` | written |
| Page → Markdown (code, lists, tables, links), code language detection | `lib/md.ts` | written |
| Readers for 7 sites (ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity, Copilot), newest markup first + fallbacks | `lib/sites.ts` | written; never tested on the live sites (we can't log in) |
| Importers for official exports: ChatGPT, Claude, Gemini (Takeout), DeepSeek, Grok, Perplexity (beta); json or zip | `lib/importers.ts` | written |
| Vault database (IndexedDB): save/merge, folders, prompts, trash with Undo, backup dump/restore | `lib/db.ts` | written |
| Search: BM25 + typo + prefix (MiniSearch), filters read from the query ("from claude last week with code"), snippets | `lib/search.ts` | written |
| Exports: Markdown with front-matter, JSON, printable page (PDF made locally), Obsidian zip | `lib/export.ts` | written |
| Smart tags (TF-IDF, local) | `lib/tags.ts` | written |
| Passphrase-locked backups (AES-256-GCM, PBKDF2 600k) | `lib/crypto.ts` | written |
| Pro: offers, free limits, restore by payment id, daily re-check; `PAYMENTS_ON = false` | `lib/pro.ts` | written, switched off |
| Settings (consent, auto-save per site, page button) | `lib/settings.ts` | written |
| Page reader + Save button + auto-save (opt-in) | `entrypoints/content.ts` | written |
| Background: save handler with input checks, side panel, Alt+Shift+S shortcut, trash cleanup | `entrypoints/background.ts` | written |

## 2. What is left, in order (each step: build → test → tick)
1. **Install and compile:** `cd 04-extensions/chat-vault && npm ci && npm run compile && npm run lint`. Fix type errors (none run yet).
2. **Vault page** `entrypoints/vault/` (index.html, main.ts, style.css using `assets/tokens.css`, Anek Latin + Rozha One, `public/tap.js`): welcome + consent screen (`#welcome`), search box with chips (Ctrl+K), results with prompt + answer + date + site + "Open original", chat reader with star per answer, folders, tags, pin, bulk select with Undo, Starred answers, Code snippets, Prompts, Import (file picker, several files), Backup/restore (plain; Pro: locked), Settings & privacy proof page, Pro card ("opens soon" while `PAYMENTS_ON` is false), demo vault button (`lib/demo.ts`, 6 sample chats). Follow `00-hq/design/UX-PATTERNS.md` (20) and fill `design/ux-check.md`.
3. **Side panel** `entrypoints/sidepanel/`: "Save this chat" (sends `save-here` to the tab), quick search, "Open vault".
4. **Icons**: `public/icon/{16,32,48,96,128}.png` (a vault/leaf mark in Kalpa green); `tools/icons.mjs` renders an SVG with Playwright.
5. **Unit tests** `tests/*.test.ts` (vitest + happy-dom + fake-indexeddb): fixture HTML per site (from the selectors in research), every importer with a small sample of each format, merge, query parser (dates, sites, code), search ranking, exports, zip, crypto round trip + wrong passphrase, pro state.
6. **E2E** `tests/e2e/vault.e2e.mjs` (Playwright `launchPersistentContext` + `--load-extension`; `context.route` serves a fake `https://chatgpt.com/c/test` page): consent → save from page → search → open → export → delete + Undo; screenshots at 1280 px and 390 px, light + dark.
7. **Kalpa checks:** `python3 00-hq/tools/eng_check.py b4 --md` (no FAIL), `node 00-hq/design/polishcheck.mjs`, 20 UX rows, the 10 "normal user" tests.
8. **Payments (off):** add `chatvault-month-in` ₹199/30 days, `chatvault-year-in` ₹1,499/365, `chatvault-month-intl` $4.99, `chatvault-year-intl` $39 to `00-hq/site/netlify/functions/_apps/catalog.json` with `"on_sale": false`, `"unlocks": "chatvault"`; run the site's pay tests. Turn on only after Akhil's "go" and his PayPal keys.
9. **Store (Akhil, laptop):** pick the final name (clashes: "Chat Vault – AI Chat Backup & Export", "ChatVault"); the store gives 2 slots and Tab Lifeboat uses 1, so this fills slot 2; privacy policy page; upload only after his "go".

## 3. What runs without Claude
- GitHub Actions can run steps 1, 5, 6, 7 once a workflow `chat-vault.yml` is added (copy `.github/workflows/tab-lifeboat-*.yml`: `npm ci`, compile, lint, test, e2e with `npx playwright install --with-deps chromium`).
- Steps 2–4 are code to write: the n8n/OpenRouter agents can draft them from this file, but a person or Claude must review before merge.
- Nothing deploys by itself: a Chrome Web Store upload and turning on payments both need Akhil.

## 4. Key facts (sources in PLAN.md and the research note)
- Rivals charge $2–15/month; multi-site organisers are small (Sortbase 10K, Echoes 9K, LLMnesia 2K users), single-site leaders are large (ChatGPT Exporter 200K, Superpower 100K).
- Top complaints about rivals: newsletter spam (18), breaks after site changes (~17), paywalls (~9), privacy fears (~9), slow pages (8), data loss (5).
- 2025 incidents: extensions with 8M+ and ~900K users sent people's AI chats to outside servers. Our pitch: no server, only the AI sites' permissions.
- Site terms: importing official exports is lowest risk; reading the open page on click is low–medium; never call private APIs or bulk-fetch history.
