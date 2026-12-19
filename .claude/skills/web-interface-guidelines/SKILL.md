---
name: web-interface-guidelines
description: Review Kalpa Labs UI code (HTML, CSS, JS, JSX/TSX) against Vercel's Web Interface Guidelines (accessibility, focus, forms, motion, typography, performance, touch, dark mode, i18n). Use when asked to "review my UI", "check accessibility", "audit design", "review UX" or before ticking any customer-facing page. Kalpa rules in KALPA.md win where they differ.
argument-hint: <file-or-pattern>
---

# Web Interface Guidelines review (Kalpa copy)

1. Read `KALPA.md` in this folder first. Kalpa's design system and checks win over any rule here.
2. Read the rules in `references/command.md` (MIT, Vercel Labs, pinned in `SOURCE.txt`). Do not fetch rules from the network.
3. Read the files the user named. If none were named, ask which page or folder to review.
4. Check every rule in `references/command.md`, then the Kalpa overrides in `KALPA.md`.
5. Report findings grouped by file in `file:line - finding` form, as `references/command.md` shows. Say "pass" for a clean file.

Where `references/command.md` says `$ARGUMENTS`, use the files or pattern asked for.

To update the rules: take the newest commit of vercel-labs/web-interface-guidelines, download `command.md` at that commit, read the diff for anything that fights KALPA.md or asks for network calls, then update `references/command.md`, the hash in `SOURCE.txt` and the row in `../THIRD_PARTY.md`. `00-hq/tools/test_web_guidelines_skill.py` fails if the file and the recorded hash drift apart.
