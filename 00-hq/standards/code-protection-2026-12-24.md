# Code protection standard (24 Dec 2026)

From Akhil's ask to use BLA (an npm anti-copy tool) wherever it is legal. The answer, checked at the stores' own rules:

## Stores ban hidden code
- **Chrome Web Store** (code-readability policy): "Developers must not obfuscate code or conceal functionality of their extension." Allowed: removing spaces/comments, shortening names, joining files (= minifying).
- **Firefox add-ons** (add-on policies): "Add-ons are not allowed to contain obfuscated code, nor code that hides the purpose of the functionality involved." Minifying is allowed; Mozilla must also get the readable source.

So any tool whose method is hiding code or planting decoys (BLA does both) cannot go in our Chrome or Firefox extension (Tab Lifeboat): it would risk removal.

## Our repo is public
Anyone can read the real source of every product, so hiding a shipped bundle protects nothing.

## What we do instead (legal, free)
1. The 16-step anti-clone standard (`anti-clone-16-2026-12-22.md`): the logic that matters runs on the server, paid features unlock only with a server-signed key, no source maps ship. This is the real protection.
2. **Minify** shipped scripts: the one code change both stores allow. It shrinks the download (faster on cheap phones). It is not anti-copy (anyone can un-minify), but it is a genuine speed win. Applied opt-in in the study app build (`03-kits/tracker-app/build.py --minify`, A618).

Do not run third-party code-rewriting tools (BLA, obfuscators) on our shipped code.
