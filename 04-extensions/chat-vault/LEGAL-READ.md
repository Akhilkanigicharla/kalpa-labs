# SearchMyAIChats: legal read of the page, privacy section and policy rows (22 Dec 2026)

An AI review done as Kalpa's legal team (Akhil asked Claude to act as the company's lawyer, 13 Dec 2026). It is not a
registered advocate's opinion. Read against the rules below; each line says what we checked and where it is met.

| Rule | What it asks | Where it is met |
|---|---|---|
| DPDP Act 2023 s.4-6, 8 (notice, consent, minimum data, erasure) | Say what is processed and why; consent before; only what is needed; a way to erase | The extension asks once with an unticked box before reading anything (`entrypoints/vault/main.ts`, e2e checks it); chats never reach Kalpa; privacy notice `#chat-vault`; delete-all in Settings |
| DPDP s.9 (children) | No tracking or targeted ads at children | No accounts, no tracking, no ads at all |
| Chrome Web Store User Data Policy (privacy policy, Limited Use, single purpose) | A privacy policy that says what is handled, how and with whom; use only for the feature; no sale, ads or AI training; no human reads it | `/privacy#chat-vault` says all of these in plain words; one purpose: save, search, export your AI chats; 9 host permissions only |
| Consumer Protection (E-Commerce) Rules 2020, r.4-5 | Seller name, contact, grievance officer, price in full, refund terms | Privacy notice "Who we are" (Hyderabad + email only, no street address); terms, refund and delivery rows added via `00-hq/tools/legal_pages.py` (version 1.1, 22 Dec 2026) |
| CCPA Guidelines on Dark Patterns 2023 | No false urgency, subscription traps, drip pricing, confirm-shaming | Pro never renews by itself; full price shown incl. all charges; no timers; Free is never limited for saving, search, stars, single exports |
| Trademarks (Trade Marks Act 1999 s.30, nominative use; OpenAI brand guidelines) | Use others' names only to say what works with what; no implied endorsement; no "GPT"/"ChatGPT" in our product name | Site names used only to list supported sites; footer disclaimer; product name has none of them (final name still Akhil's choice) |
| AI sites' terms | No scraping of private APIs, no automation in their name | Reads only the page the person has open, when they save; never calls site APIs, never sends messages (`entrypoints/content.ts`) |

Open points for Akhil: the final store name; his go before Pro goes on sale and before the store upload. If he wants a human
advocate's sign-off before launch, these files are what to show: this note, `00-hq/site/privacy.html#chat-vault`, the terms and refund rows.
