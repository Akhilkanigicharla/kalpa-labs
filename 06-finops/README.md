# 📊 Ledger Peaks · world b6 (Ledger Peaks)

**What it is:** AI cost per customer in ₹ + DPDP / ISO 42001 / EU AI Act evidence pack for Indian AI startups (flagship).
**Status (24 Dec 2026):** Rebuilt as a browser app, `app/` (spec: [docs/ledger-peaks-app-spec.md](docs/ledger-peaks-app-spec.md)): a free, live AI cost X-ray that reads usage exports on the buyer's device, plus the paid audit pack. Held off the live site until Akhil's go (`LEDGERPEAKS_LIVE=1` in `00-hq/launch/stage_apps.sh`); the pack is off sale in `catalog.json`.
**Test-only dependency:** jsdom 25.0.1 (MIT), installed into /tmp by CI for `tests/js/dom_smoke.mjs`; nothing new ships to buyers.
**Price:** India ₹4,999 audit (Akhil confirmed 22 Dec 2026), then ₹1,999 / ₹4,999 / ₹7,999 per month (PLAN.md §2). Abroad (Akhil, 22 Dec 2026): $299 audit, then $49 / $149 / $299 per month.

## What's in this folder

| Label | File or folder | What it holds |
|---|---|---|
| 📋 Plan | [PLAN.md](PLAN.md) | Verdict, customer, unit economics, go-to-market, quests, kill rules, what's needed from Akhil |
| 🔎 Research | [research/](research/) | GitHub repos checked, cloned and run: adopt / learn / avoid |
| 📝 Docs | [docs/](docs/) | Decisions, requirements, sales material |
| 🎨 Design | [design/](design/) | UI design brief and mockups (filled by the build sprints) |
| 💻 App | [app/](app/) | The Ledger Peaks web app (X-ray in a Web Worker, audit pack); served at /ledger-peaks/ |
| 💻 Code | src/ | Price feed, pack content, Python engine, importers, PII scan |

## Research reports
- [research/a7-finops.md](research/a7-finops.md)

## Next steps
See this world's lines in [../00-hq/ROADMAP.md](../00-hq/ROADMAP.md): agent tasks run automatically in the build sprints, CEO tasks show up in the morning brief.
