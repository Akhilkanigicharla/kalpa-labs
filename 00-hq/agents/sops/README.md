# Role SOPs (A478, 11 Dec 2026)

Kalpa's own role sheets, used by `runner.py` as the agent's playbook when a task names them (`playbook: "<file name>"`).
Each one follows the MetaGPT pattern (Hong et al. 2023, arXiv 2308.00352: standard operating procedures written into the
prompt cut errors that pile up between agents) and the agency-agents shape (deliverable + success measure):
inputs it may use, steps, the exact output, and what makes it fail. They add roles a real company has and Kalpa's team
lacked: bookkeeping, legal check, product manager, code security review. All drafts are held for Akhil; no agent sends,
posts, pays or files anything.

| File | Agent | Kind (model route) |
|---|---|---|
| bookkeeper.md | Nidhi | extract |
| compliance-checker.md | Nyaya | review |
| product-manager.md | Disha | reasoning |
| security-reviewer.md | Probe | code |
