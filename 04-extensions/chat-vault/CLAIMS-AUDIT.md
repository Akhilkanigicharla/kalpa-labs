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
| (not stated before) "Match meaning" downloads a model | **Added to the page** | Off until turned on; one download of about 23 MB from Hugging Face, after Chrome asks |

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
