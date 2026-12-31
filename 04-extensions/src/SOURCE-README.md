# Tab Lifeboat: how to build the Firefox package from this source

For addons.mozilla.org reviewers. The add-on is written in TypeScript and bundled with WXT (Vite), so the files in
the package are generated; this folder is the full source.

1. Ubuntu 24.04 (any recent Linux or macOS works), Node.js 22 or 24, npm 10 or 11.
2. `npm ci`
3. `WXT_LICENCE_PUBLIC_KEY='<the value given in the reviewer notes>' npm run zip:firefox`
   (a public key, used only to check Pro licence signatures; with it empty the build still works, Pro keys just stay off)
4. The package is `.output/tab-lifeboat-<version>-firefox.zip`; the unpacked files are in `.output/firefox-mv3/`.

Checks we run on every change: `npm test` (unit tests), `npx web-ext lint -s .output/firefox-mv3`, and
`node tests/review/firefox.review.mjs` (installs the package in real Firefox, saves and restores tabs and a tab group).

No remote code is loaded. Network use: the person's own choices only (Pro licence check with our server, optional
usage counts and feedback after Firefox's own consent question). Third-party code: see THIRD-PARTY.txt in the package.
