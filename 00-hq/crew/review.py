#!/usr/bin/env python3
"""The review loop (A620). Akhil, 24 Dec 2026: "you do all the work antigravity act as review or adult or person who always finds
problems or loopholes ... pass my instructions what I asked to antigravity you work and verify and again show me final results".

A job is one JSON file: his words, what was built, how it was tested, and per round the findings and our answers.
  python3 00-hq/crew/review.py rank                        merged pull requests of the last 7 days, riskiest first
  python3 00-hq/crew/review.py pack JOB.json > pack.md     what the reviewer reads (REVIEWER.md + the job + the code)
  python3 00-hq/crew/review.py take JOB.json answer.txt    add a reviewer's answer as the next round; unproven findings are marked
  python3 00-hq/crew/review.py report JOB.json             the final report, or the list of what still blocks it
Keep a job file out of git until its security findings are fixed: this repo is public. Standard library only.
"""
import argparse, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MAX_ROUNDS = 3
SEVERITY, KINDS = ("critical", "high", "medium", "low"), ("bug", "loophole", "security", "false-claim", "missed-ask", "improvement")
ANSWERS = ("fixed", "refused", "akhil")
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(sk-[A-Za-z0-9_-]{20,}|gsk_[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,}"
                    r"|AIza[\w-]{30,}|rzp_live_\w{10,}|\d{8,10}:AA[\w-]{30,}|eyJ[\w-]{20,}\.[\w-]{20,}\.)")
ADDRESS = re.compile(r"[\w.+-]+@(?!example\.|users\.noreply\.)[\w-]+\.[\w.]+")
RISK = ((9, r"pay|razorpay|paypal|dodo|checkout|refund|billing"), (9, r"^07-trading/"), (8, r"auth|licen[cs]e|token|secret|_headers|admin"),
        (8, r"sales/|leads/|autopilot|whatsapp|telegram"), (7, r"privacy|terms|consent|legal"), (6, r"\.sql$|supabase|/functions/|worker"),
        (5, r"^\.github/workflows/|00-hq/brain/|00-hq/autoship/"), (2, r"\.(m?js|ts|py|html)$"))


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"git {args[0]}: {r.stderr.strip()[-300:]}")
    return r.stdout


def risk(paths):
    """Highest risk class touched, plus a little for how many risky files. Documents and tests don't count."""
    code = [p for p in paths if not p.endswith((".md", ".csv", ".png", ".jpg")) and "test" not in os.path.basename(p)]
    hit = [max([w for w, rx in RISK if re.search(rx, p, re.I)] or [0]) for p in code]
    return max(hit or [0]) * 10 + min(9, sum(h >= 5 for h in hit))


def sensitive(text, made_up=()):
    """What must not leave the company, in plain words. The match itself is never printed. made_up = invented test domains."""
    for x in made_up:  # a whole address or a domain
        text = re.sub(re.escape(x if "@" in x else "@" + x) + r"(?![\w-]|\.\w)", "", text, flags=re.I)
    return [n for n, rx in (("a key or token", SECRET), ("an email address", ADDRESS)) if rx.search(text)]


def numbered(text, start=1):
    return "\n".join(f"{i}| {line}" for i, line in enumerate(text.split("\n"), start))


def head(job):
    tests = "\n".join(f"- {t}" for t in job["tested"])
    out = [f"# Review pack {job['id']}, round {len(job['rounds']) + 1} of at most {MAX_ROUNDS}: {job['title']}",
           "## The owner's own words\n" + "\n".join(f"> {w}" for w in job["words"]),
           f"## What was built\n{job['built']}", f"## How the builder tested it\n{tests}"]
    if job["rounds"]:
        rows = [f"- {f['id']} ({f['severity']}) {f['problem']}\n  Builder's answer: {f.get('answer', 'none')}. {f.get('note', '')}"
                for r in job["rounds"] for f in r["findings"] if f.get("proven")]
        out.append("## Earlier findings and the builder's answers\nCheck each answer against the code below. Report one again if it is "
                   "not really solved. Then look for anything new, above all in the changed lines.\n" + "\n".join(rows))
    return "\n\n".join(out)


def files_text(job):
    """{name: text}. A name may end in :700-745 for a few lines of a big file, such as the place that calls the new code."""
    out = {}
    for f in job["files"]:
        path, a, b = (re.fullmatch(r"(.+?)(?::(\d+)-(\d+))?", f)).groups()
        lines = git("show", f"{job['commit']}:{path}").split("\n")
        out[f] = "\n".join(lines[int(a) - 1:int(b)] if a else lines)
    return out


def pack(job, limit=0, files=None):
    """The pack as one or more texts. With a limit (characters), files are cut on line ends so a small model can read each part."""
    files = files_text(job) if files is None else files
    top, blocks = head(job), []
    for path, text in files.items():
        first = re.search(r":(\d+)-\d+$", path)
        lines, start = numbered(text, int(first.group(1)) if first else 1).split("\n"), 0
        while start < len(lines):
            size, end = 0, start
            while end < len(lines) and (not limit or size + len(lines[end]) < limit or end == start):
                size, end = size + len(lines[end]) + 1, end + 1
            part = "" if start == 0 and end == len(lines) else f" (lines {start + 1} to {end} of {len(lines)})"
            blocks.append(f"### {path}{part}\n```\n" + "\n".join(lines[start:end]) + "\n```")
            start = end
    parts, cur = [], ""
    for b in blocks:
        if cur and limit and len(cur) + len(b) > limit:
            parts, cur = parts + [cur], ""
        cur += b + "\n\n"
    parts.append(cur)
    of = (lambda i: f" (part {i + 1} of {len(parts)})") if len(parts) > 1 else (lambda i: "")
    return [f"{top}\n\n## The work, with line numbers{of(i)}\n{p}" for i, p in enumerate(parts)]


def parse(text):
    """The reviewer's JSON, also when a model wraps it in a fence or adds words around it. -> dict or None"""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    for start in [m.start() for m in re.finditer(r"\{", text)][:3000]:  # models think aloud first, often with code in it
        try:
            got, _ = json.JSONDecoder().raw_decode(text[start:])
        except ValueError:
            continue
        if isinstance(got, dict) and isinstance(got.get("findings"), list):
            return got
    return None


def squash(s):
    return re.sub(r"\s+", " ", re.sub(r"^\s*\d+\|\s?", "", str(s))).strip()


def accept(job, got, reviewer, files=None):
    """Adds the answer as a round. A finding counts as proven only when its quote really stands in that file."""
    if len(job["rounds"]) >= MAX_ROUNDS:
        raise SystemExit(f"{MAX_ROUNDS} rounds are done: what is still open goes to Akhil")
    flat = {f: squash(t) for f, t in (files_text(job) if files is None else files).items()}
    no, keep = len(job["rounds"]) + 1, []
    for f in got["findings"][:40]:
        if not isinstance(f, dict):
            continue
        q, path = squash(f.get("quote", "")), str(f.get("file", ""))
        path = next((p for p in flat if p == path or re.sub(r":\d+-\d+$", "", p).endswith("/" + path.split(" ")[0].split(":")[0]) or p.startswith(path + ":")), path)
        row = {"id": f"R{no}-{len(keep) + 1}", **{k: str(f.get(k, ""))[:900] for k in ("severity", "kind", "quote", "problem", "proof", "fix")}, "file": path}
        row["severity"] = row["severity"].lower() if row["severity"].lower() in SEVERITY else "medium"
        row["kind"] = row["kind"].lower() if row["kind"].lower() in KINDS else "bug"
        row["proven"] = len(q) >= 8 and q in flat.get(path, "")
        keep.append(row)
    job["rounds"].append({"reviewer": reviewer, "asks": got.get("asks") or [], "verdict": str(got.get("verdict", "")), "findings": keep})
    return keep


def blockers(job):
    """Why the final report can't go out yet. [] = done."""
    if not job["rounds"]:
        return ["nobody has reviewed this yet"]
    bad = []
    for r in job["rounds"]:
        for f in r["findings"]:
            if not f["proven"] and f.get("answer") is None:
                continue  # the quote isn't in the file: noted in the report, needs no fix
            a = f.get("answer")
            if a not in ANSWERS:
                bad.append(f"{f['id']} has no answer")
            elif a == "fixed" and not f.get("test"):
                bad.append(f"{f['id']} says fixed but names no test")
            elif a != "fixed" and not f.get("note"):
                bad.append(f"{f['id']} says {a} but gives no reason")
    fixed = [f for f in job["rounds"][-1]["findings"] if f.get("answer") == "fixed" and f["severity"] in ("critical", "high")]
    if fixed and len(job["rounds"]) < MAX_ROUNDS:
        bad.append("the last round led to serious fixes: send it round again")
    return bad


def report(job):
    rows = [f for r in job["rounds"] for f in r["findings"]]
    real = [f for f in rows if f["proven"] or f.get("answer")]
    n = lambda a: sum(f.get("answer") == a for f in real)
    out = [f"# {job['title']}: final report", f"Akhil asked: {' / '.join(job['words'])}",
           f"{len(job['rounds'])} rounds, reviewed by {', '.join(dict.fromkeys(r['reviewer'] for r in job['rounds']))}. "
           f"{len(real)} real findings: {n('fixed')} fixed, {n('refused')} refused with a reason, {n('akhil')} for Akhil to decide. "
           f"{len(rows) - len(real)} more pointed at text that isn't in the files.", "| Finding | Level | What was wrong | Our answer | Proof |", "|---|---|---|---|---|"]
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ")
    out += [f"| {f['id']} | {f['severity']} | {cell(f['problem'])} | {f.get('answer')}: {cell(f.get('note', ''))} | {cell(f.get('test', '-'))} |" for f in real]
    return "\n".join(out) + "\n"


def rank(days):
    import datetime
    from concurrent.futures import ThreadPoolExecutor
    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).isoformat()
    api = lambda p: json.loads(subprocess.run(["gh", "api", "repos/{owner}/{repo}/" + p], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    prs = [p for p in api("pulls?state=closed&sort=updated&direction=desc&per_page=100") if (p["merged_at"] or "") > since]
    with ThreadPoolExecutor(8) as pool:
        files = pool.map(lambda p: [f["filename"] for f in api(f"pulls/{p['number']}/files?per_page=100")], prs)
        return sorted(((risk(f), p["number"], p["title"]) for f, p in zip(files, prs)), reverse=True)


def main(argv=None):
    p = argparse.ArgumentParser(description="Pack work for the outside reviewer, take the findings, write the final report.")
    p.add_argument("cmd", choices=["rank", "pack", "take", "report"])
    p.add_argument("args", nargs="*")
    p.add_argument("--reviewer", default="Google Antigravity")
    p.add_argument("--days", type=int, default=7)
    a = p.parse_args(argv)
    if a.cmd == "rank":
        for r, no, title in rank(a.days):
            print(f"{r:3}  #{no}  {title}")
        return 0
    with open(a.args[0], encoding="utf-8") as f:
        job = json.load(f)
    if a.cmd == "pack":
        text = pack(job)[0]
        bad = sensitive(text, job.get("made_up", []))
        if bad:
            print(f"Not packed: it holds {' and '.join(bad)}. Take it out first.", file=sys.stderr)
            return 1
        with open(os.path.join(HERE, "REVIEWER.md"), encoding="utf-8") as f:
            print(f.read() + "\n---\n" + text)
    elif a.cmd == "take":
        with open(a.args[1], encoding="utf-8") as f:
            got = parse(f.read())
        if not got:
            print("No JSON answer found in that file.", file=sys.stderr)
            return 1
        rows = accept(job, got, a.reviewer)
        with open(a.args[0], "w", encoding="utf-8") as f:
            json.dump(job, f, indent=1, ensure_ascii=False)
        for r in rows:
            print(f"{r['id']} {'proven ' if r['proven'] else 'NO QUOTE'} {r['severity']:8} {r['file']}: {r['problem'][:160]}")
    else:
        bad = blockers(job)
        print("Not finished:\n- " + "\n- ".join(bad) if bad else report(job))
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
