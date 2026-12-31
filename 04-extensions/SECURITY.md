# Security policy: Tab Lifeboat

## Reporting a problem
Email **hustlerlobo29@gmail.com** with "Tab Lifeboat security" in the subject. Please include the version (shown at
`chrome://extensions`), what you did, and what happened. We read every report, reply as soon as we can, and tell you when a fix ships.
Please give us 30 days before you publish details. We don't run a paid bounty.

## What the extension does and doesn't do
- **Your tabs stay on your computer.** Saved sessions live in the browser's own database (IndexedDB) on your computer.
  Nothing is sent anywhere unless you turn on Google Drive backup (Pro), and then it goes only to a hidden app folder in
  your own Drive.
- **Locked backups are locked on your computer.** Locked Drive backups and locked backup files use AES-GCM-256 with a
  key made from your passphrase (PBKDF2-SHA-256, 600,000 rounds), all in the browser's own WebCrypto. The passphrase
  is never stored or sent. If it is lost, nobody can open the locked file, including Kalpa Labs.
- **Minimum permissions.** `tabs`, `tabGroups`, `alarms`, `storage`, `unlimitedStorage`, `contextMenus`, `favicon`,
  `sidePanel`; `downloads` and `identity` are asked for only when you turn on the daily backup file or Google Drive.
  No access to the pages you visit: no content scripts, no host permissions, no web-accessible resources.
- **No remote code.** Everything that runs ships inside the extension package. The page security policy allows only
  the extension's own scripts.
- **Restore points are checked.** Each restore point is sealed with a SHA-256 of its tabs and test-restored when it is
  saved and whenever you press "Check them all now"; a copy that doesn't match is shown as needing a look, never
  dropped silently.

## Checks on every change
Unit tests (`npm test`), type check, lint, and real-Chrome tests run in CI on every push; `tests/v28-security.test.ts`
fails the build if a permission, content script, web-accessible resource or remote-code path is added.
