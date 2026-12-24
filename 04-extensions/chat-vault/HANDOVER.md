# AI Chat Vault · handover (19 Dec 2026, 16:00 IST)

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

## 2. Status on 22 Dec 2026 (resumed after the usage reset)
Done and pushed to draft PR 143:
1. ✅ Install, compile, lint: clean (`npm run compile`, `npm run lint`).
2. ✅ Vault page `entrypoints/vault/`: welcome + consent, search with chips, chats with bulk actions, chat reader (stars, tags, pin, exports), Starred, Code snippets, Prompts, Import + backups (locked backups are Pro), Settings with the privacy proof, Pro screen ("Opens soon" while `PAYMENTS_ON` is false), 6 sample chats.
3. ✅ Side panel `entrypoints/sidepanel/`: this tab's status, Save this chat, quick search, Open the full vault.
4. ✅ Icons `public/icon/*` drawn by `tools/icons.py` (Pillow; no browser needed).
5. ✅ Unit tests: 30 pass (one 1-in-64 flaky case fixed 22 Dec).
6. ✅ E2E `tests/e2e/vault.e2e.mjs` runs in real Chrome on GitHub (`.github/workflows/chat-vault.yml`); screenshots go to the branch `shots/chat-vault`. It found and we fixed: a result opened right after typing bounced back to search.
7. ✅ UX + launch-exposure check: `design/ux-check.md`.
8. ✅ Payments (off): `chatvault-month-in` ₹199/30 d, `chatvault-year-in` ₹1,499/365 d, `chatvault-month-intl` $4.99, `chatvault-year-intl` $39 in `00-hq/site/netlify/functions/_apps/catalog.json`, `on_sale: false`, `unlocks: chatvault`; a site test fails if any goes on sale by mistake; the site's 122 tests pass.

Left (need Akhil):
9. **Name:** final store name (clashes: "Chat Vault – AI Chat Backup & Export", "ChatVault"). OpenAI's brand rules bar "ChatGPT"/"GPT" in the name.
10. ✅ (22 Dec) Product page `00-hq/site/chat-vault/` (draft banner + noindex, out of the sitemap), privacy notice section `/privacy#chat-vault` (store privacy policy URL), terms/refund/delivery rows (legal pages v1.1), legal read `LEGAL-READ.md`. SEO, legal-page, design and site tap checks pass.
10a. **At launch (after his go):** remove the draft banner and noindex from `00-hq/site/chat-vault/index.html`, set the Add to Chrome button's href (marked `STORE-URL-PLACEHOLDER`) to the store listing and remove its "Coming soon" pill (24 Dec rebuild: the page is free-only, no prices; store text in `STORE-LISTING.md`), add the page to `sitemap.xml` and `llms.txt`, flip `PAYMENTS_ON` in `lib/pro.ts` and `on_sale` in the catalog (update the guard test), set PayPal keys for buyers abroad.
11. **Store upload (laptop):** slot 2 of 2 (Tab Lifeboat has slot 1); only after his "go".

## 3. What runs without Claude
- GitHub Actions can run steps 1, 5, 6, 7 once a workflow `chat-vault.yml` is added (copy `.github/workflows/tab-lifeboat-*.yml`: `npm ci`, compile, lint, test, e2e with `npx playwright install --with-deps chromium`).
- Steps 2–4 are code to write: the n8n/OpenRouter agents can draft them from this file, but a person or Claude must review before merge.
- Nothing deploys by itself: a Chrome Web Store upload and turning on payments both need Akhil.

## 4. Key facts (sources in PLAN.md and the research note)
- Rivals charge $2–15/month; multi-site organisers are small (Sortbase 10K, Echoes 9K, LLMnesia 2K users), single-site leaders are large (ChatGPT Exporter 200K, Superpower 100K).
- Top complaints about rivals: newsletter spam (18), breaks after site changes (~17), paywalls (~9), privacy fears (~9), slow pages (8), data loss (5).
- 2025 incidents: extensions with 8M+ and ~900K users sent people's AI chats to outside servers. Our pitch: no server, only the AI sites' permissions.
- Site terms: importing official exports is lowest risk; reading the open page on click is low–medium; never call private APIs or bulk-fetch history.

## Name (22 Dec 2026)
Akhil picked **SearchMyAIChats** on 22 Dec 2026 (adds up to 6 in Chaldean; US trademark search 0 results; no Chrome Web Store item; .com free on 22 Dec). Internal folder names, storage keys and the backup kind stay as before so old data and backups still work.

## Account sync (24 Dec 2026, opt-in, owner's "do both")
- Export files stay the default. Import screen, "Sync from your account (optional)": ChatGPT, Claude, Gemini, per-site switch,
  notice from `/mnt/project-files/searchmyaichats/sync-terms-2026-12-23.md` 6.2 (acceptance + date kept locally), runs only on
  "Sync now" in the site's open tab. DeepSeek/Grok: "not available yet" (connectors kept, off by policy). Perplexity/Copilot:
  never, no connector. Code: `lib/sync-policy.ts`, `lib/sync/`, `entrypoints/vault/views/import-account*.ts`.
- Kill switch: `00-hq/site/chat-vault/sync-policy.json` (CORS open, 5-minute cache; not deployed yet). Can only turn a
  site off or slow it; a site it doesn't name is off; no good list for 7 days pauses all.
- Sources and verified/unverified per site: `research/sync-endpoints-2026-12-23.md`. Before release: one live sync per
  site on a test account, and run `tests/e2e/sync.e2e.mjs` once on GitHub (it can't run in the build sandbox).
