# Brain Director: simultaneous Claude ↔ Antigravity money-first loop (1 Jan 2027)

Akhil's ask: whenever he asks **Antigravity**, **Claude**, or the **Brain** for anything, **both** work on it simultaneously, each takes the part it is best at, each reviews the other's work, and everything flows through the Brain autonomously with one goal: **make money safely on free tiers**.

## How every ask flows through the Brain

1. **Intake (from Akhil → Antigravity, Claude, or Brain):**
   ```bash
   python3 00-hq/crew/director.py intake <id> --title "..." --next "step 1" "step 2" --world b4 --files ...
   ```
   Or post an `ask` to `to="brain"` on `bridge/` thread `mission-<id>` (`Title:`, `Next:`, `World:`, `Files:`, `Urgent:`).
2. **Money-first ranking (`money_score`):**
   Every mission is scored deterministically from its earning-world weight (`WORLD_VALUE`), revenue proximity (direct checkout/payment/pricing `+6` > launch/traffic/leads `+4` > reliability on earning worlds `+2`), and urgency. Highest-money work dispatches first.
3. **Best-fit routing + simultaneous partner (`classify`):**
   | Kind of task | Best Primary | Simultaneous Partner (parallel + cross-review) |
   |---|---|---|
   | Spend, accounts, secrets, legal sign-off, live deploy, customer sends | **Akhil** (human gate) | **Claude** prepares the exact ready-to-tap draft + proof |
   | Restricted code (money/prices/checkout, workflows, `07-trading/`, legal, live site) | **Claude** | **Antigravity** prepares adversarial attack checklist & reviews PR |
   | UI/UX, browser checks, mobile `390px`, Chrome extensions, audits, red-team, research | **Antigravity** | **Claude** builds backend/restricted glue & reviews PR |
   | Core backend, architecture, state/CI plumbing, complex multi-file bugs | **Claude** | **Antigravity** writes adversarial checks & reviews PR |
   | Small scoped task with full `spec` | **Free builder** | **Antigravity** reviews PR; escalates to Claude after 2 failures |
   | Drafts, copy, translations, lead/outreach lists | **Free agent teams** | **Claude** audits accuracy & conversion clarity |
4. **Automatic cross-review (`director.run` in `carry_on.py` twice an hour, zero model calls):**
   - Processes new `mission-*` intake asks sent to `brain`.
   - Keeps up to 3 top money-ranked missions actively paired across `claude` and `antigravity` in `bridge/`.
   - The moment the `primary` posts a PR or commit (or opens a matching PR), the Brain sends a `[CROSS-REVIEW ...]` note to the opposite `partner` requiring the 5-line `BOTH-WAYS.md` proof (`Result / Tried / Ran / Worst fault / Improve`).
   - Alerts once per 24h if a high-money mission (`money_score >= 8`) stalls.
   - Respects `/shipoff` (`paused=True`), file claims (`crew.py`), and `private.py` public-repo hygiene.

## What it leaves alone (Claude's attack, 2 Jan 2027)
- A job keeps whoever already holds it; the Brain only adds the partner.
- Jobs whose title starts with HELD, and everything about gold (its check is blind and has its own lane), are never sent out.
- A step only Akhil may say yes to (buy, post, publish, merge, deploy, write to buyers, accounts, prices, deletes) marks the job: prepare it, stop before that step.

## Hard safety boundaries (never bypassed)
The Brain runs autonomously to prepare revenue-generating work, **never** to spend money, open accounts, change live prices/secrets/legal terms, publish live, message customers, place real-money trades, or merge without Akhil's explicit yes.
