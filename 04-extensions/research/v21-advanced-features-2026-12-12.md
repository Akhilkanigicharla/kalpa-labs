# Tab Lifeboat: advanced features it lacks (research 12 Dec 2026)

All pages were read on 12 Dec 2026 unless a date is given. [1src] means only one source backs the claim. I could not read Reddit directly because the search proxy refused reddit.com, Firecrawl had no credits left, and GitHub API access was blocked. The Reddit quotes below are as cited by supasidebar.com, so they come second-hand.

Permission baseline (from the Chrome permissions list, https://developer.chrome.com/docs/extensions/reference/permissions-list): `sidePanel`, `idle`, `alarms`, `storage`, `unlimitedStorage`, `contextMenus`, `scripting`, `activeTab`, `offscreen` and `system.memory` show **no install warning**. `tabGroups` shows "View and manage your tab groups", `notifications` shows "Display notifications", `history` and `bookmarks` show their own warnings, and `chrome.processes` (per-tab memory) is **Dev channel only** (https://developer.chrome.com/docs/extensions/reference/api/processes).

## Ranked features

**1. Always-on side panel: live tabs, tree and spaces in one place**
- What: a persistent panel showing live windows and tabs as a tree (parent and child, using `openerTabId`), with groups and saved sessions below. It is used to switch tabs, not only to save them.
- Who has it: the Arc sidebar, Sidebery (Firefox only), Tabs Outliner (a separate window) and Pinebery (9 users). Chrome's own vertical tabs reached stable on 8 Apr 2026 with no tree or saved sessions mentioned (https://chromeunboxed.com/google-is-officially-rolling-out-native-vertical-tabs-to-the-stable-version-of-chrome/).
- Evidence:
  - On Arc: "I miss Arc's sidebar the most. Everything else I can live without." (r/ArcBrowser, quoted at https://supasidebar.com/blog/switching-from-arc-browser)
  - On Tabs Outliner: "Even something as basic as integrating the window into Chrome isn't done." (Isaac Lewis, Dec 2024, https://chromewebstore.google.com/detail/tabs-outliner/eggkanocgddhmamlbiijnphhppkpkmkl/reviews)
- On-device: yes. Uses `sidePanel` (no warning) plus `tabs` (already held).

**2. Smart suspend that never loses tabs**
- What: auto-discard idle tabs on a timer, with protection for audio, pinned and recently used tabs and a per-site allow-list. Adds "discard all in this window" and a right-click "suspend". Uses native `tabs.discard`, so tabs stay real tabs. The Great Suspender wrapped tabs in its own URL, and when it was pulled, "those tabs have practically been lost" (https://www.slashgear.com/the-great-suspender-chrome-extension-removed-for-being-malware-tabs-lost-04658271, Feb 2021).
- Who has it: Auto Tab Discard (about 100K users, 4.2), Workona, Vivaldi hibernation, and Chrome Memory Saver (no rules per window or group).
- Evidence, Auto Tab Discard reviews (https://chromewebstore.google.com/detail/jhnleheckmknfcgijgkadoemagpecfol/reviews?hl=en):
  - "protect the tab I was just using (set a time in minutes)"
  - "discard ALL tabs in this window"
- On-device: yes. Uses `tabs.discard`, `autoDiscardable` and `lastAccessed` (Chrome 121+), plus `alarms`; none adds a warning (https://developer.chrome.com/docs/extensions/reference/api/tabs). It cannot show true memory per tab on stable Chrome.

**3. Arc-style auto-archive of idle tabs**
- What: tabs left idle for more than N hours (Arc's default is 12, https://resources.arc.net/hc/en-us/articles/19228855311127) close themselves into a searchable "Archive" with one-click restore.
- Who has it: Arc and Tab Wrangler.
- Evidence: "The auto-archiving feature alone changed my browsing habits more than any Chrome extension ever did", and the same reviewer's average open tabs were about 72 in Chrome (Oct 2024) and about 14 in Arc (Apr 2026) (https://dev.to/pickuma/arc-browser-review-18-months-with-a-browser-that-thinks-differently-26o1) [1src: one reviewer, two browsers, not a before-and-after inside Arc; corrected in the 12 Dec 2026 fact check].
- On-device: yes. Uses `lastAccessed`, `alarms` and storage. It reuses Tab Lifeboat's existing history and trash, which is a natural fit.

**4. Spaces: one-click context switch**
- What: named spaces (Work, Study, Client X). Switching saves the current window, swaps in the other space and suspends the old one.
- Who has it: Workona (core feature, https://addons.mozilla.org/firefox/addon/workona/), Arc, Zen (https://zen-browser.app), Edge, Vivaldi and Opera.
- Evidence: Spaces sit second on Arc users' "miss" list (supasidebar, above). Workona's whole product is built on them.
- On-device: yes, with `windows`, `tabs` and `tabGroups` (if already declared).

**5. Command palette (Ctrl/Cmd+K) over everything**
- What: a fuzzy search box that finds open tabs, saved sessions, archive and snapshots, with actions such as "move to space", "suspend" and "restore".
- Who has it: the Arc Command Bar, Vivaldi Quick Commands, and Chrome Tab Search (open and recently closed tabs only).
- Evidence: the reviewer uses the Command Bar "about 35 times a day" (dev.to, above) [1src].
- On-device: yes, with `commands`. Keep browser history out of it to avoid the `history` warning.

**6. Snooze tabs ("bring this back Monday 9 am")**
- Who has it: Tab Snooze MV3 (about 4K users, **4.9 from 143 ratings**, https://chromewebstore.google.com/detail/tab-snooze-manifest-v3/kgnigbfnfjgpfaiaafcbgdkpalapiinb?hl=en-US) and SigmaOS ("H" to snooze, https://www.fastcompany.com/90669133/radical-browser-tabs-sigmaos).
- On-device: yes, with `alarms`. It should reopen the tab and badge the icon. Skip `notifications`, which would add a warning.

**7. Lazy restore for big sessions**
- What: restoring 200 tabs should not freeze the PC. Tabs appear but load only when clicked.
- Who has it: Tab Session Manager, where it is on by default (https://www.ghacks.net/2019/08/16/tab-session-manager-is-an-add-on-that-saves-your-windows-and-tabs/).
- Evidence: Session Buddy reviews report "it now crashes chrome anytime i try to restore a session buddy group" (Jul 2024, https://chromewebstore.google.com/detail/session-buddy/edacconmaakjimmfgnblocblbcdcpbko/reviews).
- On-device: partly. Chrome's `tabs.create` has **no `discarded` option** (tabs API page, above), so the workaround is create, then discard straight away, or a lightweight placeholder page. Prototype and measure it first.

**8. Two-way sync across computers**
- What: Tab Lifeboat already backs up to Drive. This adds live merge between PCs through the same app folder.
- Who has it: Workona, Toby and Tab Session Manager. Session Buddy (1M users) has no sync: its data stays on the device, and its "Understanding and Preventing Data Loss" page says a cloud option with sync is being built (https://sessionbuddy.com/data-reliability; source corrected in the 12 Dec 2026 fact check).
- Evidence: a Tabs Outliner reviewer cites "cloud sync and automated snapshots" in a rival as the missing piece (Dec 2024, review page above).
- On-device: free, and the user's own Drive does the storing. No new permission, because Drive is already used.

**9. On-device AI grouping and naming**
- What: one click sorts the open tabs into named, coloured groups, working from titles and URLs only. Rules based on domain or opener tab are the fallback.
- Who has it:
  - Chrome Tab Organizer: needs Google sign-in and launched "starting in the U.S." in Jan 2024 (https://techcrunch.com/2024/01/23/google-chrome-gains-ai-features-including-a-writing-helper-theme-creator-and-tab-organizer). Corrected 12 Dec 2026: Google's help page now lists "Organize your tabs" among features that may use on-device AI (https://support.google.com/chrome/answer/16961953), and where it is offered today is unsettled (sources say US only, or "a supported region").
  - Opera Tab Islands: automatic, on by default (https://www.opera.com/features/tab-islands)
  - Toby "Smart features": paid plans only
- Evidence: big browsers ship it by default, but the stand-alone AI tab extensions I checked have tiny adoption: 5 users (https://chromewebstore.google.com/detail/fenndkmfmgdkhlcdmcodgfnopkagigfn) and 19 users (https://chromewebstore.google.com/detail/hcpbchmdcjbgbmjihnenbfalepcdncnb). So it should be a free add-on, not the headline.
- On-device: yes, through the Prompt API, which has been available to extensions since **Chrome 138**. It needs no manifest permission. Hardware: GPU with more than 4 GB VRAM or 16 GB RAM, 22 GB free disk. Languages: en, ja, es, de, fr (https://developer.chrome.com/docs/ai/prompt-api). Many Indian budget laptops will not qualify, so the rules fallback is required.

**10. "Where was I?" session brief, offline**
- What: when a session is opened, show a 3-line summary: what the user was researching and which tabs matter.
- Who has it: Chrome AI Mode "ask about your tabs" (cloud, signed in, https://support.google.com/chrome/answer/17025061), Gemini for tab groups (Canary only, July 2026, https://www.androidauthority.com/chrome-tab-group-gemini-integration-3689297/) and Opera islands summaries. **Nobody offers it offline and private.**
- On-device: yes, with the Summarizer or Prompt API (Chrome 138 for extensions, https://developer.chrome.com/docs/ai/built-in-apis), working from titles and URLs. Reading page text would need host permissions, so leave that out.

**11. Notes and to-dos on sessions and tabs**
- Who has it: Tabs Outliner ("names and notes", Jace V, Dec 2024, review page above), Toby (notes with checklists, https://chromewebstore.google.com/detail/toby-for-chrome/hddnkoipeenegfoeaoibdmnaalmgkpip) and SigmaOS ("D" marks a tab done).
- On-device: yes, with storage only.

**12. Keep the tab tree when saving**
- What: save and restore the parent and child structure of tabs, not a flat list.
- Who has it: Tabs Outliner and Sidebery.
- Evidence: "The tree-style structure is incredibly helpful" (Paul Edison, Dec 2024, review page above) [1src].
- On-device: yes, from `openerTabId`, re-linked on restore.

**13. Save and restore split views**
- What: Chrome 155 added a split-view API for extensions (`splitWithTabId`, `tabs.createSplit`, `splitViewId`), with **no permission needed** (https://developer.chrome.com/blog/split-view-api-extensions?hl=en).
- Who has it: Vivaldi saved sessions keep the layout (https://vivaldi.com/features/tab-management/). I found **no Chrome session manager doing it**, so this is an innovation.
- Evidence: one Arc user uses split view "4-6 times a day" (dev.to) [1src].
- On-device: yes.

**14. Tab budget and focus nudges**
- What: a tab-count badge and a soft limit per window ("you're at 40, archive the 10 oldest?").
- Who has it: xTab (about 40K users, 3.9, https://chromewebstore.google.com/detail/amddgdnlkmohapieeekfknakgdnpbleb).
- Evidence: the user count is the only signal. I found no written reviews.
- On-device: yes.

**15. Session diff ("what changed since this morning")**
- What: compare any two auto-snapshots and show tabs added, closed and moved, with one-click restore of only the lost ones.
- Who has it: **nobody found** (innovation). It extends Tab Lifeboat's existing timeline and its 90-day snapshot history.
- Evidence of the pain behind it: OneTab 1-star reviews from 2026, such as "after the latest update, I've lost ALL my sessions" (29 Nov 2026) and "Newest update wiped years of accumulated tabs" (https://addons.mozilla.org/en-GB/firefox/addon/onetab/reviews/?score=1).
- On-device: yes, from local data.

Left out on purpose:
- Real-time team sharing (Edge Workspaces needs a Microsoft account and a server, https://pureinfotech.com/use-workspaces-share-tabs-microsoft-edge/). It cannot be free and on-device.
- Per-tab memory display, because `processes` is Dev-channel only.

## Build first

1. **Side panel with live tree and spaces (#1 and #4).** It has the strongest user signal (the most-missed Arc feature), Chrome's native vertical tabs have no tree, and it needs only `sidePanel` with no warning.
2. **Smart suspend plus auto-archive (#2 and #3).** Users love both and both are proven. The "never lose a tab" angle uses native discard, unlike the Great Suspender, and fits the Lifeboat brand.
3. **Command palette (#5).** Cheap to build, it ties sessions, archive and snapshots together, and it is what daily users reach for.
4. **Offline AI grouping plus "Where was I?" brief (#9 and #10).** This is the private, free alternative to Chrome's cloud and sign-in versions. It needs the rules fallback for low-end hardware.
5. **Session diff and split-view save (#15 and #13).** No competitor found for either, both are cheap to build on existing snapshots, and they make good Pro hooks.
