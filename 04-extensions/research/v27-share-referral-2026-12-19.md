# Tab Lifeboat: sharing, refer-a-friend and onboarding demo (research, 19 Dec 2026)

Scope: (1) share a tab group or saved session by link (WhatsApp, Telegram, email, copy, QR, Web Share), (2) refer-a-friend, (3) an in-extension demo. Facts carry sources. Where only one source was found, or sources disagreed, the fact is marked **unverified** or **conflicting**. The "Recommendation" lines are design judgment, not sourced facts.

## 10 key takeaways and recommendations

1. **Sharing is free almost everywhere, so keep basic sharing free.** Toby lets "anyone with the link" view and open a collection without a Toby account [T1]. OneTab's "share as web page" is free [O1]. Workona share links open "from any browser (no extension required)" [W2]. Raindrop public pages are also free to make [R1]. **Recommendation:** Free gets unlimited private fragment links, each capped at about 20 tabs. Pro gets more tabs per share, short links, QR for big groups, expiry and revoke, and later a "live" shared group. Every free share also works as an advert for the extension.
2. **There is a market gap.**
   - Edge removed sharing from the new Workspaces: "Sharing, collaboration, and joining workspaces are not supported" [E1].
   - Chrome's own shared tab groups need Chrome, a signed-in Google account and an invite [C1–C4].
   - OneTab's shared pages are public and show up in Google, so a user has to delete them by hand [O2, O3]. Raindrop public pages "may appear in search results" [R1].
   - **Positioning:** "Send your tabs on WhatsApp. No account. Nothing stored on our servers."
3. **Put the data in the URL fragment (`#…`).** MDN: "The fragment is not sent to the server when the URI is requested" [U1]. Our share page can then be a static file that never sees the tabs. That gives a true privacy claim and needs no database for the free tier.
4. **Encode with `deflate-raw`, then base64url.** Use the browser's built-in `CompressionStream('deflate-raw')` [U2], with no library. On a local test with 20 realistic, distinct URLs plus titles:

   | Tabs | Raw JSON | deflate-raw + base64url | lz-string `compressToEncodedURIComponent` |
   |---|---|---|---|
   | 5 | 496 chars | 342 | 499 |
   | 10 | 1,095 | 666 | 1,003 |
   | 20 | 2,069 | 1,015 | 1,555 |

   Deflate was about 35% smaller than lz-string at 10–20 tabs. Real groups with unique URLs come to roughly 50 characters per tab with titles. Always add a version prefix such as `#v1.` so the format can change later.
5. **Size budget: keep the whole link at or under 2,000 characters.** That is about 30–35 tabs with titles, or more if titles are dropped.
   - mailto in Outlook, Gmail web and Apple Mail breaks above about 2,000 characters [L4, **unverified**, single source].
   - SMS tops out at 1,600 GSM-7 characters, and Twilio advises staying under 320 [L5].
   - Chrome accepts 2 MB URLs and the omnibox shows 32 kB [L1].
   - WhatsApp personal messages allow about 65,536 characters [L2, **unverified**, secondary source only].
   - **Recommendation:** above about 2,000 characters, offer Copy link and WhatsApp only, or a Pro short link. Offer SMS and QR only for small groups.
6. **QR codes only work for small groups.** Byte-mode capacity [Q1]:

   | QR version | Error level L | Error level M |
   |---|---|---|
   | 10 | 271 bytes | 213 bytes |
   | 15 | 520 | 412 |
   | 20 | 858 | 666 |
   | 25 | 1,273 | 997 |
   | 40 (maximum) | 2,953 | 2,331 |

   A phone camera reads anything above about v20 poorly (engineering judgment, **unverified**). **Recommendation:** make a QR directly only when the link is 600 bytes or less (about 8–10 tabs). Above that, the QR holds a Pro short link.
7. **A web page cannot open every tab in one click, but the extension can.** Chrome allows "only one popup … per user activation" [U3]. So the share page for people without the extension shows a list with individual links. For people with the extension it shows "Open all in Tab Lifeboat": the page sends the payload through `externally_connectable` [X1], and the extension asks the user to confirm before opening the tabs as a tab group.
8. **The extension must treat incoming shares as untrusted.**
   - Accept messages only from our exact share origin, and check `sender.url` [X2].
   - Validate everything: open only `http:` and `https:` addresses, cap the count at 100, and always confirm in the extension's own UI.
   - Never use `innerHTML` or `eval` on share data [X2].
   - Before sharing, strip tracking parameters and secret-bearing parameters, and warn about risky URLs (list in section 6).
9. **Referral: two-sided, Pro days as the reward, credited only on a real paid upgrade.**
   - Dropbox's two-sided programme "permanently increased signups by 60%" and drove 35% of daily signups [D1].
   - Referred customers are worth "at least 16% more" [D3].
   - The Chrome Web Store bans "fraudulent or *incentivized downloads*, reviews and ratings" [P1]. So never reward an install, a rating or a review.
   - **Recommendation:** the friend gets a 7-day Pro trial or 20% off. The referrer gets 1 month of Pro (worth about $2.99 / ₹149) when the friend pays, held 14 days for refunds, capped at 12 a year. This follows the Sunsama and Dynalist "credit on upgrade" pattern [D4, D5] and Grammarly's caps and self-referral ban [D6].
   - A small server is unavoidable for this: the existing Razorpay/PayPal webhook plus one table.
10. **Store-policy guardrails.**
    - Sharing sits inside the single purpose of tab management: "a single purpose that is narrow and easy to understand" [P2].
    - Fragment links send no browsing data to us. Pro short links do store URLs on our server, so they need prominent disclosure, affirmative consent and a privacy-policy update, and the data may be used only for the feature [P2, P3].
    - Never sell or advertise on that data [P3]. No remote code [P2].

---

## 1. How competitors share, and what they charge

| Product | How sharing works | Receiver needs | Free or paid | Notes |
|---|---|---|---|---|
| **OneTab** | "Share as web page" uploads the tab list to a page on one-tab.com [O1] | Any browser | Free | Pages are public. A reviewer says the page is "searchable on Google until (and unless) you delete the page" [O2], and one-tab.com/page/… URLs do appear in web search results [O3]. The privacy policy doesn't say where pages are stored or how long they're kept [O1]. |
| **Toby** | Turn on "Share link with anyone" per collection; the link is read-only and live, and turning it off kills it [T1] | Any browser, no Toby account [T1] | Starter is free (60 saved tabs per workspace). Productivity is $6/member/month or $54/year. Team is $10/month or $96/year [T2]. Whether link sharing is free is **unverified**. | Sharing a whole Space means inviting members [T1]. |
| **Workona** | Share a space by email invite or link, with view or edit rights and several links per space [W2] | "Any browser (no extension required)" [W2] | Free plan exists. Team is $12/user/month or $108/user/year, minimum 3 users [W1, W3]. Pro price not published [W3]. | "You can always share any space with users who are on the free plan" [W1]. |
| **Raindrop.io** | A "Public Page" per collection at username.raindrop.page [R1] | Any browser | Free or Pro is **unverified** | Pages are crawlable by search engines, and turning them off kills the link immediately [R1]. |
| **Session Buddy** | No share feature. Copy or export in 15+ formats (text, links, JSON, CSV, Markdown, HTML) [S1] | n/a | No sign-up [S1] | |
| **Tabox** | Export a collection to a file, send it, and the receiver imports it [S2] | Tabox | Site says "Free forever" [S2] | Its blog says "Chrome has no Share button for tab groups" [S2]. That **conflicts** with C1–C4 (see the Chrome row). |
| **Tab Session Manager** (open source) | Saves and restores sessions with cloud sync; no share link found | n/a | Free, MPL-2.0 [G] | **Unverified:** I didn't find a share feature in the docs. |
| **Tab Manager Plus**, **Partizion** | No public share feature or pricing page found | | | **Unverified** |
| **Chrome (native)** | "Shared tab groups" appear in Chrome 139 and 140 release notes [C1]. A Chrome enterprise release-notes snippet says "Users can now collaborate on tabs using the shared tab groups feature" [C2]. Sharing on Android produces a link (for example sent over WhatsApp) that opens a join dialog. Opened in another browser, it shows an "open Chrome" screen [C3]. | Chrome and a Google account [C4] | Free | Chrome 152 fixed a critical flaw in Shared Tab Groups [C5], which suggests the feature is live. The exact sign-in rules per platform are **unverified** (secondary sources only). |
| **Edge Workspaces** | The new Workspaces don't support "Sharing, collaboration, and joining workspaces" [E1] | | | Sharing was removed during 2026 (Edge 145–150, per a secondary source [E2]). |
| **Safari** | Shared Tab Groups are sent through Messages and collaborators can edit [A1] | Apple devices | Free | |

**Implication:** nobody offers WhatsApp-first sharing with no account, no server and no indexing. Toby and Workona both give a no-install web view, so ours has to match that as a minimum.

## 2. Open-source projects (stars on 19 Dec 2026, from `gh search repos`)

| Repo | Stars | Licence | Relevance |
|---|---|---|---|
| sienori/Tab-Session-Manager | 2,513 | MPL-2.0 | Leading open-source session manager for Chrome and Firefox; no share links |
| cnwangjie/better-onetab | 1,752 | MIT | OneTab clone. Issue #151 asks for a "share a page with saved links" feature; the repo is now archived [G1] |
| Drive4ik/simple-tab-groups | 1,403 | MPL-2.0 | Firefox tab groups |
| josh-berry/tab-stash | 1,121 | MPL-2.0 | Firefox; saves tabs as bookmarks |
| scoful/N-Tab | 899 | ISC | OneTab alternative for Chrome and Edge |
| web-dahuyou/NiceTab | 823 | GPL-3.0 | OneTab, Toby and Session Buddy replacement; GPL, so its code can't be copied into a closed product |
| stefanXO/Tab-Manager-Plus | 525 | other | |
| antonycourtney/tabli | 414 | MIT | |
| hharnisc/tabbie | 408 | MIT | |
| GarinZ/link-map | 345 | AGPL-3.0 | Tree-style tabs |
| xcv58/Tab-Manager-v2 | 223 | MIT | |
| XFox111/TabsAsideExtension | 178 | MIT | |

**Projects that put data in the URL** (the pattern for our free links):
- **arfct/itty-bitty** (3,464 stars, MIT): "compresses it into a URL fragment … inflates that data on the receiver's side" [G2]. Secondary sources say it uses LZMA and base64 (**unverified** in its README).
- **jstrieb/urlpages** (1,396 stars, MIT): stores base64 in the URL **hash**. Its README warns that "links get very long very quickly" [G3].
- **Lean Rada's write-up** uses `CompressionStream('deflate-raw')`, then base64, and notes base64 adds 33% and that the order matters [U2].
- **Libraries** (all MIT):

  | Library | Stars | Use |
  |---|---|---|
  | pieroxy/lz-string | 4,446 | Compression; has a URL-safe variant |
  | nodeca/pako | 6,149 | zlib/deflate |
  | 101arrowz/fflate | 3,138 | Compression, about 8 kB |
  | soldair/node-qrcode | 8,196 | QR codes |

  **Recommendation:** use the native `CompressionStream` (no dependency), and fflate only as a fallback. Vendor one small MIT QR library and generate the QR locally, never through a third-party QR API (that would leak the URL).

## 3. Practical limits

| Channel | Limit | Source |
|---|---|---|
| Chrome URL | 2 MB maximum; omnibox shows 32 kB | [L1] Chromium URL display guidelines |
| WhatsApp personal message | ~65,536 characters (**unverified**). The Business API text limit is 4,096 | [L2] lettercounter; [L3] Picky Assist / Meta docs |
| WhatsApp share URL | `https://wa.me/?text=<urlencoded>` opens a contact picker; `wa.me/<number>?text=` targets one number. No length limit published | [W4] WhatsApp FAQ |
| Telegram | `https://t.me/share/url?url={url}&text={text}`, both URL-encoded. No limit published | [TG1] core.telegram.org/widgets/share |
| Email (mailto) | about 2,000 characters in Outlook desktop, Gmail web and Apple Mail (**unverified**) | [L4] |
| Gmail body | clips HTML larger than 102 KB | [L6] SendGrid |
| SMS | GSM-7: 160 / 153 per segment, 1,600 maximum. UCS-2: 70 / 67, 700 maximum. Twilio advises under 320 | [L5] Twilio |
| QR (byte mode) | v40-L 2,953 bytes; v25-M 997; v15-L 520; v10-M 213 | [Q1] Thonky |
| URL fragment privacy | not sent to the server; the browser handles it | [U1] MDN |
| Web Share API (`navigator.share`) | Chrome desktop supported from 128 (89–127 partial). Edge 95+. Safari 12.1+. Chrome and Firefox on Android yes. Firefox desktop no. Needs HTTPS (a secure context) and a user gesture | [U4] caniuse; [U5] web.dev; [U6] MDN |

On Web Share inside extension pages: `chrome-extension://` pages are secure contexts, but I found no doc confirming that `navigator.share` works in a popup or side panel. Chrome on Linux has no share sheet. Both points are **unverified**. **Recommendation:** detect `navigator.share` and `canShare` at runtime. Always show our own buttons (WhatsApp, Telegram, Email, Copy, QR) as the main path, and add "More…" (native share) only where it exists.

Caveats:
- WhatsApp and Telegram may fetch the share-page URL to build a link preview. The fragment is not sent, so they can't see the tabs [U1]. Give the share page a static og:image and title.
- Some apps may cut or re-encode very long URLs. That is **unverified**, so test on real phones (WhatsApp Android, iOS and Web) at 500, 1,000, 2,000 and 4,000 characters before launch.

## 4. Chrome Web Store policy

- **Incentives (spam and abuse):** "Developers must not attempt to manipulate the placement of any extensions in the Chrome Web Store. This includes, but is not limited to, inflating product ratings, reviews, or install counts by illegitimate means, such as fraudulent or incentivized downloads, reviews and ratings." [P1] https://developer.chrome.com/docs/webstore/program-policies/spam-and-abuse
  - So: never reward installs, ratings or reviews, and never gate features behind a review.
  - Rewarding a *paid upgrade* by the referred friend isn't an install count, but no policy text blesses it explicitly. It is the lowest-risk reading (**interpretation**).
- **Single purpose:** "An extension must have a single purpose that is narrow and easy to understand." [P2] Sharing and restoring tab groups fits "tab/session management". Keep referral and demo screens inside the same UI; no unrelated offers.
- **Disclosure:** for user data, "Prominently disclose what user data will be collected and how it will be used" and "Obtain the user's affirmative and informed consent". Collection of web browsing activity is prohibited except for a user-facing feature that is described prominently [P2].
  - Free fragment links: nothing reaches us, but the listing and privacy policy should still say so.
  - Pro short links: the URLs are stored server-side, so show a consent screen on first use.
- **Limited Use:** "Limit your use of user data to providing or improving your single purpose." Third-party transfers are allowed only where needed for that purpose, for law, or against fraud. Humans may not read the data except for security or law. Use for personalised ads, sale to data brokers and credit-worthiness checks are prohibited [P3].
- **Code:** no obfuscation and no remote logic (`eval` of fetched strings) [P2]. Ship the share-page decoder as static code, and keep the extension-side decoder in the package.
- **Deceptive installation:** "Bundling other extensions or offers within the same installation flow" is prohibited [P2]. The share page's "Get Tab Lifeboat" button must be a plain link to the store listing.
- **externally_connectable:** web pages can message the extension only if `matches` lists them, and with no `matches`, no web pages can connect [X1]. The docs say to check the sender and to "validate and sanitize all input" [X2].
  - I found **no policy that forbids** opening tabs on a page's request. The defensive design is: user-initiated, confirmed in extension UI, count-capped, `http`/`https` only.
  - Using `externally_connectable` instead of a content script avoids asking for host permissions.
- **Modifying our own website:** I found **no specific rule**. Content scripts on our own domain still count as a host permission and must be justified, and `externally_connectable` avoids that.

## 5. Referral mechanics

| Programme | Reward | Qualifying event | Anti-abuse | Source |
|---|---|---|---|---|
| Dropbox | 500 MB per referral, up to 16 GB (Basic); 1 GB, up to 32 GB (paid). Both sides get it | Friend signs up, installs the app, logs in and verifies their email | Caps; email verification | [D2] |
| Dropbox results | Two-sided incentive "permanently increased signups by 60%"; 2.8M invites in 30 days (Apr 2010); 35% of daily signups | | | [D1] |
| Sunsama | $22 (one month) credit to each side | Referrer credited only when the friend upgrades to paid | Payment-gated | [D4] |
| Dynalist | Friend gets 1 month of Pro. Referrer gets $5 credit per signup and 31 days when the friend upgrades | | Credit can waive at most half of each payment | [D5] |
| Grammarly (terms, effective 1 Oct 2023) | Varies | After the referral qualifies | "may cap … (for example, 10 per year)"; no self-referral or multiple accounts; no existing customers; no bots; non-cash | [D6] |
| Academic | Referred customers are worth ≥16% more, with higher retention | | | [D3] Schmitt, Skiera & Van den Bulte 2011 |

I found no referral programme for Toby, Workona, OneTab or Raindrop (**unverified**: absence of evidence only).

**Recommended design for Tab Lifeboat**

- **Code:** each install or license gets a random 8-character code. The share page and "Invite a friend" both use `…/get?r=CODE`, and that link goes to the store listing. Chrome Web Store has no install referrer, so attribution happens when the friend first runs the extension: the onboarding screen asks "Got a code?", prefilled through `externally_connectable` from our `/get` page.
- **Friend's reward:** a 7-day Pro trial (a normal trial that happens to be unlocked by a code), or 20% off the first payment.
- **Referrer's reward:** 30 days of Pro, credited by the payment webhook when the friend's Razorpay or PayPal payment clears. Hold it 14 days so refunds don't pay out. Cap at 12 a year.
- **Lifetime ($12) users:** they can't use Pro days, so offer a cosmetic or extra-cloud-quota perk, or a cash-free "gift a month" to a friend instead (**design choice**).
- **Anti-abuse:**
  - The referrer is never credited for a payment made with the same email or same payment instrument. Razorpay and PayPal expose the payer email and the card or VPA fingerprint, but which exact fields to compare is **unverified**: check the API docs.
  - Pay out on paid conversion only, which defeats install farming.
  - Cap per year, and log refunds.
- **Without a server-side account system:** rewards can't be trusted if computed only in the extension, because local storage is user-editable. The minimum is the existing payment webhook (Netlify function) plus one table (`code`, `referrer_license`, `credits`). A free Supabase or KV store is enough.
- **Never:** reward installs, ratings or reviews [P1]; auto-message contacts; or ask for contact lists. The user picks WhatsApp or another channel and sends it themselves.

## 6. What to strip or warn about before sharing a link

**Why:** query strings leak through history, logs, the Referer header and shared screens [K1]. Sensitive examples include "session identifiers, passwords, access tokens, or API keys" and personal data such as emails and phone numbers [K2]. Bearer tokens "SHOULD NOT be passed in page URLs" [K3].

**A. Secret-bearing parameters.** Remove the parameter, or drop the whole tab and flag it with "This link may contain a login; it was left out."

- **OAuth / OIDC:** `code`, `state`, `access_token`, `id_token`, `refresh_token`, `token`, `session_state`, `nonce` [K3, K4]. Also an implicit-flow `#access_token=` in the fragment.
- **Generic secrets:** `token`, `auth`, `authToken`, `key`, `apikey`, `api_key`, `secret`, `password`, `pwd`, `pass`, `sig`, `signature`, `hash` (on auth paths), `otp`, `ticket`, `jwt`, `sid`, `sessionid`, `session_id`, `PHPSESSID`, `JSESSIONID`, `ASPSESSIONID*` [K1, K2, K5].
- **Cloud signed URLs** (drop the whole tab, because the URL is a bearer credential):
  - AWS SigV4: `X-Amz-Signature`, `X-Amz-Credential`, `X-Amz-Security-Token`, `X-Amz-Date`, `X-Amz-Expires` [K6].
  - Google Cloud Storage: `X-Goog-Signature`.
  - Azure SAS: `sig` together with `se`, `sp`, `sv`.
  - Only the AWS names are confirmed from docs here; the GCS and Azure names are **unverified**.
- **Path patterns** (warn and leave out by default): password-reset, magic-link and email-verification paths (`/reset`, `/verify`, `/magic`, `/login/callback`, `/auth/callback`, `/confirm`).
- **Never shareable** (drop silently): `chrome://`, `chrome-extension://`, `file://`, `about:`, `data:`, `javascript:`, `blob:`, `view-source:`; private and intranet hosts (`localhost`, `127.*`, `10.*`, `192.168.*`, `172.16–31.*`, `*.local`, `*.internal`); webmail and inbox URLs (`mail.google.com/mail/u/…`), which are meaningless to the friend anyway.

**B. Tracking parameters** (strip silently, with a toggle "Clean tracking from links", on by default):

- **utm family:** `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, `utm_id`.
- **Ad click IDs:** `fbclid`, `gclid`, `msclkid` [K7]; `gbraid`, `wbraid`, `ttclid`, `li_fat_id` [K8]; `dclid`, `yclid`, `ysclid` [K9], `igshid`, `twclid`, `si` on YouTube and Spotify share links.
- **Email-marketing IDs:**
  - Firefox's original strict list: `mc_eid`, `_hsenc`, `mkt_tok`, `oly_anon_id`, `oly_enc_id`, `vero_id`, `__s` [K10].
  - ClearURLs adds `_hsmi`, `hsa_*`, `_kx`, `_cio_id`, `ajs_*`, `sh_kit`, `spMailingID`/`spUserID`/`spJobID`/`spReportId`, `omnisendContactID`, `at_recipient_id`, `trk_msg`, `trk_contact` [K8].
- Brave, Firefox and ClearURLs all keep longer lists that change over time. Firefox updates its list through Remote Settings [K10].
- **Recommendation:** ship a small, versioned list inside the extension (no remote code) and update it with releases. ClearURLs' rules repo is a reference [K11], but check its licence before copying it wholesale.

**C. Harmless parameters to keep:**
- Google Docs `usp=sharing` or `usp=drive_link`, and `edit` or `view` paths.
- YouTube `v=` and `t=`, page anchors, and search `q=`.
- Always keep the path and any functional query, such as a product ID.

---

## Onboarding demo (short note, design rather than research)

- A 3-step interactive demo on first run:
  1. "Your tabs → a group" uses 3 sample tabs created as a real Chrome tab group with `chrome.tabGroups`, then closes them.
  2. "Save & restore" with one tap.
  3. "Share on WhatsApp" builds a sample link and shows a phone-frame preview of what the friend sees.
- Store a demo-seen flag, add a "Replay demo" option in Settings, and keep the demo skippable.
- No Store-policy issue as long as the demo stays within tab management [P2].

## Sources

- C1 ChromeOS LTS release notes ("139/140: Shared tab groups"): https://support.google.com/chrome/a/answer/12239814?hl=en
- C2 Chrome Enterprise previous release notes (search snippet "Users can now collaborate on tabs using the shared tab groups feature"): https://support.google.com/chrome/a/answer/10314655?hl=en-5
- C3 Leopeva64 on X (join dialog through a WhatsApp link; "open Chrome" screen in other browsers): https://x.com/Leopeva64/status/1858271052301762819 , https://x.com/Leopeva64/status/1887352519854072193
- C4 linkapp.one tab groups guide (sharing with people who have Google accounts): https://www.linkapp.one/blog/tab-groups ; Android Authority (invite by email): https://www.androidauthority.com/chrome-tab-group-sharing-preview-3477341/
- C5 Search-result snippets reporting that Chrome 152 fixed a critical Shared Tab Groups flaw (CVE-2026-84353). Secondary; I didn't open the source pages.
- E1 Microsoft, Getting started with Edge Workspaces: https://support.microsoft.com/en-us/edge/getting-started-with-microsoft-edge-workspaces
- E2 https://supasidebar.com/blog/edge-workspaces-vs-tab-groups
- A1 Apple, Share Tab Groups in Safari: https://support.apple.com/guide/iphone/share-tabgroups-iph4a323d663/ios
- O1 OneTab privacy policy: https://addons.mozilla.org/firefox/addon/onetab/privacy/
- O2 OneTab review: https://addons.mozilla.org/en-GB/firefox/addon/onetab/reviews/1637939/
- O3 Indexed shared page example: https://www.one-tab.com/page/5-LuIlsjTuuCnVsedxzU3A
- T1 Toby, Sharing collections: https://help.gettoby.com/support/solutions/articles/66000526364-sharing-collections
- T2 Toby plans: https://help.gettoby.com/support/solutions/articles/66000517041-introducing-toby-subscriptions-plans
- W1 Workona billing: https://www.workona.com/help/subscriptions-billing/
- W2 Workona collaborate: https://workona.com/help/collaborate/
- W3 Workona plans: https://workona.com/plans
- W4 WhatsApp click to chat: https://whatsapp.com/faq/en/general/26000030
- R1 Raindrop public page: https://help.raindrop.io/public-page
- S1 Session Buddy: https://sessionbuddy.com/
- S2 Tabox: https://www.tabox.co/post/how-to-share-chrome-tab-groups-with-someone-else
- G GitHub repo search, 19 Dec 2026 (`gh search repos`); G1 https://www.github.com/cnwangjie/better-onetab/issues/151 ; G2 https://github.com/arfct/itty-bitty ; G3 https://github.com/jstrieb/urlpages
- U1 MDN, URI fragment: https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Fragment
- U2 Compressing websites into URLs: https://leanrada.com/notes/compressing-websites-into-urls/
- U3 Chrome, user activation: https://developer.chrome.com/blog/user-activation
- U4 https://caniuse.com/web-share
- U5 https://web.dev/articles/web-share
- U6 https://developer.mozilla.org/en-US/docs/Web/API/Navigator/share
- L1 Chromium URL display guidelines: https://chromium.googlesource.com/chromium/src/+/HEAD/docs/security/url_display_guidelines/url_display_guidelines.md
- L2 https://lettercounter.org/blog/whatsapp-character-limit-guide/
- L3 https://help.pickyassist.com/general-guidelines/character-limits-whatsapp
- L4 https://mailtomaker.pages.dev/mailto-compatibility
- L5 https://twilio.com/docs/glossary/what-sms-character-limit
- L6 https://support.sendgrid.com/hc/en-us/articles/9298249378075--Message-clipped-Emails-Sent-to-Gmail-Inboxes
- Q1 https://www.thonky.com/qr-code-tutorial/character-capacities
- TG1 https://core.telegram.org/widgets/share
- X1 https://developer.chrome.com/docs/extensions/reference/manifest/externally-connectable
- X2 https://developer.chrome.com/docs/extensions/develop/concepts/messaging
- P1 https://developer.chrome.com/docs/webstore/program-policies/spam-and-abuse
- P2 https://developer.chrome.com/docs/webstore/program-policies/policies
- P3 https://developer.chrome.com/docs/webstore/program-policies/limited-use
- D1 Dropbox, Startup Lessons Learned (slides 30–32): https://www.slideshare.net/slideshow/dropbox-startup-lessons-learned-3836587/3836587
- D2 https://help.dropbox.com/storage-space/how-much-free-space
- D3 https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Schmitt-Skiera-vandenBulte-2011-Referral-Programs-Customer-Value.pdf
- D4 https://help.sunsama.com/docs/billing/overview/referral-program
- D5 https://help.dynalist.io/article/107-referral-program
- D6 https://www.grammarly.com/referral-program-terms
- K1 OWASP: https://community.owasp.org/vulnerabilities/Information_exposure_through_query_strings_in_url
- K2 CWE-598: https://cwe.mitre.org/data/definitions/598.html
- K3 RFC 6750 §2.3 and §5.3: https://rfc-editor.org/rfc/rfc6750.html
- K4 RFC 9700 (OAuth security BCP): https://rfc-editor.org/rfc/rfc9700.html
- K5 PortSwigger, session token in URL: https://portswigger.net/kb/issues/00500700_sessiontokeninurl
- K6 AWS SigV4 query auth: https://docs.aws.amazon.com/AmazonS3/latest/API/sigv4-query-string-auth.html
- K7 Brave query stripping: https://brave.com/privacy-updates-5/
- K8 ClearURLs merge request 90: https://gitlab.com/ClearURLs/rules/-/merge_requests/90
- K9 Firefox bug adding ysclid: https://bugzilla.mozilla.org/show_bug.cgi?id=1787704
- K10 Firefox query stripping list: https://www.ghacks.net/2022/06/29/firefox-remove-known-tracking-parameters-from-urls-in-all-modes/
- K11 https://github.com/ClearURLs/Rules

Size test: a local Node 22 script on 19 Dec 2026 (zlib `deflateRaw` level 9, which is the same format as `CompressionStream('deflate-raw')`, and lz-string 1.5.0) over 20 distinct real-world-style URLs with titles. Rows above 20 tabs repeated URLs, so they were left out as unrealistic.
