# W-HYGIENE-TMP-TRIP-MEDIA · Hygiene check red on PRs from a stray branch's history

_Agent: Kavi · model gemini-3.6-flash · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-28T08:55:35Z · status: waits for the free editor (closer.py)_

### Assumptions
- Branch `tmp/trip-media` containing commit `cd0a387e` introduced test credentials or flags in `00-hq/brain/test_private.py`.
- PR #312 and PR #316 were failing hygiene checks because gitleaks scanned full repo git history (`fetch-depth: 0`) rather than the PR diff log (`base..HEAD`).

### 1. Root Cause & Solution
Gitleaks failed CI runs across independent PRs by scanning all historical branches. Scoping gitleaks to the PR's commit range prevents stray branch leaks from blocking unrelated PRs.

### 2. CI Workflow Fix (`.github/workflows/quality.yml`)
Replace global gitleaks scan step with PR-scoped range scanning:

```yaml
- name: Run Gitleaks scan on PR commits
  run: |
    if [ "${{ github.event_name }}" = "pull_request" ]; then
      git fetch origin ${{ github.base_ref }} --depth=1
      gitleaks detect --verbose --log-opts="origin/${{ github.base_ref }}..HEAD"
    else
      gitleaks detect --verbose
    fi
```

### 3. Branch Cleanup Plan
1. Confirm with owner to remove stray temporary branch.
2. Delete remote branch: `git push origin --delete tmp/trip-media`.
3. Purge local reference: `git branch -D tmp/trip-media`.

### 4. Re-running PR Hygiene Checks
1. Update target PR branches (#312 and #316) with the updated workflow or re-trigger workflow runs.
2. Verify PR #312 hygiene check passes (UNVERIFIED: awaiting live CI run).
3. Verify PR #316 hygiene check passes (UNVERIFIED: awaiting live CI run).

### What Could Not Be Run
- Remote git branch deletion (`git push origin --delete`) could not be executed directly from this text environment.
- Live GitHub Actions re-runs for PR #312 and PR #316 could not be executed directly (UNVERIFIED until triggered on GitHub).
