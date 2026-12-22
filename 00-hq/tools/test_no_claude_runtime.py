#!/usr/bin/env python3
"""Guard (19 Dec 2026, Akhil: "Run everything on Oracle or n8n or GitHub"; 18 Dec: "Every world needs to run on workflows
... not on Claude token"). No workflow, Oracle job or live site function may call Claude or need an Anthropic key: every
loop runs on GitHub Actions, the Oracle servers or n8n with free models. The night-shift coder runs the Claude Code *program*
with free OpenRouter models and an empty Anthropic key, which is allowed. Fails Kalpa quality if anything changes that.
Also checks every money stream in 00-hq/status/money-loop.json says where each step runs (free / gate / manual)."""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
USES_CLAUDE = re.compile(r"secrets\.(ANTHROPIC_API_KEY|CLAUDE_CODE_OAUTH_TOKEN|CLAUDE_API_KEY)|anthropics/claude-code-action|"
                         r"api\.anthropic\.com|\bclaude-(opus|sonnet|haiku|fable)-\d", re.I)
RUNTIME = [".github/workflows/*.yml", "00-hq/n8n-oracle/*.py", "00-hq/n8n-oracle/*.json", "00-hq/oracle-coder/*.py",
           "00-hq/agents/*.py", "00-hq/tools/*.py", "00-hq/tools/*.mjs", "00-hq/site/netlify/functions/**/*.mjs",
           "00-hq/marketing/**/*.py", "05-deals/site/src/bot/*.py", "00-hq/autoship/*.py", "00-hq/autoship/*.sh", "00-hq/brain/*.py", "00-hq/brain/*.sh", "00-hq/launch/*.sh"]
SKIP = re.compile(r"(^|/)test_|\.test\.|/tests?/|test_no_claude_runtime\.py$")

bad = []
for pat in RUNTIME:
    for p in glob.glob(os.path.join(ROOT, pat), recursive=True):
        rel = os.path.relpath(p, ROOT)
        if SKIP.search(rel):
            continue
        for i, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            if USES_CLAUDE.search(line):
                bad.append(f"{rel}:{i}: {line.strip()[:120]}")

ok = True
if bad:
    ok = False
    print("✗ these lines make a live loop depend on Claude (move them to free models on GitHub / Oracle / n8n):")
    print("\n".join("   " + b for b in bad))
else:
    print("✓ no workflow, Oracle job or site function calls Claude or needs an Anthropic key")

loop = json.load(open(os.path.join(ROOT, "00-hq/status/money-loop.json"), encoding="utf-8"))
steps = {"find", "convert", "deliver", "support", "improve", "report"}
wrong = [s.get("id") for s in loop["streams"] if set(s.get("steps", {})) != steps
         or any(v.get("auto") not in ("free", "gate", "manual") or not v.get("how") for v in s["steps"].values())]
if wrong:
    ok = False
    print("✗ money-loop.json streams missing a step or where it runs:", ", ".join(map(str, wrong)))
else:
    print(f"✓ all {len(loop['streams'])} money streams say how each of the 6 steps runs")
print("no-claude runtime guard: " + ("passed" if ok else "FAILED"))
sys.exit(0 if ok else 1)
