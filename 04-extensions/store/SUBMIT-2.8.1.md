# Tab Lifeboat 2.8.1 · Chrome Web Store submission sheet

Prepared 31 Dec 2026. Nothing here is sent until Akhil says yes. Read the live store page again on the day you submit.

## Where things stand (checked 31 Dec 2026, 15:20 IST)

- **Live on the store:** version 2.8.0, published 25 Dec 2026 by the "Tab Lifeboat store release" workflow in `publish` mode from `main` at `e0ad6c98`.
- **The store needs a higher number,** so this release is **2.8.1** (`04-extensions/src/package.json`).
- **What 2.8.1 adds over the live 2.8.0:**
  - The Undo bar no longer disappears early (#362).
  - A new user with nothing saved yet sees "Nothing is saved yet" and a **Save my tabs now** button, in place of "Your tabs are safe" (#362).
  - Code-155 fixes (#344).
  - Motion files trimmed.
  - The new store name and summary in all 13 languages (#224). The name becomes "Tab Lifeboat – Auto-save & Restore Tabs".
  - **To land before packing:**
    - Restore points made during the Pro trial are kept when the trial ends (PR 405).
    - Pro staying on while buying is closed, if Akhil says yes to that.
- **Update test:** the store workflow now checks an upgrade from the live 2.8.0 (`e0ad6c98`) instead of 0.7.0. On 31 Dec it passed locally: old sessions are listed, restore works, groups come back and nothing is sent.

## What is wrong on the live listing

The live English description is shown in every language, and three of its lines are wrong:

1. **"No account, no servers, no analytics, no ads."**
   - Since 0.5, anonymous usage counts exist. They are off until the person says yes (checked in `entrypoints/background.ts`: nothing is recorded unless `insights === "yes"`).
   - Feedback goes to PostHog when the person presses Send.
2. **The privacy link and the terms link point to a github.io address that shows the code account.**
   - Both are replaced with the Kalpa Labs pages below.
   - Both pages were opened on 31 Dec. They load, are white and end with "© 2026 Kalpa Labs".
3. **"Pro is not on sale yet: longer snapshot history and backups that run by themselves will come later".**
   - This line stays as it is, unless Pro stays on for everyone while buying is closed (see below).

Every other line stays exactly as it is.

## Step 1 · Store listing tab → Description (paste the whole box)

Copy and paste this. Only the two lines marked ✎ differ from the live text:

```
Lost your tabs to a crash, an update or a "helpful" cleanup? Tab Lifeboat keeps them safe.

• Save every window, pinned tab and tab group in one click. Nothing gets closed.
• Restore brings back tab group names, colours and collapsed state.
• Automatic snapshots every few minutes, kept on your computer.
• Move in from OneTab or Session Buddy, with a preview before anything is added.
• Download one backup file with every session. Restoring it twice never makes doubles.

Privacy: your tabs stay on your computer. No account, no ads. Anonymous usage counts are off until you say yes, and never include your tabs, addresses or titles. Policy: https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html

Free for ever: saving, restoring, imports, the backup file and the last 3 snapshots.
Pro is not on sale yet: longer snapshot history and backups that run by themselves will come later, and the price will be shown before it opens. Terms: https://kalpalabs.dpdns.org/tab-lifeboat/terms.html
```

✎ The changed lines are the "Privacy:" line and the "Terms:" link at the end of the "Pro is not on sale yet" line.

**Only if Akhil says yes to Pro staying on while buying is closed,** use this "Pro" line instead:

```
Pro is not on sale yet, so every Pro feature stays on for you until it is. Before buying opens, Tab Lifeboat will tell you 14 days ahead and show the price. Terms: https://kalpalabs.dpdns.org/tab-lifeboat/terms.html
```

The name and the short summary come from the package (#224), so they need no typing.

## Step 2 · Privacy tab

| Field | Set it to |
|---|---|
| Privacy policy URL | `https://kalpalabs.dpdns.org/tab-lifeboat/privacy.html` (now github.io) |
| Data types | Keep **Personally identifiable information**, **Web history** and **User activity** ticked. Also tick **Location**: when someone turns usage counts on, PostHog works out their country from the connection and does not store the IP address. The policy already says this. |
| Single purpose, permission notes | No change: 2.8.1 asks for no new permission. The manifest's permissions are the same as 2.8.0's. |
| The three "not sold / not unrelated / not for credit" boxes | Keep ticked. |

## Step 3 · Send the package

After Akhil's yes:

1. 405 (and the Pro decision, if yes) merge into `main`.
2. The "Tab Lifeboat store release" workflow runs on `main` in `publish` mode. It runs every test, builds 2.8.1 and sends it for review.
3. Google reviews it. The store page shows 2.8.1 once Google approves it.

The listing text in steps 1 and 2 is typed in the Developer Dashboard. The workflow only sends the zip ([store-publish.md](../docs/store-publish.md), line 25).

## After it is live

Read the public store page and check the following:

- The version reads 2.8.1.
- The description has no "no analytics" line.
- Both links open kalpalabs.dpdns.org.
- The privacy link under "Privacy" is the kalpalabs.dpdns.org one.
