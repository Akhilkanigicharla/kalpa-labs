# Night-shift coder queue (A505)

The Claude Code coder on the second Oracle server takes the first open line, works on its own branch and opens a
DRAFT pull request for Akhil to review. It never merges, deploys, posts or touches `.github/` or secrets.
It runs twice a day on free OpenRouter models, so keep each task small and specific (one file or one fix).
Add a task as `- [ ] what to do, which files`. A delivered task stays here; the coder remembers it on the server.

- [ ] In 00-hq/oracle-coder/README.md, add a short "How to add a task" section that matches this queue file's rules.
