# SearchMyAIChats: Chrome Web Store listing (draft, 24 Dec 2026)

Ready to paste into the Chrome Web Store Developer Dashboard when Akhil says go. Nothing is uploaded or published yet.
Every sentence below is mapped to its proof in the claims table at the end. Rules followed: plain words for a worldwide
reader; the AI sites' names only to say which sites it works with (Chrome Web Store spam and impersonation policies);
no user counts, reviews, ratings, prices or "Pro" (payments are off, `PAYMENTS_ON = false` in `lib/pro.ts`).

## 1. Store listing tab

| Field | Text |
|---|---|
| Name (from the manifest, `lib/brand.ts`) | SearchMyAIChats |
| Short description / summary (the manifest `description` in `wxt.config.ts`; 125 of 132 characters) | Save and search your AI chats from ChatGPT, Claude, Gemini and 4 more sites, by words or meaning. Kept in your browser. Free. |
| Category | Productivity › Tools |
| Language | English |
| Homepage URL | https://kalpalabs.dpdns.org/chat-vault/ |
| Support URL | mailto:hustlerlobo29@gmail.com (the Kalpa Labs support address) |
| Privacy policy URL | https://kalpalabs.dpdns.org/privacy#chat-vault |
| Mature content | No |

### Full description (2024 characters)

```
Keep the AI chats you choose in your own browser, and find any answer again.

WORKS WITH 7 AI SITES
ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity and Microsoft Copilot. No other sites.

BRING YOUR CHATS IN
• Save the chat you're viewing: one click, the side panel, or Alt+Shift+S.
• Import each site's own export file: ChatGPT, Claude, Gemini (Google Takeout), DeepSeek, Grok and Copilot. Re-importing skips chats you already have. Perplexity has no export file, so save its threads as you view them.
• Optional account sync for ChatGPT, Claude and Gemini: off by default, turned on per site after a short notice. It runs only when you press Sync now, slowly, and keeps chats on this device. These sites' terms limit automated access, so sync may carry some risk to your account; the export file is recommended.

FIND IT AGAIN
• Search by words: exact words, the start of a word, or a small typo. Results appear as you type.
• Optional meaning search finds chats by what they meant, even when you don't remember the words. Its model (about 123 MB, for 50+ languages incl. Hindi and Telugu) downloads once from Hugging Face when you turn it on and runs on your computer.
• Jump to the exact message, or open the original chat on its site.
• Search from the address bar (type ai and a space) or by keyboard: Ctrl/Cmd+K, arrows, Enter, Esc, Alt+1 to 7, ? for all shortcuts.
• Export a chat as Markdown, JSON or a printable page.

PRIVACY
• Your chats are stored in your browser on your computer. No account, no analytics, no ads. Kalpa Labs never receives your chats.
• It goes online only for features you turn on: the meaning-search download, account sync with the AI site you're signed in to, and a small on/off list of sync sites from kalpalabs.dpdns.org that carries nothing about you.
• The in-app Privacy screen lists every permission it has.
• Delete everything any time in Settings.

Free.

Made by Kalpa Labs. Not affiliated with or endorsed by OpenAI, Anthropic, Google, DeepSeek, xAI, Perplexity or Microsoft.
```

## 2. Privacy practices tab

### Single purpose
SearchMyAIChats lets a person keep their own chats from seven named AI chat sites (ChatGPT, Claude, Gemini, DeepSeek,
Grok, Perplexity, Copilot) in a private archive inside their browser, and search them. Every feature serves that one
purpose: the ways chats come in (save the open chat, import the site's export file, optional account sync, the optional
list of chat links from browser history), the ways to find them (word search, optional on-device meaning search, address
bar keyword, side panel) and the ways to take one out (export, backup file, delete).

### Permission justifications (one per entry in the manifest)

| Permission | Justification |
|---|---|
| `storage` | Keeps the person's settings: the one-time consent, per-site switches (auto-save, account sync, when sync was accepted and last run), the cached sync on/off list and UI choices. |
| `unlimitedStorage` | The saved chats live in this browser's IndexedDB for the extension. A vault of thousands of chats can be large; this stops Chrome from clearing it to free space. |
| `sidePanel` | Shows the side panel beside the AI chat: save this chat, quick search, open the full vault. |
| `offscreen` | Optional meaning search runs a small language model in a web worker. One hidden offscreen document (reason WORKERS) holds that worker so every vault tab shares one copy of the model instead of loading it per tab. Nothing runs there until the person turns meaning search on. |
| `history` (optional, asked only when the person presses "Find chats I've opened") | Lists the AI chats the person has opened in this browser, by title and link, so they can find a chat before its export file arrives. Only addresses and tab titles of chat pages on the seven sites are kept; nothing else from history is read into the vault, and no site is contacted. |
| Host `https://chatgpt.com/*`, `https://chat.openai.com/*` | The content script reads the open ChatGPT chat when the person saves it (after the one-time consent) and adds the small Save button. If the person turns on account sync for ChatGPT and presses Sync now, it reads their own chat list and chats from the same site with their existing sign-in. |
| Host `https://claude.ai/*` | Same as ChatGPT: save the open chat; optional account sync on Sync now. |
| Host `https://gemini.google.com/*` | Same as ChatGPT: save the open chat; optional account sync on Sync now. |
| Host `https://chat.deepseek.com/*` | Save the open DeepSeek chat when the person saves it, and the Save button. No account sync for this site. |
| Host `https://grok.com/*` | Save the open Grok chat when the person saves it, and the Save button. No account sync for this site. |
| Host `https://www.perplexity.ai/*` | Save the open Perplexity thread when the person saves it, and the Save button. No account sync for this site. |
| Host `https://copilot.microsoft.com/*`, `https://www.copilot.com/*` | Save the open Copilot chat when the person saves it, and the Save button (Copilot uses both addresses). No account sync for this site. |
| Optional host `https://kalpalabs.dpdns.org/*` | Reserved for checking a paid pass by its payment ID. Payments are off, so this version never asks for it. **Recommendation: remove it from `optional_host_permissions` for the first upload** (a reviewer may ask why an unused permission is declared) and add it back with Pro. The sync on/off list does not need it: that file is served with open CORS headers and is read without any host permission. |
| Remote code | **No.** All scripts ship in the package (`script-src 'self' 'wasm-unsafe-eval'`, the WebAssembly runtime for the model is bundled in `public/ort`). The meaning-search download is model data (ONNX weights and tokenizer files) from one pinned Hugging Face commit, each file checked against its SHA-256 (`lib/semantic.ts`) and run by the bundled runtime. The sync on/off list is a small JSON data file that can only switch a site off or slow it down (`lib/sync-policy.ts`, a remote configuration the program policies allow). |

### Data usage (the Dashboard checkboxes)

Declare these, because the policy counts data kept only on the device too (User Data FAQ 3) and "clipping or scraping
content from a website that the user visits" as handling (FAQ 2):

| Data type | Declare | What and why |
|---|---|---|
| Personal communications | Yes | The chats the person saves, imports or syncs (their own messages and the AI's replies). Stored only in this browser. |
| Website content | Yes | The text of the AI chat page the person saves. |
| Web history | Yes | Only if the person uses "Find chats I've opened": addresses and tab titles of chat pages on the seven sites. |
| Authentication information | Yes (cautious choice) | Account sync uses the person's existing sign-in on that AI site: the site's own cookies, and for ChatGPT the session token the site's page itself uses, held in memory for one run and never stored or sent anywhere else. Declaring it is the honest reading of "authentication cookies" in FAQ 4. |
| Personally identifiable information, Health, Financial and payment, Location, User activity | No | Not collected. (Financial and payment information must be added when Pro opens, because the Pro check sends a payment ID.) |

### Certifications (tick all three; each is true of the code)
- I do not sell or transfer user data to third parties, outside of the approved use cases. (No chat or other user data leaves the device; `lib/net.ts` is the only network path, and the e2e runs record zero requests during save, import, search and export.)
- I do not use or transfer user data for purposes that are unrelated to my item's single purpose.
- I do not use or transfer user data to determine creditworthiness or for lending purposes.
- Limited Use: no person at Kalpa Labs can read user data (it never reaches us); no ads; no AI training.

### Not-affiliated line (in the description, on the product page and in the in-app sync notice)
Made by Kalpa Labs. Not affiliated with or endorsed by OpenAI, Anthropic, Google, DeepSeek, xAI, Perplexity or Microsoft.
Do not use any AI company's logo in the icon, screenshots or promo images.

## 3. Screenshots (1280x800, light, sample chats only, never a real account)

Drafts made 24 Dec 2026 from the built vault page with its 6 sample chats (`/home/claude/rebuild-shots/f/app/store-*.png`).
Re-take them from a real extension install before upload, with the same screens:

1. **Search results**: type `refund email`; one Claude chat, both words marked, site filter chips, "2 ms" line.
2. **Search with a site filter**: type `sql from deepseek`; only the DeepSeek SQL chat, with the DeepSeek chip on.
3. **A chat opened at the matching message**: Enter on the first result; "Match 1 of 2" bar and the marked words.
4. **Import screen**: the drop zone, "Which AIs do you use?" and the optional account sync card with all three switches off.
5. **Privacy screen**: the "What SearchMyAIChats can see" panel read from the manifest, and "0 bytes of your chats sent anywhere".
6. (Optional, needs the real model) **Meaning search on**: the meaning card after the download, with a query whose words aren't in the chat (`bread recipe` finding the sourdough chat), as captured by `tests/e2e/meaning.e2e.mjs`.

Small promo tile (440x280) and marquee (1400x560): reuse `00-hq/site/chat-vault/media/og.png` layout (white, blue
accent, the search card). No device frames with other companies' logos.

## 4. Claims table: every listing sentence and its proof

CI = `.github/workflows/chat-vault.yml`, real Chromium with the built extension, run on every pull request.
"Stand-in pages" = the AI sites are simulated by pages shaped like each site's current markup; no test signs in to a real site.

| Sentence in the listing | Proof |
|---|---|
| Works with 7 AI sites: ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity, Copilot; no other sites | Manifest `host_permissions` (`lib/hosts.ts`); `tests/e2e/claims.e2e.mjs` "Saves a chat from <site>" for all 7 (stand-in pages) |
| Save the chat you're viewing: one click, side panel, Alt+Shift+S | `claims.e2e.mjs` (Save button path); `wxt.config.ts` `commands.save-chat`; CLAIMS-AUDIT row "Save in one click, side panel, Alt+Shift+S" |
| Import each site's own export file (ChatGPT, Claude, Gemini/Takeout, DeepSeek, Grok, Copilot) | `tests/exports.test.ts` (2026-shaped export files), `tests/e2e/routes.e2e.mjs` "Exports: one go brings in all 7 sites' files", `claims.e2e.mjs` "Imports an official ChatGPT export of 5,000 chats" (about 5.5 s on 24 Dec 2026), `tests/import-files.test.ts` (12 MB Takeout zip read in about 11 ms CPU time) |
| Re-importing skips chats you already have | `tests/import-flow.test.ts` "the same export twice: nothing new, nothing doubled" |
| Perplexity has no export file | Owner's brief (24 Dec 2026) and the legal read `sync-terms-2026-12-23.md` 2.6 (no self-serve export found). Note: the code still reads a Perplexity-shaped file (`lib/importers.ts`), see CLAIMS-AUDIT |
| Optional account sync for ChatGPT, Claude and Gemini, off by default, per site, after a notice | `lib/sync-policy.ts` `BUNDLED`; `entrypoints/vault/views/import-account.ts` and `import-notice.ts`; `tests/sync-policy.test.ts`, `tests/sync.test.ts` |
| Runs only when you press Sync now, slowly, keeps chats on this device | `tests/sync-run.test.ts`, `tests/sync-rate.test.ts` (one request at a time, 2.5 s gap, 4 s for Claude, plus jitter; `lib/sync/store.ts` `DAILY_CAP = 300`); chats written only to IndexedDB (`lib/db.ts`). **Not yet run against a real signed-in account; `tests/e2e/sync.e2e.mjs` not yet run on GitHub** |
| These sites' terms limit automated access, so sync may carry some risk | `/mnt/project-files/searchmyaichats/sync-terms-2026-12-23.md` sections 1, 2 and 6.2 (same words in the in-app notice) |
| Search by words: exact, start of a word, small typo; results as you type | `claims.e2e.mjs` "Forgives a small typo"; `tests/e2e/keys.e2e.mjs` "With 5,000 chats, results follow each key quickly" (about 20 ms per key on 24 Dec 2026); `tests/snippet-speed.test.ts` |
| Meaning search finds chats by what they meant | `tests/e2e/meaning.e2e.mjs` ("bread recipe" finds the sourdough chat, real Chrome, real model); CI step "Search quality" (`scripts/eval-search.ts`): 11 of 12 in the top 3 with meaning in most runs vs 6 of 12 by words alone. Not stated as a percentage (the run varies) |
| Model about 123 MB, 50+ languages incl. Hindi and Telugu, downloaded once from Hugging Face when turned on, runs on your computer | `lib/semantic.ts` `MODEL_FILES` (123,173,845 bytes, pinned commit, SHA-256 checked); model card of ibm-granite/granite-embedding-97m-multilingual-r2 (52 languages); `meaning.e2e.mjs`; CSP `connect-src` in `wxt.config.ts` |
| Jump to the exact message, or open the original chat | `keys.e2e.mjs` "Enter opens the saved chat at the matching message"; `entrypoints/vault/views/search-cards.ts` "Open original chat"; `routes.e2e.mjs` "History: the chat opens with a link back to it on the site" |
| Address bar (ai + space) and keyboard (Ctrl/Cmd+K, arrows, Enter, Esc, Alt+1..7, ?) | `keys.e2e.mjs`: "Address bar keyword", "Ctrl+K puts you in the search box", "Down picks the first result", "Esc clears the words", "Alt+2 adds the Claude filter", "? opens the shortcuts sheet" |
| Export a chat as Markdown, JSON or a printable page | `claims.e2e.mjs` "Exports a chat as Markdown with its code", "Exports a chat as JSON", "Opens a printable page" |
| Stored in your browser; no account, no analytics, no ads; Kalpa Labs never receives your chats | `claims.e2e.mjs` and `routes.e2e.mjs` "No network requests ... during all of the above"; `lib/net.ts`; no analytics code (code read in CLAIMS-AUDIT) |
| Goes online only for: the model download, account sync, the on/off list from kalpalabs.dpdns.org that carries nothing about you | CSP `connect-src` (`wxt.config.ts`): only `kalpalabs.dpdns.org`, `huggingface.co`, `*.hf.co`; sync requests go to the AI site from its own content script; `lib/sync-policy.ts` `POLICY_URL` (a plain GET, no body, no identifiers) |
| The in-app Privacy screen lists every permission it has | `lib/access.ts` (built from `runtime.getManifest()` and `permissions.getAll()`), `tests/access.test.ts` |
| Delete everything any time in Settings | `claims.e2e.mjs` "Settings has 'Delete my whole vault'" |
| Free | `lib/pro.ts` `PAYMENTS_ON = false`; catalog offers `on_sale: false` (`00-hq/site/tests/app-pay.test.mjs` guard) |
| Not affiliated with ... | A statement of fact by Kalpa Labs; also in `import-notice.ts` and on the product page footer |

## 5. Before upload (owner's go needed)
- One real signed-in save and one real export import per site, and one live account sync per site on a test account (CLAIMS-AUDIT Open 1; `research/sync-endpoints-2026-12-23.md` "Re-check").
- Remove the unused optional `kalpalabs.dpdns.org` host permission, or explain it, before the first upload.
- Re-take the screenshots from a real install. Re-check every site's terms (quarterly rule in the legal read).
