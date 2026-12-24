# Night-shift coder queue (A505)

Since 24 Dec 2026 new build work goes to `00-hq/autoship/build-tasks.json` (the free builder tests and merges it). This coder is the spare.

The Claude Code coder on the second Oracle server takes the first open line, works on its own branch and opens a
DRAFT pull request for Akhil to review. It never merges, deploys, posts or touches `.github/` or secrets.
It runs twice a day on free OpenRouter models, so keep each task small and specific (one file or one fix).
Add a task as `- [ ] what to do, which files`. A delivered task stays here; the coder remembers it on the server.

- [ ] In 00-hq/oracle-coder/README.md, add a short "How to add a task" section that matches this queue file's rules.
- [ ] In 00-hq/oracle-coder/README.md, add a "How to add a task" section (3-5 lines) that repeats the rules at the top of 00-hq/agents/coder-queue.md.
- [ ] A521 (assigned by Claude, 22 Dec): in 00-hq/tools/legal_pages.py add one Terms clause: the site's text, design, code, prompts and data may not be copied, scraped or used to train or build a competing product; keep the existing "for your own use" line. Add a test for the clause in 00-hq/site/tests/test_legal_pages.py. Draft only; the legal team reads it before anything goes live.
