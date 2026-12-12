# Tab Lifeboat v2.0: research on open-source rivals, payments from India and Google backup
All pages were read on 12 Dec 2026. Claims backed by only one source are marked **[1 src]**. GitHub numbers come from the GitHub search API, queried 12 Dec 2026.

## A. Open-source tab and session managers

| # | Repo | ★ | Licence | Last push | Worth borrowing (ideas only) |
|---|---|---|---|---|---|
| 1 | sienori/Tab-Session-Manager | 2,508 | MPL-2.0 | 2026-08-17 | Sessions stored in **IndexedDB**; optional sync to **Drive appDataFolder** via `launchWebAuthFlow`; auto-save; `unlimitedStorage`; googleapis requested only as an *optional* host permission |
| 2 | cnwangjie/better-onetab | 1,753 | MIT | 2025-03 (archived) | Was taken down after the new OneTab owner trademarked the name. Don't use "OneTab" in your name or listing |
| 3 | scoful/N-Tab | 900 | ISC | 2024-03 | Backup to two GitHub/Gitee **gists**, a storage-used meter, lockable groups, a sync log of the last 100 events. Built after OneTab lost the author's data |
| 4 | web-dahuyou/NiceTab | 820 | GPL-3.0 | 2026-12-06 | Same stack as us (**WXT** + React). Syncs via **Gist and WebDAV**, recycle bin, manual/scheduled/automatic snapshots, imports from OneTab/Toby/SessionBuddy/KepTab, restores native tab groups |
| 5 | navorite/sessionic | 570 | AGPL-3.0 | 2024-11 | Auto-save on an interval, URL filter with match patterns, tags, imports from Session Buddy/OneTab/TSM |
| 6 | stefanXO/Tab-Manager-Plus | 524 | custom (NOASSERTION) | 2026-12-12 | Window and tab view (licence unclear, so don't reuse code) |
| 7 | antonycourtney/tabli | 414 | MIT | 2026-10-18 | Window/tab manager |
| 8 | GarinZ/link-map | 344 | AGPL-3.0 | 2026-03 | Tree view kept in IndexedDB, imports from TabOutliner, JSON backup |
| 9 | Bill13579/tabby | 326 | MPL-2.0 | 2024-09 | Handles very large numbers of windows (Firefox-first) |
| 10 | xcv58/Tab-Manager-v2 | 224 | MIT | 2026-12-12 | Command palette, duplicate cleanup that ignores `#hash`, export to CSV/TSV/JSON/Markdown, settings in `storage.sync` with a local fallback |
| 11 | bingoYB/ham_home | 133 | MIT | 2026-11-20 | Local-first IndexedDB + WebDAV, **30-day trash plus tombstones** so deletions sync, duplicate detection on normalised URLs (tracking params stripped) |
| 12 | justine-george/tab-keeper | 73 | MIT | 2026-12-11 | Sync with **no account**: an anonymous ID carried in Chrome sync plus Firebase; undo, session to PDF, bookmarks to sessions, group names and colours restored |
| + | Blue-B/safekeep | 5 | MIT | 2026-12-05 | **End-to-end encrypted** sync to the user's own Gist: AES-256-GCM, PBKDF2-SHA-256 with 310k iterations; minimal permissions (`tabs, storage, alarms`) |

**Licences:** MIT and ISC code may be reused with attribution. MPL-2.0 is file-level copyleft (a copied file stays MPL). Never copy GPL or AGPL code into the paid product. Take ideas only from NiceTab, Sessionic, Link Map and TabHamster.

**Storage and sync patterns:** IndexedDB for sessions plus `chrome.storage` for settings is the common split (TSM, Link Map, HamHome). Backup targets are Drive appDataFolder (TSM), gist (N-Tab, NiceTab, Safekeep), WebDAV (NiceTab, HamHome) and Firebase (Tab Keeper). One warning: TSM ships `clientId` **and `clientSecret`** inside the extension and stores refresh tokens (seen in `src/background/cloudAuth.js`). Don't copy that pattern.

**Research on tab overload**
- "When the Tab Comes Due" (Chang, Hahn, Kim, …, Kittur, CHI 2021): 10 people interviewed 4 times each, plus a survey of 103. About **25% said their browser or computer had crashed from too many tabs**. People keep tabs as reminders and from fear of re-searching, then feel stuck because of the effort already spent. There is a **"black hole" effect**: anything closed or bookmarked is rarely seen again. Tabs give no sense of priority and are hard to switch between as groups. (CMU news; also summarised in Tabs.do, UIST 2021.)
- Tabs.do (UIST 2021): a task-centred tab manager. 7 of 10 field users kept using it daily for more than 10 weeks.
- **What this means for the design:** (1) bring saved sessions back to the user, for example "you saved this 7 days ago: restore or archive?"; (2) save sessions as named *tasks*, not flat lists; (3) make crash safety (auto-save) the headline promise; (4) let users star or prioritise.

## B. Payments from India (weekly, monthly, lifetime)

| Provider | Indian seller? | Weekly? | Fees | MoR (handles global VAT)? | Licence / webhook fit |
|---|---|---|---|---|---|
| **Dodo Payments** | Yes. India is on the accepted list; there is an "Individual / sole proprietor" path; PAN is mandatory | API `TimeInterval = Day\|Week\|Month\|Year` (SDK source); the dashboard docs mention only months/years, **so test weekly first** | 4% + 40¢; +1.5% non-US cards; +0.5% subscriptions; Indian cards and UPI 4% + 15¢; no monthly fee; payout fee unclear ($5 under $1,000 per the FAQ, "free" per the table) | **Yes** | Built-in licence keys with **public** activate/validate endpoints; keys disabled on cancel; full webhook set (`subscription.active/renewed/cancelled`…) |
| **Polar.sh** | Payouts via Stripe Connect Express; India is on the payout list | **Yes**: day/week/month/year (server enum) | Starter 5% + 50¢; +1.5% non-US cards; Stripe payout fees ($2/month + 0.25% + 25¢) | **Yes** | Licence keys (activation limits, auto-revoked when a subscription ends) + webhooks |
| **Paddle** | Targets India-based companies ("no need to set up a separate entity"); sole proprietors not mentioned **[1 src]** | **Yes**: day/week/month/year (SDK enum) | 5% + 50¢; products under $10 are "bespoke pricing" | **Yes** | Webhooks; no built-in licence keys found, so sign your own |
| **Razorpay Subscriptions** | Yes (Indian gateway) | **Yes**: `daily` (minimum 7) / `weekly` / `monthly` / `quarterly` / `yearly` | 2% + GST domestic; 3% + GST international cards; +0.99% subscription fee | **No**: you handle foreign VAT/GST yourself | Webhooks fit; international recurring cards only for "eligible accounts"; UPI AutoPay is INR-only, up to ₹15,000 without extra authentication |
| **Gumroad** | Yes, INR to an Indian bank, $100 minimum | **No**: monthly/quarterly/biannual/yearly/2-year (source code) | 10% + 50¢ + 2.9% + 30¢ processing | Yes | Licenses API |
| **Lemon Squeezy** | **Closed to new sign-ups 16 Nov 2026; stops processing 31 Mar 2027** | – | – | – | Not an option |
| **Stripe India** | **Invite-only** | – | – | – | – |
| **ExtensionPay** | Needs a Stripe account (invite-only in India) | **No**: month/year/once | Fee not verified (site blocked) | No | `extpay.getUser()` needs a network call |

**Chrome Web Store payments:** confirmed gone. New paid items were blocked from 21 Sep 2020, and existing items stopped charging on 1 Feb 2021. The Licensing API is deprecated but can still be queried, with no shutdown date given.

**Indian recurring payments:** each renewal on an Indian card or UPI mandate waits for a pre-debit notice (Paddle: at least 24 h; Dodo: 48 h, with access confirmed about 48–51 h after the due date). On a weekly plan, keep a grace period of at least 3 days before locking anything.

**Fees on small weekly prices** (Dodo, non-US card, subscription; my own arithmetic from the published rates):

| Price | Fee | Share of price |
|---|---|---|
| $2 | $0.52 | 26% |
| $4 | $0.64 | 16% |
| $6/month | $0.76 | 13% |

The fixed 40–50¢ makes a $1–2 weekly price uneconomic. Polar's fee on $2 is about $0.63 (31%).

**Recommendation for B:** start with **Dodo Payments**. It is free to start, Merchant of Record (no VAT registrations), accepts Indian individuals with a PAN, supports weekly in the API, takes UPI and Indian cards for Indian buyers, and has public licence-key endpoints. **Polar** is the backup with the same features. Make "lifetime" a one-time product. Add Razorpay only later, if Indian buyers become a large share and you are ready to handle tax yourself.

**Licence flow with your ECDSA keys:** a Dodo webhook (`subscription.active/renewed`) goes to a small serverless function, which signs a P-256 token `{plan, sub_id, exp = period_end + grace}`. The extension verifies it offline. For weekly plans, refresh in the background via the webhook-issued token or Dodo's public `validate`. Lifetime tokens have no `exp`.

## C. Optional Google backup

- **Scope:** use `drive.appdata` (Google: "View and manage the app's own configuration data in your Google Drive"). Google lists it as **Non-sensitive** and says non-sensitive scopes are "recommended for most use cases" and "only require basic OAuth App Verification". Google Cloud Help adds that for non-sensitive scopes "it is not mandatory for your app to complete the app verification process". You need only lighter *brand verification* if you want your name and logo shown. `drive.file` is also non-sensitive, but appdata is a better fit for hidden backups. The **100-new-user cap** is tied to the unverified-app screen for sensitive or restricted scopes, so it should not apply here. Google doesn't state this outright; it is inferred.
- **Auth API:** `getAuthToken` uses the manifest `oauth2` block and a **"Chrome Extension"** OAuth client (Item ID + pinned `key`). It may require signing in to Chrome. **Edge does not support `getAuthToken`**; Microsoft points to `launchWebAuthFlow` instead. Brave behaviour was not verified. Plan: use `getAuthToken` on Chrome and `launchWebAuthFlow` (redirect `https://<id>.chromiumapp.org/`) elsewhere. **Never ship a client secret** (unlike TSM).
- **appDataFolder:** hidden from the user and other apps, not visible in the Drive UI, deleted when the app is uninstalled from Drive, and users "can delete your app's data folder manually". It **counts toward the user's Google storage**. Users find it under Drive → Settings → **Manage apps** → Options (the "Delete hidden app data" label comes from one third-party guide **[1 src]**).
- **Encryption: do it.** Safekeep uses AES-256-GCM + PBKDF2 (310k). TSM's privacy policy mentions no encryption. Use WebCrypto **AES-GCM-256** with a random 96-bit IV per backup, a random 16-byte salt and **PBKDF2-SHA-256 at 600,000 iterations** (the OWASP recommendation and Bitwarden's default). Argon2id (OWASP minimum m=19 MiB, t=2) is stronger but needs WASM, since WebCrypto has no Argon2 (my note). Store `{v, kdf, iter, salt, iv}` in a header. A lost passphrase means the backup cannot be recovered, so offer a printable recovery key.
- **Rate limits:** Drive API allows 325,000 quota units per user per minute; `files.update` costs 50 and `files.list` costs 100. A backup every 5–15 minutes is far below the limit. The Standard Tier is free. From **1 Apr 2027** Standard limits apply to all projects and excess requests are throttled, still at no charge. Use truncated exponential backoff on 429 errors. Debounce backups to when something changed, update one file in place, and keep N rotating versions.

## Recommendations
1. Payments: **Dodo Payments** (Merchant of Record, weekly in the API, licence keys, India KYC), with Polar as backup. Test weekly billing in Dodo's dashboard before building on it.
2. Don't price weekly below about **$3–4**. Fixed fees take 16–26% of smaller weekly prices.
3. Keep the offline ECDSA keys: the webhook goes to a serverless signer, with `exp = period_end + 3-day grace` (because of India's pre-debit wait).
4. Backup: `drive.appdata` only, no email scope, `getAuthToken` on Chrome and `launchWebAuthFlow` on Edge/Brave, Drive access as an optional host permission, no client secret.
5. Encrypt every backup client-side with AES-GCM + PBKDF2 at 600k; add a recovery key.
6. Features to build from the research: auto-save for crash safety, named tasks, a "resurface saved sessions" reminder, a 30-day trash with tombstones, duplicate detection on normalised URLs, imports from OneTab/Session Buddy/Toby/TSM, and restoring tab group names and colours.
7. Avoid "OneTab" in naming and marketing (trademark takedown).

## Sources (all read 12 Dec 2026)
- GitHub search API, `api.github.com/search/repositories` (queries listed above); READMEs and source files on raw.githubusercontent.com for TSM (`cloudAuth.js`, `cloudAPIs.js`, `sessions.js`, `manifest.json`), NiceTab, N-Tab, better-onetab, Sessionic, Safekeep, Tab Keeper, HamHome, Tab-Manager-v2, Link Map, Gumroad `recurrence.rb`, Dodo node SDK `subscriptions.ts`, Paddle node SDK `interval.ts`, Polar `enums.py`, ExtPay README
- https://www.cmu.edu/news/stories/archives/2021/may/overcoming-tab-overload.html ; https://par.nsf.gov/servlets/purl/10358962 (Tabs.do, UIST 2021)
- https://razorpay.com/docs/api/payments/subscriptions/plans-entity.md ; https://razorpay.com/docs/payments/subscriptions/supported-payment-methods.md ; https://razorpay.com/blog/razorpay-payment-gateway-pricing-explained/ ; https://razorpay.com/blog/international-subscriptions-india/
- https://docs.dodopayments.com/miscellaneous/faq ; https://docs.dodopayments.com/features/subscription.md ; https://dodopayments.com/pricing ; https://docs.dodopayments.com/miscellaneous/accepted-countries-and-territories.md ; https://docs.dodopayments.com/miscellaneous/verification-process ; https://docs.dodopayments.com/features/payment-methods/india.md ; https://docs.dodopayments.com/features/license-keys ; https://checkoutpage.com/blog/dodo-payments-pricing
- https://www.lemonsqueezy.com/blog/saying-goodbye-to-lemon-squeezy ; https://ecorpit.com/lemon-squeezy-shutting-down-stripe-managed-payments-migration-2027/
- https://www.paddle.com/billing/india ; https://paddle.com/pricing ; https://developer.paddle.com/changelog/2026/upi-autopay.md ; https://developer.paddle.com/concepts/sell/supported-countries-locales.md
- https://support.stripe.com/questions/stripe-accounts-are-invite-only-in-india
- https://polar.sh/docs/merchant-of-record/supported-countries.md ; https://polar.sh/resources/pricing ; https://polar.sh/docs/features/benefits/license-keys.md ; https://flaviocopes.com/payment-providers/polar/
- https://flaviocopes.com/payment-providers/gumroad/ ; https://www.winvesta.in/blog/freelancers/gumroad-payouts-india-fees-minimum-timing ; https://gumroad.com/help/article/82-membership-products
- https://extensionpay.com/articles/extensionpay-is-the-chrome-web-store-payments-replacement ; https://developer.chrome.com/webstore/cws-payments-deprecation
- https://developers.google.com/workspace/drive/api/guides/api-specific-auth ; https://developers.google.com/workspace/drive/api/guides/appdata ; https://developers.google.com/workspace/drive/api/guides/limits ; https://support.google.com/cloud/answer/13463073 ; https://support.google.com/cloud/answer/7454865 ; https://support.google.com/drive/answer/9312312
- https://developer.chrome.com/docs/extensions/reference/api/identity ; https://developer.chrome.com/docs/extensions/how-to/integrate/oauth ; https://learn.microsoft.com/microsoft-edge/extensions/developer-guide/api-support
- https://9to5google.com/2022/07/15/revoke-app-access-in-google-drive/ ; https://workalizer.com/insights/drive/still-full-after-deleting-files-check-your-google-drive-dashboard-for-hidden-app-data/
- https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html ; https://bitwarden.com/help/kdf-algorithms/ ; https://tab-session-manager.sienori.com/privacy-policy
