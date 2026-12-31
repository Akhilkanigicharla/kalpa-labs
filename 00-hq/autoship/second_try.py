#!/usr/bin/env python3
"""The builder's second try: DeepSeek Harness (dsh, MIT, github.com/deepseek-ai/deepseek-harness). Akhil, 24 Dec 2026, asked whether
the harness he gave is used, then picked: "Yes, as second try". Our own builder goes first; this takes only a task it failed.

Same free model, 24 Dec trial: the harness finished 2 of 2 small tasks (21 of 21 hidden checks, 10 and 12 model calls); our builder
needed 1 call. OpenRouter gives 50 free calls a day, so the harness stops after MAX_CALLS and runs at most once per task and try.

Its makers say it has had no security audit, so it gets nothing worth stealing: it runs as the keyless user in a throwaway copy
of this public repo with no git remote; the model key stays in model_door.py; only the task's own files are copied back, and they
pass the same rules, tests, Kalpa quality and second model's review as every build. Off switch: policy.json build.second_try = "off".
"""
import json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "00-hq", "oracle-coder"))  # dsh_engine.py: how to start the harness, its pinned version
MODELS = ("nvidia/nemotron-3.5-super-vl:free", "z-ai/glm-5.3:free")  # free on OpenRouter and able to call tools (24 Dec)
MAX_CALLS, STEPS, MINUTES, PORT = 16, 16, 25, 9000
NPM = "/opt/kalpa-coder/npm"  # made for this user by the workflow; dsh_engine.py looks here


def prompt(item, last):
    import build_tasks as B
    return "\n".join([
        B.BUILD_SYS.split("Answer ONLY")[0], f"TASK: {item['title']}", f"WHY: {item['why']}", f"WHAT: {item['change']}",
        "FILES YOU MAY CHANGE: " + ", ".join(item["files"]), "READ FIRST: " + (", ".join(item.get("read") or []) or "nothing"),
        "An earlier try by another engineer failed: " + last[:1500],
        f"You are at the root of the repo. Write the files with your tools, run `{' && '.join(item['check'])}`, fix what fails, and stop "
        "when it passes. Touch no other file. Do not commit. Use as few steps as you can."])


def install():
    """The pinned harness, only when it is needed (about a minute, 850 MB on a throwaway runner). -> path of dsh."""
    import dsh_engine as D
    if not os.path.exists(D.DSH):
        subprocess.run(["npm", "install", "-g", "-s", "--no-fund", "--no-audit", "--prefix", NPM, f"@deepseek-ai/dsh@{D.DSH_VERSION}"],
                       check=True, timeout=600, env={"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/tmp")})
    return D.DSH


def open_door(model, key, log):
    env = {"PATH": os.environ["PATH"], "UPSTREAM": "https://openrouter.ai/api/v1", "UPSTREAM_KEY": key, "MODEL": model, "LOG": log,
           "MAX_CALLS": str(MAX_CALLS)}
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "model_door.py"), str(PORT)], env=env, stdout=subprocess.DEVNULL)
    time.sleep(2)
    return p


def run_engine(model, text, repo, user, env):
    """One harness run behind the door. -> (its own word for it, model calls answered)."""
    import dsh_engine as D
    log = os.path.join(tempfile.mkdtemp(prefix="kl-door-"), "calls.jsonl")
    os.chmod(os.path.dirname(log), 0o755)  # the harness reads its settings file here (no key in it)
    door = open_door(model, env["OPENROUTER_API_KEY"], log)
    try:
        subprocess.run(["sudo", "chown", "-R", user, repo], check=True)
        r = D.run_dsh({"OPENROUTER_API_KEY": "held-by-the-door"}, model, text, repo, STEPS, MINUTES * 60, patch=log + ".yml",
                      base_url=f"http://127.0.0.1:{PORT}/v1", dsh=install(), user=user, runuser="sudo", home=f"/home/{user}")
    finally:
        door.kill()
        subprocess.run(["sudo", "chown", "-R", str(os.getuid()), repo], check=True)
    calls = [json.loads(x) for x in open(log, encoding="utf-8")] if os.path.exists(log) else []
    return r["result"][-300:], sum(c["status"] == 200 for c in calls), len(calls)


def code(item, pol, env, first, root=ROOT, engine=run_engine):
    """first = our builder's (ok, problems, model). -> the same shape; the builder's result again when the harness can't run."""
    import autoship as A, build_tasks as B, runner
    user, key = env.get("KL_BUILD_USER"), runner.OR
    if pol.get("second_try") == "off" or not user or not env.get(key):
        return first
    for model in MODELS:
        if runner.at_cap(key, model):
            continue
        box = tempfile.mkdtemp(prefix="kl-second-")
        repo = os.path.join(box, "repo")
        try:
            subprocess.run(["git", "clone", "-q", "--no-hardlinks", root, repo], check=True)
            subprocess.run(["git", "-C", repo, "remote", "remove", "origin"], check=True)
            os.chmod(box, 0o755)
            word, answered, asked = engine(model, prompt(item, "; ".join(first[1])), repo, user, env)
            for _ in range(asked):
                runner.count(key, model)
            print(f"  second try (DeepSeek Harness on {model}): {answered} of {asked} calls answered. {word[-200:]!r}", file=sys.stderr)
            if not answered:
                continue  # this free model is busy: the next one
            for f in item["files"]:  # only the task's own files come back
                src = os.path.join(repo, f)
                if os.path.isfile(src) and os.path.realpath(src) == os.path.join(os.path.realpath(repo), f):  # no links out of the copy
                    os.makedirs(os.path.dirname(os.path.join(root, f)), exist_ok=True)
                    shutil.copyfile(src, os.path.join(root, f))
            have = [f for f in item["new_files"] if os.path.isfile(os.path.join(root, f))]
            if have:
                subprocess.run(["git", "add", "-N", "--", *have], cwd=root, check=True)
            ns, diff = A.work_change([f for f in item["files"] if f in have or f not in item["new_files"]], cwd=root)
            problems = A.check_change(ns, diff, pol) if ns else ["the harness changed nothing"]
            problems = problems or [f"tests failed: {x}" for x in [B.run_checks(item, root, env)] if x]
            if not problems:
                return True, [], model
            B.reset(item, root)
            return False, ["second try (DeepSeek Harness): " + problems[0], *first[1]], model
        except (OSError, subprocess.SubprocessError) as e:
            print(f"  second try could not run: {type(e).__name__} {str(e)[:200]}", file=sys.stderr)
            return first
        finally:
            shutil.rmtree(box, ignore_errors=True)
    return first
