#!/usr/bin/env python3
"""Runs one open-work job on Akhil's own Google Antigravity and brings it back as a DRAFT pull request (31 Dec 2026). The rules, Google's
own words and the job form are in README.md beside this file; choosing and giving back jobs is 00-hq/crew/agy_jobs.py.

Runs as root from kalpa-agy.timer on a server that isn't the gold bot's. Three users keep things apart:
  root        holds the GitHub token, checks the files, pushes a branch and opens the draft. Never merges, never pushes main.
  kalpaagy    is signed in to Antigravity by Akhil, once. Runs the official `agy` in a throwaway copy of the public repo. Has no other key.
  kalpacheck  runs the finished code's tests. Can read neither the token nor the Antigravity sign-in.
Only the job's own files come back, and they pass the free builder's rules (policy.json) and tests. The sign-in stays inside `agy`:
nothing here reads, copies or prints it. Usage: kalpa-agy signin | settings | link | status | smoke | run. Standard library only."""
import base64, datetime as dt, fcntl, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "oracle-coder")]   # install.sh puts kalpa_coder.py beside this file
import kalpa_coder as K  # noqa: E402
import agy_read  # noqa: E402
from agy_list import GOOGLE_KEY, bridge_send, entry_for, hide, jobs, keep, put, safe_push_ok, save_result, started  # noqa: E402

STATE_DIR = "/var/lib/kalpa-agy"
USER, HOME, CHECKER = "kalpaagy", "/home/kalpaagy", "kalpacheck"
AGY = f"{HOME}/.local/bin/agy"
AS = [K.RUNUSER, "-u", USER, "--"]
URL = f"https://github.com/{K.REPO}.git"
WORK, REPO = f"{STATE_DIR}/work", f"{STATE_DIR}/repo"   # WORK: the agent's copy. REPO: root's own clone, the only one near the token
MINUTES, RUNS_A_DAY = 30, 8
SAVED = {"useG1Credits": False, "enableTerminalSandbox": True, "toolPermission": "proceed-in-sandbox", "allowNonWorkspaceAccess": False,
         "permissions": {"deny": ["command(git push)", "command(git commit)", "command(gh)", "command(sudo)", "command(agy)", "read_url(*)",
                                  "execute_url(*)", "mcp(*)", "write_file(.git)", "write_file(.agents)", "write_file(.github)"]}}
NEED = (1, 5, 22)                                       # `agy usage --json` came with 1.5.22


def now():
    return dt.datetime.now(dt.timezone.utc)


def agy_env():
    """Google's own way to keep a sign-in without a desktop is the system keyring; a server has none, so the file store is asked for."""
    return ["env", "-i", f"HOME={HOME}", f"PATH={HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin", "LANG=C.UTF-8", "TZ=UTC",
            "AGY_CLI_DISABLE_AUTO_UPDATE=1", "GEMINI_FORCE_FILE_STORAGE=true"]


def agy(args, cwd=None, timeout=120):
    """Into files, not pipes: something `agy` leaves running in the background would hold a pipe open, and we would wait for it."""
    with tempfile.TemporaryFile("w+") as out, tempfile.TemporaryFile("w+") as err:
        code = subprocess.run([*AS, *agy_env(), AGY, *args], cwd=cwd or HOME, stdin=subprocess.DEVNULL, stdout=out, stderr=err, timeout=timeout).returncode
        out.seek(0), err.seek(0)
        return subprocess.CompletedProcess(args, code, out.read(), err.read())


def command(text, minutes=MINUTES):
    """SAVED goes with every run, so a changed settings file on the server can't widen it: no bought credits (useG1Credits), commands only
    inside Google's sandbox without network (where there is no sandbox they are refused, and the tests run here afterwards anyway)."""
    return ["-p", text, "--output-format", "json", "--mode", "accept-edits", "--sandbox", "--disable-slash-commands",
            "--print-timeout", f"{minutes}m", "--settings", json.dumps(SAVED)]


def git_env(token):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.hooksPath",
               GIT_CONFIG_VALUE_0="/dev/null")
    if token:   # through this process's env, never a command line
        basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env.update(GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_1="http.https://github.com/.extraheader", GIT_CONFIG_VALUE_1=f"AUTHORIZATION: basic {basic}")
    return env


def git(args, env=None, **kw):
    return K.sh(["git", *args], cwd=REPO, env=env or git_env(""), **{"timeout": 600, **kw})


def newest():
    if not os.path.isdir(f"{REPO}/.git"):
        K.sh(["git", "clone", "-q", "--depth", "1", URL, REPO], timeout=900)
    git(["fetch", "-q", "--depth", "1", "origin", "+refs/heads/main:refs/remotes/origin/main"])
    git(["checkout", "-q", "-f", "-B", "agy-work", "origin/main"])
    git(["clean", "-qfdx"])


def copy_out(what="HEAD"):
    """The agent's copy of root's clone: no remote, no token, owned by the agent's user."""
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    with subprocess.Popen(["git", "archive", what], cwd=REPO, stdout=subprocess.PIPE) as tar:   # streamed: 200 MB on a 1 GB server
        subprocess.run(["tar", "-x", "-C", WORK], stdin=tar.stdout, check=True)
    K.sh(["git", "init", "-q", WORK])
    if AS:
        K.sh(["chown", "-R", f"{USER}:{USER}", WORK])


def fresh():
    try:
        newest()
    except (RuntimeError, subprocess.SubprocessError):   # a run that was cut off can leave a lock or half a clone
        shutil.rmtree(REPO, ignore_errors=True)
        newest()
    copy_out()


def end_all(user):
    """Nothing a job started may still be running while root reads its files."""
    if AS:
        subprocess.run(["pkill", "-KILL", "-u", user], capture_output=True)


def modules():
    """The rules come from main (root's clone), never from the copy the agent could have changed."""
    sys.path[:0] = [p for p in (f"{REPO}/00-hq/{d}" for d in ("crew", "autoship", "brain", "agents")) if p not in sys.path]
    import agy_jobs, autoship, build_tasks
    return agy_jobs, autoship, build_tasks


def look(J):
    """Is Antigravity there, signed in and with room? -> the door as the company's list shows it. No model call: `agy usage` costs nothing."""
    door = {"status": "door", "state": "off", "left": {}, "until": None, "at": now().isoformat(timespec="seconds")}
    try:
        v = tuple(int(x) for x in re.search(r"(\d+)\.(\d+)\.(\d+)", agy(["--version"]).stdout).groups())
    except (OSError, AttributeError, subprocess.SubprocessError):
        return door
    if v < NEED:
        return {**door, "state": "old_version"}
    if agy(["login", "--status"]).returncode:
        return {**door, "state": "signed_out"}
    try:
        ok, left, until = J.room(json.loads(agy(["usage", "--json"]).stdout))
    except ValueError:
        ok, left, until = False, {}, None
    return {**door, "state": "open" if ok else "no_room", "left": left, "until": until.isoformat() if until else None}


def bring_back(item):
    """The job's own files, read as the agent's user (so a link to anything it may not read fails) and written into root's clone."""
    for f in item["files"]:
        src = f"{WORK}/{f}"
        real = K.sh([*AS, "realpath", "-e", src], check=False).stdout.strip()
        if real != os.path.join(os.path.realpath(WORK), f) or K.sh([*AS, "test", "-f", src], check=False).returncode:
            continue
        r = subprocess.run([*AS, "cat", src], capture_output=True, timeout=60)
        if r.returncode == 0:
            os.makedirs(os.path.dirname(f"{REPO}/{f}"), exist_ok=True)
            with open(f"{REPO}/{f}", "wb") as out:
                out.write(r.stdout)


def judge(item, pol, A, B, private):
    """The free builder's own rules and tests on what came back. -> problems"""
    have = [f for f in item["new_files"] if os.path.isfile(f"{REPO}/{f}")]
    if have:
        git(["add", "-N", "--", *have])
    ns, diff = A.work_change([f for f in item["files"] if f in have or f not in item["new_files"]], cwd=REPO)
    bad = A.check_change(ns, diff, pol)
    added = "\n".join(line for d in diff.values() for line in d["added"])
    held = private.found(added) + ["a Google sign-in key"] * bool(GOOGLE_KEY.search(added))
    if held:   # this repo is public: refused before any push, and the text itself is not repeated
        return [f"{', '.join(held)} is in the new code"]
    return bad or [f"tests failed: {x[-900:]}" for x in [B.run_checks(item, REPO, {"PATH": "/usr/local/bin:/usr/bin:/bin", **({"KL_BUILD_USER": CHECKER} if AS else {})})] if x]


def record(job, item):
    path, entry = entry_for(job, item, now())
    os.makedirs(os.path.dirname(f"{REPO}/{path}"), exist_ok=True)
    with open(f"{REPO}/{path}", "w", encoding="utf-8") as f:
        json.dump(entry, f, ensure_ascii=False, indent=1)
    return path


def deliver(token, job, item, words, private):
    branch = f"agy/{job['id'].lower()}"
    blocked, lease = safe_push_ok(lambda a, **kw: git(a, env=git_env(token), **kw), branch)
    if blocked:
        return None, blocked
    git(["checkout", "-q", "-B", branch])
    git(["add", "--", *[f for f in item["files"] if os.path.isfile(f"{REPO}/{f}")], record(job, item)])
    git(["-c", "user.name=kalpa-antigravity", "-c", "user.email=84580207+Akhilkanigicharla@users.noreply.github.com", "commit", "-q",
         "--no-verify", "-m", f"antigravity: {item['title'][:70]}", "-m", f"Open work {job['id']}, built by Google Antigravity.\n\nWorked-by: antigravity"])
    git(["push", "-q", "--no-verify", f"--force-with-lease=refs/heads/{branch}:{lease}", "origin", f"{branch}:refs/heads/{branch}"], env=git_env(token), timeout=300)
    words = hide(words)[:1500] if not private.found(words) else "(left out: it held something that looked private)"
    why_txt, chg_txt, chk_txt = hide(item["why"]), hide(item["change"][:900]), hide(" ; ".join(item["check"]))
    code, pr = K.github(token, "POST", f"/repos/{K.REPO}/pulls", {
        "title": f"antigravity: {item['title'][:70]}", "head": branch, "base": "main", "draft": True,
        "body": f"Before: {why_txt}\n\nAfter: {chg_txt}\n\nBuilt by Google Antigravity as open work `{job['id']}`. It passed the free "
                f"builder's rules and `{chk_txt}`. What it says about its work:\n\n{words}\n\nNothing merges without the reviewer, "
                "the checks and the usual yes."})
    if code == 201:
        return pr["number"], ""
    owner = K.REPO.split("/")[0]   # a second try pushes the same branch: its draft is already there
    code, open_ = K.github(token, "GET", f"/repos/{K.REPO}/pulls?state=open&head={owner}:{branch}")
    return (open_[0]["number"], "") if code == 200 and open_ else (None, "GitHub didn't open the draft")


def work(token, job, J, A, B, door):
    """One job, start to end. -> (what happened, the door afterwards)"""
    import private
    pol = J.policy(A.load(A.POLICY))
    bad = J.problems(job, A.load(A.POLICY), REPO)
    if bad:
        return "refused: " + "; ".join(bad)[:300], door
    q = {"items": []}
    B.add_specs(q, pol, "", [{**job["spec"], "id": job["id"]}], REPO)
    item = {**q["items"][0], "tries": job.get("tries", 0), "why_status": str(job.get("last", ""))[:600]}
    try:
        try:
            r = agy(command(J.prompt(item)), cwd=WORK, timeout=MINUTES * 60 + 120)
        finally:
            end_all(USER)
        kind, words = J.outcome(r.stdout, r.stderr, r.returncode)
    except subprocess.TimeoutExpired:
        kind, words = "failed", f"took longer than {MINUTES} minutes"
    if kind in ("no_room", "signed_out"):   # not the job's fault: no try is counted and the next worker gets it
        until = door.get("until") or (now() + dt.timedelta(hours=1)).isoformat(timespec="seconds")
        return "not started: " + ("limit used up" if kind == "no_room" else "sign-in needed"), {**door, "state": kind, "until": until if kind == "no_room" else None}
    if kind == "ok":
        bring_back(item)
        try:
            wrong = judge(item, B.profile(pol, item), A, B, private)
        finally:
            end_all(CHECKER)
        if not wrong:
            no, err = deliver(token, job, item, words, private)
            return (f"draft {no}" if no else f"failed: {err}"), door
        words = wrong[0]
    return "failed: " + words[:500], door


def main(mode="run"):
    if mode in ("signin", "settings", "link"):
        import agy_hand
        os.chdir(HOME)
        return getattr(agy_hand, mode)([*AS, *agy_env()], AGY, lambda: end_all(USER))
    if mode not in ("run", "status", "smoke"):
        print("kalpa-agy signin | settings | link | status | smoke | run")
        return 2
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(f"{STATE_DIR}/lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)   # one run at a time on one account
        except OSError:
            print("another run is going, try again in half an hour")
            if mode != "status" or not os.path.isdir(f"{REPO}/.git"):
                return int(mode == "smoke")   # a smoke test that didn't run is no pass
        else:
            fresh()
        return go(mode)


def go(mode):
    token, env = K.read_token(), K.read_env()
    J, A, B = modules()
    door = look(J)
    print(json.dumps(door))
    if mode == "status":
        print("GitHub token: " + ("present" if token else "MISSING, no job can come back"))
        return 0
    if mode == "smoke":   # one tiny real question: proves the sign-in, the answer form and the memory it needs
        r = agy(command("Read AGENTS.md, then reply with exactly: SMOKE OK", 5), cwd=WORK, timeout=360)
        kind, words = J.outcome(r.stdout, r.stderr, r.returncode)
        print(f"{kind}: {hide(words)[:200]}")
        return 0 if kind == "ok" and "SMOKE OK" in words else 1
    if not token:
        print("no GitHub token on this server"); return 0
    path = f"{STATE_DIR}/state.json"
    st, today = B.load(path, {}), now().date().isoformat()
    st = st if st.get("date") == today else {"date": today, "runs": 0, "told": st.get("told")}
    what = ""
    full = door["state"] == "open" and st["runs"] >= RUNS_A_DAY
    if full:   # said on the door, so nobody waits here for tomorrow
        door.update(state="no_room", until=f"{now().date() + dt.timedelta(days=1)}T00:00:00+00:00")
    if door["state"] == "open" and not A.control()["paused"]:
        waiting = sorted(jobs(token), key=lambda j: str(j.get("given")))
        for j in [j for j in waiting if j.get("running")]:   # we hold the lock, so nothing runs: that one was cut off (memory, restart)
            save_result(token, j, "failed: cut off in the middle")
            waiting.remove(j)
        what, door = agy_read.turn(sys.modules[__name__], token, J, door, st, path)   # a waiting second read goes first, four a day
        if waiting and not what:
            st["runs"] += 1
            keep(path, st)   # before the work: a run that is cut off still counts
            put(token, J.DOOR, lambda old: door, "open work: Antigravity takes a job")
            started(token, waiting[0])
            try:
                what, door = work(token, waiting[0], J, A, B, door)
            except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as e:
                what = f"failed: {type(e).__name__}: {e}"
            what = hide(what)
            print(waiting[0]["id"], what)
            save_result(token, waiting[0], what)
            pr_no = int(what.split()[1]) if what.startswith("draft ") else 0
            bridge_send(token, "handoff" if pr_no else "alert", f"{waiting[0]['id']}: {what}", job=waiting[0]["id"],
                        pr=pr_no, branch=f"agy/{waiting[0]['id'].lower()}" if pr_no else "", thread=f"job-{waiting[0]['id'].lower()}",
                        next_steps=["Review draft PR" if pr_no else "Check failure and re-queue or take over"], at=now())
    door["at"] = now().isoformat(timespec="seconds")
    put(token, J.DOOR, lambda old: door, "open work: Antigravity's door")
    if door["state"] == "signed_out" and st.get("told") != today and dt.time(3) <= now().time() <= dt.time(15):   # 8:30 AM to 8:30 PM IST
        K.telegram(env, "Google Antigravity on our server is signed out. The company carries on with the free builder. Sign in again when you are "
                        "at your laptop: the steps are in the guide.")
        bridge_send(token, "alert", "Antigravity worker is signed out; fallback to free builder.", thread="ops", next_steps=["Akhil signs in via SIGN-IN.md"], at=now())
        st["told"] = today
    keep(path, st)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "run"))
