# Microsoft Edge Add-ons · Tab Lifeboat (store listing pack)

Status: **ready, waiting for Akhil's tap**, but **blocked first by the name clash** in `README.md`.
This is an extension store, not only a list: the listing needs the same Chrome build uploaded as a package (an agent builds the zip;
Akhil's account uploads it). Nothing has been submitted. Prepared 23 Dec 2026.

## Rules checked (Microsoft Learn)

| Point | Finding | Source |
|---|---|---|
| Cost | "There is no registration fee for submitting extensions to the Microsoft Edge program." | learn.microsoft.com/en-us/microsoft-edge/extensions/publish/create-dev-account (stored copy 13 Dec; also quoted in the 19 Dec organic plan) |
| Account | Partner Center developer account with a personal Microsoft account (Outlook/Live/Hotmail, or one made with GitHub) as owner; work or school accounts not accepted | same |
| Account type | **Individual** recommended: shorter check (display name available). Company type needs company documents and can take days to weeks. The type can't be changed later. | same |
| Review | Certification "can take up to seven business days" | learn.microsoft.com/en-us/microsoft-edge/extensions-chromium/publish/publish-extension (stored copy 13 Dec) |
| Description | 250 to 10,000 characters, per language | same |
| Logo | 1:1, 300×300 recommended, 128×128 minimum | same |
| Screenshots | up to 6, 640×480 or 1280×800 | same |
| Promo tiles | small 440×280 (optional), large 1400×560 PNG (optional) | same |
| Search terms | up to 7 terms, 21 words total, 30 characters each; not shown to users | same |
| Name and short description | come from the package manifest; changing them needs a new upload | same |
| Website | must be our own page, not the store page | same |

Data signal: Tab Lifeboat's main rivals already sell on Edge (OneTab "500,000+" Edge users per the repo note of 4 Dec, not re-checked);
saascity.io lists Edge Add-ons as DR 90 (secondary, unverified). No traffic figure for the Edge store was found.

## Properties page

| Field | Value |
|---|---|
| Category | Productivity |
| Website | https://kalpalabs.dpdns.org/tab-lifeboat/ |
| Support contact | hustlerlobo29@gmail.com (the support address, per the 13 Dec rule) |
| Privacy policy URL | https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html |
| Mature content | No |

## Store listing (English)

| Field | Value |
|---|---|
| Name | from the manifest (`extName` on main: "Tab Lifeboat – Auto-save Tabs & Tab Groups") |
| Short description | from the manifest (same text the Chrome store shows) |
| Logo | `04-extensions/src/public/icon/128.png` (meets the 128 minimum; 300×300 export recommended, agent task) |
| Small promo tile | `04-extensions/store/promo-small-440x280.png` |
| Large promo tile | `04-extensions/store/promo-marquee-1400x560.png` |
| Screenshots (1280×800) | `screenshot-1-save-light.png`, `screenshot-2-proof-light.png`, `screenshot-3-import-light.png`, `screenshot-5-private-light.png` (all in `04-extensions/store/`) |
| YouTube video | none |

**Search terms (7 terms, 15 words, each under 30 characters):**
1. tab manager
2. save tabs
3. restore tabs
4. tab groups backup
5. session manager
6. onetab alternative
7. crash recovery

**Description (about 1,000 characters, inside 250–10,000):**

> A crash, an update or a cleanup can wipe a whole day of work. Tab Lifeboat keeps a copy of your tabs on your computer, all the time, so you can bring them back in one click. No account to make, and it never takes over your new-tab page.
>
> • Save every window, pinned tab and tab group in one click. Saving never closes your tabs.
> • Automatic snapshots every few minutes, without pressing anything.
> • Restore brings back group names, colours and collapsed state.
> • Move in from OneTab or Session Buddy, with a count preview before anything is added.
> • Download one backup file you can keep anywhere. Loading it twice never makes doubles.
>
> Privacy: your tab titles and addresses stay on your computer. No account, no ads. Anonymous usage counts are off until you say yes. Policy: https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html
>
> Free. A paid Pro plan is planned but not on sale; if it opens, its price is shown first.
>
> Before you uninstall, download the backup file: removing any extension deletes its saved data.

The description matches the live 2.6.0 features only. Use `04-extensions/store/listing.md` instead once 2.7 is live on Chrome.

## What Akhil does (about 30 minutes, laptop, plus up to 7 business days of review)

1. After the name decision: open Partner Center with his personal Microsoft account → enrol as **Individual** (free).
2. Upload the zip an agent prepares from the same build as the Chrome store → paste the fields above → submit.
3. When it is live, add "Microsoft Edge" to the AlternativeTo and SaaSHub entries.
