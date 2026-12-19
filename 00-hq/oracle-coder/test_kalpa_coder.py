#!/usr/bin/env python3
"""Checks for kalpa_coder.py (A505). Run: python3 00-hq/oracle-coder/test_kalpa_coder.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kalpa_coder as k

fails = 0
def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name); fails += 0 if cond else 1

q = "# queue\n- [x] done one\n- [ ] Fix the typo in README\n- [ ] Add a test for slug\n"
check("picks first open task", k.pick_task(q, {}) == "Fix the typo in README")
st = {"tasks": {k.task_id("Fix the typo in README"): {"pr": "https://x"}}}
check("skips delivered task", k.pick_task(q, st) == "Add a test for slug")
st = {"tasks": {k.task_id("Fix the typo in README"): {"tries": 2}}}
check("skips task tried twice", k.pick_task(q, st) == "Add a test for slug")
check("none when queue empty", k.pick_task("- [x] a\n", {}) is None)
check("task id stable and case-blind", k.task_id(" Fix X ") == k.task_id("fix x"))
check("slug is branch-safe", k.slug("Fix: the README's typo!!") == "fix-the-readme-s-typo")
check("slug never empty", k.slug("!!!") == "task")
check("blocks workflows", k.blocked_paths([".github/workflows/a.yml", "00-hq/x.py"]) == [".github/workflows/a.yml"])
check("blocks env and keys", len(k.blocked_paths(["a/.env", "b/x.pem", "c/id_rsa", "d/secrets/x", "e/ok.md"])) == 4)
check("allows normal files", k.blocked_paths(["01-botbhai/src/app.js", "00-hq/agents/runner.py"]) == [])
check("run cap counts today only", k.runs_left({"date": "2026-12-16", "runs": 5}, "2026-12-17", 2) == 2)
check("run cap reached", k.runs_left({"date": "2026-12-17", "runs": 2}, "2026-12-17", 2) == 0)
e = k.claude_env({"OPENROUTER_API_KEY": "sk-test"}, "m:free")
check("claude env points at OpenRouter", e["ANTHROPIC_BASE_URL"] == "https://openrouter.ai/api")
check("claude env keeps Anthropic key empty", e["ANTHROPIC_API_KEY"] == "")
check("claude env has no GitHub token", not any("GH" in x or "GITHUB" in x for x in e))
check("all model slots use the free model", {e[x] for x in e if "MODEL" in x} == {"m:free"})
check("custom model list", k.models({"CODER_MODELS": "a:free, b:free"}) == ["a:free", "b:free"])
check("default models all free", all(m.endswith(":free") or m == "openrouter/free" for m in k.models({})))
import inspect
src = inspect.getsource(k)
check("runuser called by absolute path", '"runuser"' not in src and "upload-pack=runuser" not in src and k.RUNUSER.startswith("/"))
check("retry reuses the branch name", '"-B", branch' in src)
check("a crash before the model runs costs no try", src.index('rec["tries"] += 1') > src.index("out = run_claude(env, model, PROMPT"))
check("pushcheck mode exists and is dry-run", "def pushcheck" in src and '"--dry-run"' in src)
sys.exit(1 if fails else 0)
