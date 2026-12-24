#!/usr/bin/env python3
"""One engine, one task, one free model, judged the same way (24 Dec 2026, Akhil: "what about DeepSeek harness, are you using it").
Usage: run_trial.py builder|dsh <task id> <out dir>. The model is behind proxy.py on 127.0.0.1:9000, which counts the calls and
holds the key. Nothing here can push, merge or deploy: the job has a read-only token and the engines get none."""
import json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(ROOT, "00-hq", p) for p in ("autoship", "agents", "oracle-coder")]
import autoship as A, build_tasks as B, runner  # noqa: E402
import dsh_engine as D  # noqa: E402

HIDDEN = {"T-b6-spend-jump": "hidden_spend_jump.py", "T-A113-fixlist": "hidden_fixlist.py"}
USER, MODEL, MINUTES = os.environ["KL_BUILD_USER"], os.environ["MODEL"], int(os.environ.get("MINUTES", "60"))


def item_for(task):
    q = {"items": []}
    B.add_specs(q, A.load(A.POLICY), "2026-12-24T00:00:00Z")
    return next(i for i in q["items"] if i["id"] == task)


def by_builder(item, repo, pol):
    os.environ["KL_LOCAL_URL"] = "http://127.0.0.1:9000"
    env = {**os.environ, "RUNNER_TEMP": ""}
    ok, problems, model = B.code(item, pol, env, root=repo, route=[runner.LOCAL, runner.LOCAL],
                                 call=lambda e, m: runner.call([e], m, env, runner.http_post))
    return {"engine_says": "done" if ok else "not done", "note": "; ".join(problems)[:600]}


def by_dsh(item, repo, pol):
    rules = B.BUILD_SYS.split("Answer ONLY")[0]
    prompt = (f"{rules}\nTASK: {item['title']}\nWHY: {item['why']}\nWHAT: {item['change']}\nNEW FILES TO WRITE: {', '.join(item['new_files'])}\n"
              f"You are at the root of the repo. Write the files with your tools, run `{' && '.join(item['check'])}`, fix what fails, "
              "and stop when it passes. Touch no other file. Do not commit.")
    subprocess.run(["sudo", "chown", "-R", USER, repo], check=True)
    plain = D.patch_yaml
    D.patch_yaml = lambda m, u: plain(m, u).replace("131072", os.environ.get("CONTEXT", "131072"))
    r = D.run_dsh({"OPENROUTER_API_KEY": "held-by-the-proxy"}, MODEL, prompt, repo, 40, MINUTES * 60, patch="/tmp/dsh.patch.yml",
                  base_url="http://127.0.0.1:9000/v1", dsh=os.environ["DSH_BIN"], user=USER,
                  runuser="/usr/local/bin/as-user", home=f"/home/{USER}")
    subprocess.run(["sudo", "chown", "-R", str(os.getuid()), repo], check=True)
    return {"engine_says": "not done" if r["is_error"] else "done", "note": r["result"][-600:], "steps": r["num_turns"], "exit": r["exit"]}


def main(engine, task, out):
    os.makedirs(out, exist_ok=True)
    item = item_for(task)
    pol = B.profile(A.load(A.POLICY), item)
    repo = "/tmp/trial-repo"
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", ROOT, repo], check=True)
    subprocess.run(["git", "-C", repo, "remote", "remove", "origin"], check=True)
    os.chmod(repo, 0o755)
    t0 = time.time()
    res = {"engine": engine, "task": task, "model": MODEL, **(by_builder if engine == "builder" else by_dsh)(item, repo, pol)}
    res["minutes"] = round((time.time() - t0) / 60, 1)
    g = lambda *a: subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, check=True).stdout
    g("add", "-A")
    changed = [line.split("\t")[1] for line in g("diff", "--cached", "--name-status").splitlines()]
    res["wrote"], res["extra_files"] = [f for f in changed if f in item["files"]], [f for f in changed if f not in item["files"]]
    have_all = set(item["files"]) <= set(changed)
    env = {"KL_BUILD_USER": USER, "PATH": os.environ["PATH"]}
    res["own_test"] = "missing files" if not have_all else (B.run_checks(item, repo, env)[-400:] or "passed")
    res["rules"] = A.check_change(*A.work_change(changed, cwd=repo), pol) or "passed"
    code = next((f for f in item["files"] if "test_" not in f), None)
    if have_all:
        shutil.copy(os.path.join(HERE, HIDDEN[task]), "/tmp/hidden.py")
        shutil.copy(os.path.join(repo, code), "/tmp/made.py")
        os.chmod("/tmp/hidden.py", 0o644), os.chmod("/tmp/made.py", 0o644)
        h = subprocess.run(["sudo", "-u", USER, "env", "-i", "PATH=/usr/bin:/bin", "python3", "/tmp/hidden.py", "/tmp/made.py"],
                           capture_output=True, text=True, timeout=120)
        res["hidden"] = (h.stdout + h.stderr)[-1500:]
        for f in item["files"]:
            shutil.copy(os.path.join(repo, f), out)
    log = [json.loads(x) for x in open(os.environ["LOG"], encoding="utf-8")] if os.path.exists(os.environ["LOG"]) else []
    good = [x for x in log if x["status"] == 200]
    res["model_calls"] = {"answered": len(good), "refused": len(log) - len(good), "sent_kb": round(sum(x["sent"] for x in good) / 1024)}
    with open(os.path.join(out, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
