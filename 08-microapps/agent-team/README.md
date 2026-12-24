# Agent Team Template (b8)
A GitHub repository template that runs a small AI team on free models, sold at /agent-team/ (off sale until Akhil's go).
- Spec: `SPEC.md` · research: `../research/agent-team-template-research-2026-12-23.md`
- Storefront + download page: `00-hq/site/agent-team/` · delivery functions: `00-hq/site/netlify/functions/at-*.mjs`, `_agentteam/`
- Upload guard for the sold zip: `tools/upload_zip.mjs` (the template's own code is private and never committed here)
- Tests: `node --test 00-hq/site/tests/agentteam.test.mjs 08-microapps/agent-team/tools/upload_zip.test.mjs`
