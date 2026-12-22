# Autoship: Kalpa improves and ships its live site by itself (19 Dec 2026)

Akhil, 19 Dec 2026: "Make sure searching enhancing and updating and pushing into production all in automate jobs even your
tokens out the deployment must be happen" and "Run everything on Oracle or n8n or GitHub".

**Short answer:** finding improvements, writing the change, checking it, merging it and putting it live all run on free
GitHub runners, started by the Oracle timer, with free models (OpenRouter, Groq, Gemini, Cloudflare through
`00-hq/agents/runner.py`). No Claude session and no Anthropic key anywhere (`00-hq/tools/test_no_claude_runtime.py` checks).

## What runs when (IST)

| Time | Job | What it does |
|---|---|---|
| 09:55 | `autoship.yml` (research + build) | Lighthouse (mobile) on the live pages, engineering / SEO / design-polish checks, open bugs and the top GitHub projects for each product; a free reasoning model proposes at most 2 small changes per product. A proposal is kept only if its evidence is one of those real lines. Then one change is coded. |
| 15:55 | `autoship.yml` (build) | Codes one more ready proposal. |
| 20:25 | `autoship-deploy.yml` | Puts new autoship changes live, if every condition below holds. |

The Oracle timer (`00-hq/n8n-oracle/kalpa_timer.py`) starts them; `oracle-backup.yml` starts any slot Oracle missed;
`worlds-health` warns if either has not run green for 28 hours.

## The path of one change

1. **Research** writes a proposal to `queue.json`: title, why, evidence (a real finding), files, what to change.
2. **Code**: a free coding model returns exact search/replace edits; each must match its file exactly once.
3. **Gate 1, rules** (`policy.json`): at most 3 files and 60 changed lines; only the allowed pages (home, 404, kit shop
   index, tap feedback, study tracker screens and their tests); no line that mentions a price, payment, refund, terms,
   secret, token, password, outside script, iframe or eval; a logic file (.js/.py) needs a test in the same change.
4. **Gate 2, checks** on that exact commit: Kalpa quality (gitleaks, TruffleHog, actionlint, every world's tests, the
   390 px tap sweep in light + dark, SEO, design polish, engineering checks, ReDoS, the no-Claude guard), sloplint and
   lighthouse. All must pass.
5. **Gate 3, review**: a free model from another family than the coder reads the diff and must answer APPROVE.
6. **Merge**: squash onto main with an `Autoship-Id:` line (as a pull request when GitHub lets Actions open one).
   At most 2 merges a day.
7. **Deploy** (20:25): stage the site (`00-hq/launch/stage_site.sh`, the DEPLOY-SITE.md recipe), draft deploy that
   visitors never see, pen test + 390 px tap sweep on the draft, production, live smoke + pen test from outside. If the
   live check fails, the last good deploy is restored (no Netlify credit). A Telegram note says what went live.

## What it may never change

Secrets, prices, payment settings and functions, legal and policy pages, customer messages, workflows, `netlify.toml`,
headers, the sitemap and robots file, the tracker's service worker, and its own rules (`00-hq/autoship/`). A proposal
that needs any of these is kept as `needs_sir` and waits for Akhil.

## When it deploys

Only when all hold: not paused; the staged site differs from what is live; **every** site change since the live commit
was made by autoship inside the rules (anything else, such as a merged payments or content PR, is held, and Akhil gets
one Telegram note listing it); the checks passed on that commit; the Netlify budget allows it (`deploy_budget.py`: the
240-credit cap, one deploy a day, one deploy kept back for Akhil, at most one automatic deploy every 2 days).

## Akhil's switches (from the phone, in the Kalpa Telegram bot chat)

| Command | Effect |
|---|---|
| `/shipoff` | Pause: no research, no code, no merges, no deploys |
| `/shipon` | Resume |
| `/shipgo` | The held site changes on main now may go live at the next 20:25 check (checks and budget still apply) |
| `/shipstatus` | Ideas ready, merged, waiting for him; last deploy |

The commands are read every 30 minutes (06:45-23:15 IST) by the marketing autopilot's Telegram reader (one bot, one
reader). Second switch: GitHub variable `AUTOSHIP` = `off`.

## Needs from Akhil (once, laptop)

- GitHub secret `NETLIFY_AUTH_TOKEN` (Netlify > User settings > Applications > personal access token). Until it is
  set, everything up to the deploy runs and the deploy job sends a reminder at most every 3 days.
- Optional: GitHub > Settings > Actions > General > "Allow GitHub Actions to create and approve pull requests", so each
  merge also leaves a pull request on GitHub. Without it autoship squashes onto main directly (same gates).

## Files

`autoship.py` (all steps, standard library), `policy.json` (rules; only Akhil changes it), `queue.json` (proposals),
`state.json` (live commit, last deploy), `control.json` (pause / go), `lighthouse.sh`, `test_autoship.py`.
Workflows: `.github/workflows/autoship.yml`, `.github/workflows/autoship-deploy.yml`.
A pull request that touches these files runs a full rehearsal: real research, real coder, real gates on a throwaway
branch, real review; it never merges and never deploys.
