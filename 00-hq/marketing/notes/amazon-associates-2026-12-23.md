# Amazon Associates: what earns, what to change (23 Dec 2026)

For the deals and marketing agents. No account numbers here.

## Where it stands
- Account: Akhil's Amazon.in Associates, tracking ID `kalpalabs21-21` (shown in every Amazon link, not a secret).
- Amazon's welcome mail (17 Dec 2026): 3 qualified sales within 180 days, about 15 Jun 2027, or the account closes.
  The site is reviewed after that.
- Report (clicks, ordered, shipped, earnings): not read. Associates Central cannot be opened from the agents' browser.
- From our own post log (`05-deals/site/src/bot/state.json`): 9 channel posts from 14 to 18 Dec, all Flipkart, boAt
  and Tata CLiQ. **No Amazon link was ever posted**, so Amazon clicks and earnings are zero.

## Earning vs not earning
| Link | Posted | Earns for Amazon Associates |
|---|---|---|
| Amazon via Cuelinks (campaign 817) | never | no: pending since 13 Dec, and Amazon links may not be shortened |
| Amazon direct with `kalpalabs21-21` | from 23 Dec (PR "b5: Amazon deals straight through Associates") | yes, once clicked and bought within 24 h |
| Kit book pages (`03-kits/shop`) | not live (`live=false`) | not yet |

## What the agents change
1. Deals poster: one Amazon post a day, Amazon's own Today's Deals page with our tag, ranked first (`picker.json`).
2. Deals team: add real Amazon product deals to `deals.json` with an amazon.in `product_page`; the link is tagged by code.
   Every product post needs a price with an "as of" time, from a source we are allowed to read (not scraping Amazon).
3. Marketing: when the channel or site mentions Amazon, link only full `www.amazon.in` links with our tag, never a
   short or redirect link, always with "As an Amazon Associate I earn from qualifying purchases."
4. Watch: the poster missed most slots since 18 Dec because GitHub's scheduled runs start hours late and a slot is
   only posted within 2 hours (`channel.GRACE`). Without posts there are no clicks.
