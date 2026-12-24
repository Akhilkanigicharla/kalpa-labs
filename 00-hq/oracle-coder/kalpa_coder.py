#!/usr/bin/env python3
"""A505 (17 Dec 2026, Akhil: "utilise that free oracle server to run Claude code 24*7 free"):
Claude Code CLI on the SECOND Oracle server, driven by free OpenRouter models instead of Anthropic's (Claude's own
models can't be run locally or for free). One task at a time from 00-hq/agents/coder-queue.md, on its own branch,
delivered as a DRAFT pull request. It never pushes to main, never touches .github/ or secret-looking files, and never
deploys, posts, pays or messages anyone: Akhil merges.

Run as root by kalpa-coder.service (timer). Claude Code itself runs as the unprivileged user "kalpacoder", which can
read the OpenRouter key (it needs it) but never the GitHub token (only this root wrapper pushes).
Files: /etc/kalpa/coder.env (OPENROUTER_API_KEY, optional CODER_MODELS, CODER_RUNS_PER_DAY, CODER_MAX_TURNS,
TELEGRAM_BOT_TOKEN), /etc/kalpa/gh_token (fine-grained: Contents + Pull requests read/write, kalpa-labs only).
Usage: kalpa-coder [run|smoke]. Standard library only; never prints a key or the token.
"""
import datetime as dt, hashlib, json, os, re, shutil, subprocess, sys, urllib.request

REPO = "Akhilkanigicharla/kalpa-labs"
HOME = "/home/kalpacoder"
STATE_DIR = "/var/lib/kalpa-coder"
WORK = f"{STATE_DIR}/repo"      # owned by kalpacoder: Claude Code works here
PUSH = f"{STATE_DIR}/push"      # owned by root: only this clone ever sees the GitHub token
CLAUDE = "/opt/kalpa-coder/npm/bin/claude"
ENV_FILE, TOKEN_FILE = "/etc/kalpa/coder.env", "/etc/kalpa/gh_token"
QUEUE = "00-hq/agents/coder-queue.md"
RUNUSER = "/usr/sbin/runuser"  # absolute: the coder's clean PATH has no sbin (17 Dec: smoke failed "No such file: runuser")
# Free OpenRouter models, best first (agentic/tool-calling strength on OpenRouter's free list, checked 13-17 Dec 2026;
# see README). The smoke test keeps the first one that finishes a real tool-using task.
DEFAULT_MODELS = ["nvidia/nemotron-3-ultra-550b-a55b:free", "nvidia/nemotron-3.5-super-vl:free",
                  "google/gemma-4-31b-it:free", "openrouter/free"]
BLOCKED = re.compile(r"(^\.github/)|(^|/)\.env|\.pem$|\.key$|id_rsa|(^|/)secrets?(/|\.)|credentials", re.I)
TASK_LINE = re.compile(r"^- \[ \] (.+?)\s*$")


def read_env(path=ENV_FILE):
    env = {}
    try:
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.rstrip("\n").split("=", 1)
                env[k.strip()] = v.strip().strip('"')
    except OSError:
        pass
    return env


def read_token(path=TOKEN_FILE):
    try:
        return open(path, encoding="utf-8").read().strip()
    except OSError:
        return ""


def task_id(task):
    return hashlib.sha1(task.strip().lower().encode()).hexdigest()[:10]


def slug(task, n=40):
    s = re.sub(r"[^a-z0-9]+", "-", task.lower()).strip("-")
    return (s[:n].rstrip("-") or "task")


def pick_task(queue_text, state):
    """First open '- [ ] ...' line not already delivered and not tried twice."""
    for line in queue_text.splitlines():
        m = TASK_LINE.match(line)
        if not m:
            continue
        t = m.group(1)
        rec = state.get("tasks", {}).get(task_id(t), {})
        if rec.get("pr") or rec.get("tries", 0) >= 2:
            continue
        return t
    return None


def blocked_paths(paths):
    return [p for p in paths if BLOCKED.search(p)]


def runs_left(state, today, cap):
    return cap - (state.get("runs", 0) if state.get("date") == today else 0)


def load_state():
    try:
        return json.load(open(f"{STATE_DIR}/state.json"))
    except (OSError, ValueError):
        return {}


def save_state(state):
    tmp = f"{STATE_DIR}/state.json.tmp"
    json.dump(state, open(tmp, "w"), indent=1)
    os.replace(tmp, f"{STATE_DIR}/state.json")


def sh(cmd, user=None, env=None, cwd=None, timeout=600, check=True):
    if user:
        cmd = [RUNUSER, "-u", user, "--"] + cmd
    r = subprocess.run(cmd, cwd=cwd, env=env, timeout=timeout, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"{cmd[:4]}... exit {r.returncode}: {r.stderr[-400:]}")
    return r


def claude_env(env, model):
    return {"HOME": HOME, "PATH": "/opt/kalpa-coder/npm/bin:/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8",
            "ANTHROPIC_BASE_URL": "https://openrouter.ai/api", "ANTHROPIC_AUTH_TOKEN": env.get("OPENROUTER_API_KEY", ""),
            "ANTHROPIC_API_KEY": "", "ANTHROPIC_MODEL": model, "ANTHROPIC_DEFAULT_SONNET_MODEL": model,
            "ANTHROPIC_DEFAULT_OPUS_MODEL": model, "ANTHROPIC_DEFAULT_HAIKU_MODEL": model,
            "CLAUDE_CODE_SUBAGENT_MODEL": model, "DISABLE_TELEMETRY": "1", "DISABLE_AUTOUPDATER": "1",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_ERROR_REPORTING": "1"}


def run_claude(env, model, prompt, cwd, turns, timeout):
    cmd = ["env", "-i"] + [f"{k}={v}" for k, v in claude_env(env, model).items()] + [
        CLAUDE, "-p", prompt, "--model", model, "--max-turns", str(turns), "--output-format", "json",
        "--dangerously-skip-permissions"]  # safe here: unprivileged user, no GitHub token, throwaway clone
    r = sh(cmd, user="kalpacoder", cwd=cwd, timeout=timeout, check=False)
    try:
        out = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        out = {"is_error": True, "result": (r.stderr or r.stdout)[-300:]}
    out["exit"] = r.returncode
    return out


def run_agent(env, *a):  # CODER_ENGINE=dsh: DeepSeek Harness (dsh_engine.py, off by default), else Claude Code
    return __import__("dsh_engine").run_dsh(env, *a) if env.get("CODER_ENGINE") == "dsh" else run_claude(env, *a)


def models(env):
    return [m.strip() for m in env.get("CODER_MODELS", "").split(",") if m.strip()] or DEFAULT_MODELS


CODER_ENV = {"HOME": HOME, "PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "GIT_TERMINAL_PROMPT": "0"}


def git(args, **kw):
    return sh(["git"] + args, user="kalpacoder", cwd=WORK, env=CODER_ENV, **kw)


def fresh_clone():
    if not os.path.isdir(f"{WORK}/.git"):
        sh(["git", "clone", "-q", "--filter=blob:none", f"https://github.com/{REPO}.git", WORK], user="kalpacoder",
           env=CODER_ENV, timeout=900)
    git(["fetch", "-q", "origin", "main"], timeout=600)
    git(["checkout", "-q", "-f", "-B", "coder-work", "origin/main"])
    git(["clean", "-qfdx"])


def telegram(env, text):
    tok = env.get("TELEGRAM_BOT_TOKEN")
    if not tok:
        return
    chat = env.get("CEO_CHAT_ID", "1905524851")  # never TELEGRAM_CHAT_ID: that is the public deals channel
    if chat.startswith(("-", "@")):  # "-..." / "@..." = a group or channel: internal notes never go there
        return
    data = json.dumps({"chat_id": chat, "text": text}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data,
                                 {"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=20).read()
    except OSError:
        pass


def github(token, method, path, body=None):
    req = urllib.request.Request(f"https://api.github.com{path}", json.dumps(body).encode() if body else None,
                                 {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                  "User-Agent": "kalpa-coder"}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}


def deliver(token, branch):
    """Copy the coder's commit into the root-owned clone and push it from there. The coder could have changed its own
    .git (hooks, url rewrites), so the token never touches that clone; its git-upload-pack runs as kalpacoder.
    Returns the files changed versus main, checked again here (not trusting the coder's working tree)."""
    import base64
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", HOME="/root",
               GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
               GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {basic}", GIT_CONFIG_KEY_1="core.hooksPath",
               GIT_CONFIG_VALUE_1="/dev/null")  # the token goes in via this root process's env, never a command line
    if not os.path.isdir(f"{PUSH}/.git"):
        sh(["git", "clone", "-q", "--filter=blob:none", f"https://github.com/{REPO}.git", PUSH], timeout=900)
    g = lambda a, **kw: sh(["git"] + a, cwd=PUSH, env=env, **kw)
    g(["fetch", "-q", "origin", "main"], timeout=600)
    g(["-c", "protocol.file.allow=always", "fetch", "-q", f"--upload-pack={RUNUSER} -u kalpacoder -- git-upload-pack",
       f"file://{WORK}", f"+refs/heads/{branch}:refs/coder/{branch}"], timeout=300)
    changed = g(["diff", "--name-only", f"origin/main...refs/coder/{branch}"]).stdout.split()
    bad = blocked_paths(changed)
    if bad or not changed:
        return changed, bad
    g(["push", "-q", "--no-verify", "origin", f"refs/coder/{branch}:refs/heads/{branch}"], timeout=300)
    return changed, []


PROMPT = """You are Kalpa Labs' night-shift engineer working in a clone of the kalpa-labs repo. Do this one task:

{task}

Rules: read CLAUDE.md first and follow it. Keep the change small and focused on the task. Run the tests that cover the
files you change (python3 <test file> or node --test) and fix failures you caused. Never edit .github/, never add or
print secrets, keys or tokens, never deploy, post, send messages or call paid services. Don't commit; just leave the
changes in the working tree. Finish with 3-6 plain lines: what you changed, which tests you ran and their result."""


def pushcheck():
    """Does the saved GitHub token allow pushes? A dry-run push asks GitHub for write access without changing
    anything. Prints only the outcome, never the token."""
    token = read_token()
    if not token:
        print("GitHub token: missing"); return 1
    import base64
    basic = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", HOME="/root", GIT_CONFIG_COUNT="1",
               GIT_CONFIG_KEY_0="http.https://github.com/.extraheader", GIT_CONFIG_VALUE_0=f"AUTHORIZATION: basic {basic}")
    if not os.path.isdir(f"{PUSH}/.git"):
        sh(["git", "clone", "-q", "--filter=blob:none", f"https://github.com/{REPO}.git", PUSH], timeout=900)
    r = sh(["git", "push", "--dry-run", "-q", "origin", "HEAD:refs/heads/coder/pushcheck"], cwd=PUSH, env=env,
           timeout=120, check=False)
    ok = r.returncode == 0
    print("GitHub token can push (Contents: write):", "yes" if ok else "NO, " + (r.stderr.strip().splitlines() or ["?"])[-1][:160])
    code, _ = github(token, "GET", f"/repos/{REPO}/pulls?per_page=1")
    print("GitHub token can read pull requests:", "yes" if code == 200 else f"NO (HTTP {code})")
    return 0 if ok else 1


def smoke(env):
    """Live check: which free model can drive Claude Code through a real tool-using task. Uses ~3-6 OpenRouter calls
    per model tried. Needs no GitHub token."""
    fresh_clone()
    for m in models(env):
        out = run_agent(env, m, "Use your tools: list the files in 00-hq/oracle-coder, then reply with exactly "
                         "'SMOKE OK' and the number of files you saw.", WORK, 4, 600)
        ok = not out.get("is_error") and "SMOKE OK" in str(out.get("result", ""))
        print(f"{m}: {'OK' if ok else 'failed'} turns={out.get('num_turns')} exit={out['exit']} "
              f"result={str(out.get('result', ''))[:160]!r}")
        if ok:
            st = load_state(); st["model"] = m; save_state(st)
            return 0
    return 1


def run(env):
    token = read_token()
    if not token:
        print("skip: no GitHub token in /etc/kalpa/gh_token (needs Contents + Pull requests: read and write)")
        return 0
    if not env.get("OPENROUTER_API_KEY"):
        print("skip: no OPENROUTER_API_KEY in /etc/kalpa/coder.env"); return 0
    state, today = load_state(), dt.date.today().isoformat()
    if runs_left(state, today, int(env.get("CODER_RUNS_PER_DAY", "2"))) <= 0:
        print("skip: today's run cap reached (keeps OpenRouter's 50 free calls/day for the agent team)"); return 0
    fresh_clone()
    task = pick_task(open(f"{WORK}/{QUEUE}", encoding="utf-8").read(), state)
    if not task:
        print("nothing open in", QUEUE); return 0
    tid = task_id(task)
    state.update(date=today, runs=(state.get("runs", 0) if state.get("date") == today else 0) + 1)
    rec = state.setdefault("tasks", {}).setdefault(tid, {"task": task, "tries": 0})
    save_state(state)
    model = state.get("model") or models(env)[0]
    branch = f"coder/{dt.date.today():%Y%m%d}-{slug(task)}"
    git(["checkout", "-q", "-B", branch])  # -B: a retry reuses the branch name (17 Dec run failed "already exists")
    out = run_agent(env, model, PROMPT.format(task=task), WORK, int(env.get("CODER_MAX_TURNS", "20")), 2400)
    rec["tries"] += 1; save_state(state)  # a try counts only once the model has worked on it
    changed = [l[3:].split(" -> ")[-1] for l in git(["status", "--porcelain"]).stdout.splitlines()]
    bad = blocked_paths(changed)
    if out.get("is_error") or not changed or bad:
        why = "blocked paths " + ", ".join(bad) if bad else ("no change" if not changed else "model error")
        rec["last"] = why; save_state(state)
        print(f"task {tid} not delivered: {why}; {str(out.get('result', ''))[:200]!r}")
        telegram(env, f"Kalpa coder: '{task[:80]}' not delivered ({why}). Try {rec['tries']} of 2.")
        return 0
    git(["add", "-A"])
    git(["-c", "user.name=kalpa-coder", "-c", "user.email=84580207+Akhilkanigicharla@users.noreply.github.com",
         "commit", "-q", "--no-verify", "-m", f"coder: {task[:60]}", "-m", f"Model: {model} (free, via OpenRouter). Task: {task}"])
    changed, bad = deliver(token, branch)
    if bad or not changed:
        rec["last"] = "blocked paths " + ", ".join(bad) if bad else "no change"; save_state(state)
        print(f"task {tid} not delivered: {rec['last']}"); return 0
    summary = str(out.get("result", ""))[:3000]
    code, pr = github(token, "POST", f"/repos/{REPO}/pulls", {
        "title": f"coder: {task[:70]}", "head": branch, "base": "main", "draft": True,
        "body": f"Night-shift change by {'DeepSeek Harness' if env.get('CODER_ENGINE') == 'dsh' else 'Claude Code'} on {env.get('KC_WHERE', 'the Oracle server')}, using the free model `{model}`.\n\n"
                f"Task (from `{QUEUE}`): {task}\n\nWhat it reports:\n\n{summary}\n\nNothing is merged or deployed "
                f"until Akhil merges. Check the diff and the CI before merging."})
    rec["pr"] = pr.get("html_url") or f"branch {branch} (PR create HTTP {code})"
    save_state(state)
    print("delivered", rec["pr"])
    telegram(env, f"Kalpa coder ({env.get('KC_WHERE', 'Oracle server')}) made a draft change for review: {task[:80]}\n{rec['pr']}")
    return 0


if __name__ == "__main__":
    os.makedirs(STATE_DIR, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "run"
    sys.exit(pushcheck() if mode == "pushcheck" else smoke(read_env()) if mode == "smoke" else run(read_env()))
