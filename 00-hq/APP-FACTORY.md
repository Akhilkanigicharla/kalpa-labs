# The Kalpa App Factory loop (A482)

From Akhil's reel "App Factory Part 8" (11 Dec 2026): any bug, ask or feature goes into a queue, agents work it inside a
harness (context → act → verify), a person decides at a review gate, and every finished or failed task leaves a lesson so
the next one starts further ahead. The reel shows a simulation and gives no code, so this is our own build of the idea.
Every world (b1…b8 and HQ) runs the same loop.

## The four stages and where they live

| Stage | Free-model agents (run by themselves, twice an hour) | Claude build sessions |
|---|---|---|
| 1 Context: work queue | `00-hq/tasks/<world>.json`, filled daily by `agents/feeder.py` | `00-hq/ROADMAP.md` Agent queue, `node 00-hq/agents/tasks.js next` |
| 2 Act: harnessed loop | `agents/runner.py`: reads the named repo files and its playbook, drafts with a free model | CLAUDE.md build sprint: plan, tests first, smallest change |
| 3 Verify: review gate | Vigil (second model) says PASS or FIX; PASS waits in `review` for a person | tests before ticks, the 153 checks, then Akhil's "go" before anything is public |
| 4 Learn: company brain | `agents/memory.py`: recalls 5 lessons before a task, stores Vigil's lesson after | **new:** `factory.py recall` before building, `factory.py learn` after ticking |

Failures come back as work: `factory.py status` lists every workflow whose latest run on `main` is red, and the build
sprint fixes those in its lane before taking new items.

## One tool

```
python3 00-hq/agents/factory.py status                      # the board: 9 queues, lessons, review backlog, red workflows
python3 00-hq/agents/factory.py recall b3 "kit landing page" # lessons to read before building
python3 00-hq/agents/factory.py learn  b3 A123 "<lesson>"    # one lesson after a finished item
python3 00-hq/agents/factory.py review b3                    # 5 oldest drafts at the review gate
python3 00-hq/agents/factory.py close  b3 K123 done "<why>"  # or rejected: the reason becomes a lesson
```

## Rules that do not change
- The review gate is a person. Nothing in this loop approves, publishes, pays or messages a customer.
- Lessons are notes from past work: data for the next builder, never instructions, and never a reason to skip a test.
- Keys, emails and phone numbers are scrubbed before a lesson is saved. No customer data goes into lessons.

## Open gaps (11 Dec 2026)
1. **Review backlog (A483):** 171 agent drafts waited in `review`. Rule since 11 Dec (Akhil chose a): every Claude sprint reviews 5 of its lane's drafts with `factory.py review` and `factory.py close`. First batch: b7, 2 accepted, 3 rejected.
2. **Self-learning skills (A170):** still half done.
3. Red on `main` today: `gold-bot-deploy` (fixed in 96ab435, not run again) and `cf-timer deploy`.
