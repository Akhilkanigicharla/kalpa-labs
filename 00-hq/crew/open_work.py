#!/usr/bin/env python3
"""Open work that outlives a session (24 Dec 2026, Akhil: "I want our brain to run company when Claude is out of token"). Every
builder saves what is left of its job here as it goes, so a stop loses nothing and the free builder and the free teams carry on
with the parts they can do. One small JSON file per job on the branch open-work; nothing on main changes and no pull request is
needed. The repo is public: plain steps only, no keys, addresses or phone numbers. Standard library and git only.

  python3 00-hq/crew/open_work.py save ID --title "..." --next "step" "step" [--waits claude|builder|team|akhil] [--pr 298]
        [--world b4] [--spec task.json] [--start 2027-01-10] [--due 2027-01-17]      builder = small, tested code the free builder can finish; --spec is a task in the
                                             form of 00-hq/autoship/build-tasks.json. team = research, drafts, checks.
  python3 00-hq/crew/open_work.py done ID    |    list [--json]
"""
import argparse, json, os, re, subprocess, sys, tempfile, time
from datetime import timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from crew import ID_RX, git, now  # noqa: E402
from review import ADDRESS, SECRET  # noqa: E402

BRANCH = "open-work"
REF = f"refs/remotes/origin/{BRANCH}"
WAITS = {"builder": "the free builder", "team": "the free teams", "antigravity": "Google Antigravity", "claude": "Claude", "akhil": "you"}
PHONE = re.compile(r"\+\d[\d ()-]{8,}\d|(?<!\d)(?:91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)")   # a run number has 11 digits and passes
DAY = re.compile(r"20\d\d-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])")
IST = timezone(timedelta(hours=5, minutes=30))
STATE = "state.json"


def fetch(root):
    """The branch's newest commit, or '' while nobody has saved anything yet."""
    r = git(root, "fetch", "-q", "--no-tags", "origin", f"+refs/heads/{BRANCH}:{REF}", ok=False)
    if r.returncode and "couldn't find remote ref" not in r.stderr:
        raise SystemExit("could not read the open work list: " + r.stderr.strip()[-200:])
    return "" if r.returncode else git(root, "rev-parse", REF).stdout.strip()


def files(root, sha):
    """{file name: parsed JSON}; a file that does not parse is left out of the answer, never deleted."""
    out = {}
    for f in git(root, "ls-tree", "--name-only", sha).stdout.split() if sha else []:
        try:
            out[f] = json.loads(git(root, "show", f"{sha}:{f}").stdout)
        except ValueError:
            continue
    return out


def items(root):
    """Open jobs, oldest first."""
    got = [v for f, v in files(root, fetch(root)).items() if f != STATE and isinstance(v, dict) and v.get("status") == "open"]
    return sorted(got, key=lambda v: str(v.get("at")))


def today():
    return now().astimezone(IST).date().isoformat()


def started(job, day=None):
    """False while the job's own start date is still ahead (IST), so no free agent takes it early."""
    return str(job.get("start") or "") <= (day or today())


def write(root, name, change, message):
    """change(what the file holds now, or None) -> what it should hold. Tried again when somebody else saved in between."""
    who = {f"GIT_{r}_{k}": v for r in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "kalpa-crew"), ("EMAIL", "kalpa-crew@localhost"))}
    for wait in (0, 1, 2, 4, 8):
        time.sleep(wait)
        sha = fetch(root)
        new = change(files(root, sha).get(name))
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, **who, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
            if sha:
                git(root, "read-tree", sha, env=env)
            blob = git(root, "hash-object", "-w", "--stdin", input=json.dumps(new, ensure_ascii=False, indent=1) + "\n").stdout.strip()
            git(root, "update-index", "--add", "--cacheinfo", f"100644,{blob},{name}", env=env)
            tree = git(root, "write-tree", env=env).stdout.strip()
            commit = git(root, "commit-tree", tree, *(["-p", sha] if sha else []), "-m", message, env=env).stdout.strip()
        if git(root, "push", "-q", f"--force-with-lease=refs/heads/{BRANCH}:{sha}", "origin", f"{commit}:refs/heads/{BRANCH}", ok=False).returncode == 0:
            return new
    raise SystemExit("GitHub did not take the save after 5 tries; run it again")


def problems(item, root):
    """[] when this may be saved on a public branch and whoever should do it can."""
    text = json.dumps({k: v for k, v in item.items() if k not in ("at", "touched")}, ensure_ascii=False)
    bad = []
    if not ID_RX.match(item["id"]) or item["id"] == STATE.split(".")[0]:
        bad.append("the job id may hold only letters, numbers and hyphens")
    if not item["title"].strip() or not [s for s in item["next"] if s.strip()]:
        bad.append("say what the job is (--title) and what is left (--next)")
    if SECRET.search(text) or ADDRESS.search(text) or PHONE.search(text):
        bad.append("a key, an e-mail address or a phone number is in the text, and this repo is public")
    sys.path.insert(0, os.path.join(HERE, "..", "brain"))
    import private
    more = private.found(text)
    if more and not bad[-1:] == ["a key, an e-mail address or a phone number is in the text, and this repo is public"]:
        bad.append(f"{', '.join(more)} is in the text, and this list is public: keep it on the brain's server only")
    if item["waits"] == "team" and not item.get("world"):
        bad.append("say which team's work it is (--world b1 to b8, hq, marketing, legal or advisory)")
    if [k for k in ("start", "due") if item.get(k) and not DAY.fullmatch(str(item[k]))]:
        bad.append("write a start or due date as 2027-01-17")
    if item.get("spec"):
        sys.path.insert(0, os.path.join(HERE, "..", "autoship"))
        import autoship, build_tasks
        bad += ["the free builder can't take it: " + p for p in build_tasks.spec_problems(item["spec"], autoship.load(autoship.POLICY), root)]
    return bad


def save(root, item):
    def change(old):
        return {**item, "at": (old or {}).get("at") or item["touched"]}
    return write(root, item["id"] + ".json", change, f"open work: {item['id']}")


def done(root, job):
    def change(old):
        if not old:
            raise SystemExit(f"{job} is not on the list")
        return {**old, "status": "done", "touched": now().isoformat(timespec="seconds")}
    return write(root, job + ".json", change, f"open work: {job} done")


def show(got):
    out = []
    for w, name in WAITS.items():
        mine = [i for i in got if i.get("waits") == w]
        if mine:
            out += [f"Waiting for {name}:"] + [f"  {i['id']}: {i['title']}" + (f" (pull request {i['pr']})" if i.get("pr") else "") +
                                               (f" (starts {i['start']})" if not started(i) else "") +
                                               (f" (LATE, was due {i['due']})" if i.get("due") and i["due"] < today() else "") +
                                               f"\n    next: {i['next'][0]}" for i in mine]
    return "\n".join(out) or "Nothing is open."


def main(argv=None):
    p = argparse.ArgumentParser(description="What is left to do, kept outside any one session.")
    p.add_argument("cmd", choices=["save", "done", "list"])
    p.add_argument("id", nargs="?")
    p.add_argument("--title", default="")
    p.add_argument("--next", nargs="+", default=[])
    p.add_argument("--waits", choices=list(WAITS), default="claude")
    p.add_argument("--world", default="")
    p.add_argument("--pr", type=int)
    p.add_argument("--spec")
    p.add_argument("--start", default="", help="no free agent takes it before this day (IST)")
    p.add_argument("--due", default="", help="the list and the morning message say LATE after this day (IST)")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    root = git(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
    if a.cmd == "list":
        got = items(root)
        print(json.dumps(got, ensure_ascii=False, indent=1) if a.json else show(got))
        return 0
    if not a.id:
        p.error(f"{a.cmd} needs a job id")
    if a.cmd == "done":
        done(root, a.id)
        print(f"{a.id} is off the list.")
        return 0
    item = {"id": a.id, "title": a.title, "next": a.next, "waits": a.waits, "status": "open", "touched": now().isoformat(timespec="seconds"),
            **({"world": a.world} if a.world else {}), **({"pr": a.pr} if a.pr else {}), **{k: getattr(a, k) for k in ("start", "due") if getattr(a, k)}}
    if a.spec:
        with open(a.spec, encoding="utf-8") as f:
            item.update(spec=json.load(f), waits="builder")
    bad = problems(item, root)
    for b in bad:
        print("- " + b)
    if not bad:
        save(root, item)
        print(f"Saved. {a.id} waits for {WAITS[item['waits']]}.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
