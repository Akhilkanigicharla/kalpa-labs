# Local SEO checklist for a salon (BotBhai add-on, A126)

Adapted from the MIT `AgriciDaniel/claude-seo` skill `seo-local` (`00-hq/vendor/claude-seo/skills/seo-local/SKILL.md`). Its market statistics are third-party figures we have not checked, so none are repeated here. An n8n agent runs this monthly for one salon and sends the owner a short to-do list in their language; the owner (not the agent) changes their Google Business Profile.

**Inputs (from the owner only):** salon name, address, phone, website URL, Google Business Profile link, list of services with prices. Never scrape Google Maps, Justdial or Instagram (CLAUDE.md rule 4); the agent reads only the salon's own website and what the owner pastes.

| # | Check | Pass when | Agent can test it? |
|---|---|---|---|
| 1 | NAP same everywhere | Name, address, phone on the website match the owner's GBP text character for character | yes (website vs owner's pasted GBP text) |
| 2 | NAP visible on the site | Address + `tel:` phone link in the page HTML (footer or contact) | yes |
| 3 | Click to call / WhatsApp | A `tel:` link and a WhatsApp link above the fold on mobile | yes |
| 4 | Title + H1 say service + area | e.g. "Bridal makeup in Kukatpally, Hyderabad" | yes |
| 5 | One page per main service | Haircut, bridal, facial etc. each have a page or section with prices | yes |
| 6 | LocalBusiness schema | `HairSalon` / `BeautySalon` JSON-LD with name, address, phone, opening hours, `@id` | yes |
| 7 | Opening hours | Same hours on site, schema and GBP; holiday hours set | partly (owner confirms GBP) |
| 8 | GBP category | Primary category fits (e.g. Beauty salon), a few relevant secondary ones | owner confirms |
| 9 | GBP photos + posts | Fresh photos of the shop and work; a post at least monthly | owner confirms |
| 10 | Reviews: steady and recent | New reviews each month; every review gets a polite reply within a week | owner shares counts |
| 11 | Review requests are fair | Ask **every** customer (no pre-screening for happy ones: Google's fake-engagement policy bans review gating); request goes only to customers who opted in to WhatsApp messages | yes (check the bot's flow) |
| 12 | FAQ on the website | Prices, parking, booking, cancellation answered on the site (Google ended its GBP Q&A API on 3 Nov 2025 per the skill; unverified) | yes |
| 13 | Other listings | Same NAP on Bing Places and Apple Business Connect (owner claims them) | owner confirms |
| 14 | Map + directions | Embedded map or directions link, lazy-loaded so the page stays fast | yes |
| 15 | Speed + mobile | Lighthouse mobile SEO ≥ 95, page usable at 390 px | yes |

**Output to owner:** at most 5 to-dos, most important first, each one line, in their chosen language (English, Telugu, Hindi, Tenglish or Hinglish). No ranking promises; no fake or paid reviews ever.
