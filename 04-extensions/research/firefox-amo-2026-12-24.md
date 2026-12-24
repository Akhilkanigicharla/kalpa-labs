# Firefox (addons.mozilla.org) for Tab Lifeboat, 24 Dec 2026

Asked by Akhil, 24 Dec 2026: Edge did not let him in, he wants Firefox. Read on 24 Dec 2026 (Mozilla's own pages):
- extensionworkshop.com/documentation/develop/firefox-builtin-data-consent/ (data consent, mandatory for new add-ons since 3 Nov 2025)
- extensionworkshop.com/documentation/publish/source-code-submission/ (bundled/minified code needs the source + build steps)
- extensionworkshop.com/documentation/publish/add-on-policies/ (payments must be disclosed, privacy policy if data leaves the device)
- extensionworkshop.com/documentation/develop/web-ext-command-reference/ (`web-ext sign --channel=listed`)
- MDN browser_specific_settings, tabs.group (Firefox 138), tabGroups (Firefox 139), externally_connectable (not in Firefox)
- addons.mozilla.org listing of "Tab Lifeboat: Auto Tab Backup & Session Restore" by nexware s.r.o. (slug tab-lifeboat)

## What changed in our build
| Area | Chrome | Firefox build (v2.9 branch) |
|---|---|---|
| Manifest | V3 service worker | V3 with background scripts (WXT `-b firefox --mv3`) |
| Add-on id | store id | `tab-lifeboat@kalpalabs.dpdns.org`, permanent once listed |
| Minimum version | — | Firefox 140 (ESR): built-in data consent + tab groups |
| Data consent | our own opt-in | required `none`; optional technicalAndInteraction, personalCommunications, personallyIdentifyingInfo, each asked by Firefox only when the person turns insights on or presses Send on feedback (lib/consent.ts) |
| Tab groups | yes | yes (Firefox 139+ API), checked by the real-Firefox test |
| Site icons | Chrome's own cache | letter tiles (Firefox has no /_favicon/) |
| Side panel | yes | no (popup only) |
| Google Drive backup + sync | yes (when the client id is set) | "not yet": needs a Firefox redirect address added to the Google client |
| Pro key after checkout | thank-you page hands it over | the buyer pastes the key from the receipt (externally_connectable is not in Firefox) |
| Usage insights / feedback | opt-in | opt-in plus Firefox's own question |

## Linter
`web-ext lint` (web-ext 10.8.0, 24 Dec 2026): 0 errors, 0 notices, 1 warning: Firefox for Android only gained
data_collection_permissions in 142. We list for desktop only, so it does not apply.

## The name
Mozilla's policies do not forbid two add-ons with the same display name. Checked in AMO's own code (github.com/mozilla/addons-server, devhub/forms.py and addons/utils.py, 24 Dec 2026): the submit form refuses a slug already in use and Mozilla trademarks in names, and I found no duplicate-name check there (bugzilla 1173607 from 2015 still described one for listed add-ons; the first real submission will show for sure). Each listing has a unique address (slug)
and `tab-lifeboat` belongs to nexware s.r.o.'s "Tab Lifeboat: Auto Tab Backup & Session Restore" (same idea: auto
backup, restore, Pro one-time price, also on Chrome and Edge). Ours needs another slug, e.g. `tab-lifeboat-kalpa`.
Akhil chose to keep the name on 23 Dec. The risk to weigh is buyers confusing the two, and a trademark complaint
if nexware holds a mark; that is a legal question, not a Mozilla rule.

## First listing: API or by hand
Mozilla allows both: `web-ext sign --channel=listed` with an API key and metadata, or the Developer Hub form.
The first listing should be done by hand: it needs the Distribution Agreement accepted in the browser, the slug,
categories, the "requires payment" tick, the privacy policy and the source-code upload with reviewer notes, all of
which are one-time choices best seen on screen. Later updates can go by API (needs an API key pair that Akhil makes at
addons.mozilla.org/developers/addon/api/key/ and saves as GitHub secrets). No such keys are used by any workflow today.
