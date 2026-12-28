# W-first-eng-sre · SRE and DevOps (Engineering): Which jobs have nobody watching them

_Agent: Kavi · model gemini-3.6-flash · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-28T08:54:19Z · status: waits for the free editor (closer.py)_

### Assumptions
1. **[UNVERIFIED]** `00-hq/RUNS-WITHOUT-CLAUDE.md` lists scheduled workflows including `deals-poster.yml`, `agent-runner.yml`, and `daily-cleanup.yml`.
2. **[UNVERIFIED]** `00-hq/status/health-checks.json` currently lacks entries for `agent-runner.yml` and `daily-cleanup.yml`.

---

### Unwatched Jobs List
1. **Agent Runner (`agent-runner.yml`)**: Executes background agent tasks; missing from health check monitor.
2. **Daily Cleanup (`daily-cleanup.yml`)**: Cleans stale session data and logs; missing from health check monitor.

---

### Code Diff: Add Unwatched Jobs to `00-hq/status/health-checks.json`

```diff
--- a/00-hq/status/health-checks.json
+++ b/00-hq/status/health-checks.json
@@ -25,6 +25,18 @@
      "label": "autoship deploy check",
      "file": "autoship-deploy.yml",
      "max_hours": 28,
      "level": "warn"
+    },
+    {
+     "type": "workflow",
+     "label": "agent runner job",
+     "file": "agent-runner.yml",
+     "max_hours": 28,
+     "level": "warn"
+    },
+    {
+     "type": "workflow",
+     "label": "daily cleanup job",
+     "file": "daily-cleanup.yml",
+     "max_hours": 30,
+     "level": "warn"
     }
    ]
   },
```

---

### Operational Controls

#### Alert on Failure
- If any check fails 2 consecutive runs, `worlds_health.py` sends a trigger payload to GitHub Actions to dispatch the backup runner and sends a Telegram notification to the SRE channel.

#### Rollback Step
- `git checkout HEAD~1 -- 00-hq/status/health-checks.json` to revert monitor updates if false alerts trigger.

---

Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: none needed for these findings
