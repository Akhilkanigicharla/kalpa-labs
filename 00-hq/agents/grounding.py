"""Every job gets its files, and no empty answer passes (31 Dec 2026, Akhil: "90% it's not working ... brain continuously
needs to work"). On 31 Dec, none of the 61 jobs the brain handed to teams named a file, so the model wrote "the required source
files are not provided" and a judge still gave it 5/5; 11 of 19 "done" files were empty like that.

  pick_files(text, paths)  the repo files a job is about, chosen by code: words of the job against each path's words
  ground(task, root)       fills task["read"] when it has none; a job with no file it can read is held with the reason
  hollow(draft, read)      why an answer can't pass, whatever a judge says: it refuses or says the sources are missing,
                           or (when the job asks for sources) names no file it was given
  reopen(queue, root)      sends hollow "review" and "done" answers back to work, with the reason as the next try's note
Standard library only."""
import json, os, re, subprocess, urllib.request

import recipes

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
READABLE = (".md", ".json", ".html", ".txt", ".csv", ".py", ".js", ".mjs", ".yml")
SKIP = re.compile(r"(^|/)(node_modules|\.git|vendor|dist|build|__pycache__|uploads?)/|(^|/)00-hq/knowledge/|(^|/)00-hq/tasks/"
                  r"|(^|/)test_|\.test\.|(^|/)package-lock\.json$|(^|/)00-hq/agents/usage/")
STOP = set("a an and are as at be by can do does each every file files first for from has have how in into is it its make "
           "new not of on one or our that the their them then there these this to use what when where which who why will with "
           "write your you job jobs list page pages draft only short best open work brain handed steps team proof read checked target "
           "money product products first room company kalpa labs akhil sir agent agents file named every each row rows yes".split())
BOILER = re.compile(r"From the open-work list \(the brain handed it out\)\. Steps: ?|(checked by|target|proof): [^;]*;?", re.I)
NAMED = re.compile(r"\bread: ([^;]+)")
MAX_FILE = 400_000  # bytes: bigger files are data dumps, not a brief
HOLLOW = re.compile(r"(?i)\b(i (cannot|can't|am unable to|am not able to) (complete|do|finish|answer|access)"
                    r"|(required|source) (source )?files? (are|were|is) not (provided|available|given|included)"
                    r"|no (source )?files? (were|was|are|is) (provided|given|attached|available)"
                    r"|not provided in the (task|context|prompt)|without (access to|the) (the )?(files|repository|source)"
                    r"|as an ai (language )?model|i don.t have access to)\b")


def words(text):
    return {w for w in re.findall(r"[a-z][a-z0-9]{2,}", str(text).lower().replace("-", " ").replace("_", " ")) if w not in STOP}


def repo_files(root=ROOT):
    try:
        out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, timeout=30).stdout.split("\n")
    except (OSError, subprocess.SubprocessError):
        return []
    return [p for p in out if p.endswith(READABLE) and not SKIP.search(p)]


def pick_files(text, paths, root=ROOT, most=4):
    """The files whose path shares the most words with the job (path words count more near the file name)."""
    want = words(text)
    scored = []
    for p in paths:
        parts = p.lower().split("/")
        name, dirs = words(parts[-1].rsplit(".", 1)[0]), words(" ".join(parts[:-1]))
        score = 3 * len(want & name) + len(want & dirs)
        if score >= 2:  # two words of the job in the path, or one in the file name
            scored.append((score, -len(p), p))
    out = []
    for _, _, p in sorted(scored, reverse=True):
        full = os.path.join(root, p)
        if os.path.isfile(full) and 0 < os.path.getsize(full) <= MAX_FILE:
            out.append(p)
        if len(out) == most:
            break
    return out


def readable(paths, root=ROOT):
    return [p for p in paths or [] if isinstance(p, str) and os.path.isfile(os.path.join(root, p))]


def listed_read(task, fetch=None):
    """The read list of the open-work job this queue task came from (id OW-<job>), from the public open-work branch."""
    if not str(task.get("id", "")).startswith("OW-"):
        return []
    repo = os.environ.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs")
    url = f"https://raw.githubusercontent.com/{repo}/open-work/{task['id'][3:]}.json"
    try:
        body = fetch(url) if fetch else urllib.request.urlopen(url, timeout=10).read()
        return list(json.loads(body).get("read") or [])
    except Exception:  # noqa: BLE001  no list: the steps and the picker still try
        return []


def ground(task, root=ROOT, paths=None, fetch=None):
    """True when the task has files it can read (filled in by code when it named none); otherwise it is held."""
    have = readable(task.get("read"), root)
    if not have:  # the open-work job's own list, the files its steps name ("read: a, b"), then files picked by its words
        have = readable(listed_read(task, fetch), root)
    if not have:
        named = [p.strip() for m in NAMED.finditer(str(task.get("details", ""))) for p in m.group(1).split(",")]
        have = readable(named, root)
    if not have:
        text = BOILER.sub(" ", f"{task.get('title', '')} {task.get('details', '')}")
        have = pick_files(text, repo_files(root) if paths is None else paths, root)
    if have:
        task["read"] = have
        if task.get("status") == "held":
            task["status"] = "todo"
        task.pop("held_reason", None)
        return True
    task.update(status="held", held_reason="no repo file matches this job; it needs a 'read' list before any model works on it")
    return False


def hollow(draft, read=(), cite=False):  # cite may be the task itself: its sources rule and its written job's check
    """The reason an answer can never pass, or "" when it may go to the judges. cite: the job asks for its sources
    (its steps or proof speak of files), so the answer must name at least one file it was given. Posts and captions,
    which must never name internal files, are only held to the refusal check."""
    task = cite if isinstance(cite, dict) else None
    cite = wants_sources(task) if task else cite
    text = str(draft or "")
    m = HOLLOW.search(text)
    if m:
        return f'the answer says it could not do the job ("{m.group(0)}"); use the files given and do the job'
    if cite:  # 31 Dec: "Source: UNVERIFIED" on most rows passed the judges 5/5; most claims need a file behind them
        unver = len(re.findall(r"(?i)\bunverified\b", text))
        cited = len(re.findall(r"[\w-]+/[\w./-]+\.\w{2,4}\b", text))
        if unver >= 2 and unver >= cited:
            return f"{unver} claims say UNVERIFIED and only {cited} name a file: find the file for each claim or leave the claim out"
    names = {p for f in read or () for p in (f, os.path.basename(f), os.path.basename(f).rsplit(".", 1)[0])}
    if cite and read and not any(n and n.lower() in text.lower() for n in names):
        return "the answer names none of the files it was given: say which file each fact comes from"
    return recipes.check(text, task.get("check"), read) if task else ""


def reopen(queue, root=ROOT):
    """Hollow answers already in review or done go back to work with the reason. Returns the ids reopened."""
    out = []
    for t in queue:
        if t.get("status") not in ("review", "done") or not t.get("output") or not str(t.get("id", "")).startswith("OW-"):
            continue  # the brain's own hand-outs; older jobs keep their answers (111 would reopen and eat the free day)
        try:
            with open(os.path.join(root, t["output"]), encoding="utf-8") as f:
                body = f.read()
        except OSError:
            continue
        body = body.split("\n", 3)[-1]  # leave out the title and the judges' line
        why = HOLLOW.search(body) and hollow(body) or hollow(body, (), wants_sources(t))  # refusals, or mostly UNVERIFIED
        if why:  # the "names no file" check applies to new work only
            t.update(status="todo", tries=0, vigil_notes=f"Reopened 31 Dec: {why}.", reopened=t.get("reopened", 0) + 1)
            t.pop("output", None)
            out.append(t["id"])
    return out


def wants_sources(task):
    return bool(re.search(r"\bfiles?\b|\bsource", f"{task.get('details', '')} {task.get('proof', '')}", re.I))


def avoid(route, task):
    """The route without the models that already failed this job; the whole route when nothing else is left."""
    bad = set(task.get("avoid_models") or ())
    left = [m for m in route if not (isinstance(m, (tuple, list)) and len(m) > 2 and m[2] in bad)]
    return left or route


def retry_or_reject(task, result, give_up, move=True):
    """After repeated failure the job moves once to another model with the last reason; the second time it is set aside
    with one line. move=False when the same fix was asked twice: the facts are missing, so another model can't help.
    Returns the new status."""
    if not give_up:
        return "todo"
    model, why = result.get("model") or "?", (str(task.get("vigil_notes") or "").strip().splitlines() or ["no reason given"])[0]
    if move and not task.get("moved") and result.get("model"):
        task.update(moved=True, tries=1, avoid_models=list(task.get("avoid_models") or ()) + [model])
        task.pop("draft_prev", None); task.pop("best_rank", None)
        task["vigil_notes"] = f"Moved to another model after {model} failed this job three times. Last reason: {task.get('vigil_notes', '')}"
        return "todo"
    tried = ", ".join(list(task.get("avoid_models") or ()) + ([model] if model not in (task.get("avoid_models") or ()) else []))
    task["vigil_notes"] = f"Set aside after {tried} could not pass it: {why[:200]}"
    return "rejected"
