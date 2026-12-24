#!/usr/bin/env python3
"""The same crew rules, checked by GitHub on every agy/ pull request (A616). crew.yml runs this copy from main, so a
change to it inside a pull request has no effect, and it only reads file names and the hand-over text: no code from the pull request runs.
Needs GITHUB_REPOSITORY, GITHUB_TOKEN and PR_NUMBER. Standard library only."""
import base64, json, os, sys, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crew  # noqa: E402


def api(path):
    req = urllib.request.Request("https://api.github.com/repos/" + os.environ["GITHUB_REPOSITORY"] + path, headers={
        "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def problems(number, get=api, lanes=None):
    lane = (lanes or crew.load("lanes.json"))["builders"]["antigravity"]
    pr = get(f"/pulls/{number}")
    task_id = pr["head"]["ref"][len(lane["branch"]):]
    if not crew.ID_RX.match(task_id):
        return ["the branch must be agy/ and the job id"]
    files, page = [], 1
    while True:
        got = get(f"/pulls/{number}/files?per_page=100&page={page}")
        files += got
        if len(got) < 100 or page == 30:  # GitHub lists at most 3,000 files; far over the limit anyway
            break
        page += 1
    ref = get(f"/git/ref/heads/claim/{urllib.parse.quote(task_id)}")
    try:
        claim = json.loads(get("/git/commits/" + ref["object"]["sha"])["message"]) if ref else None
        claim = claim if claim and claim["who"] == "antigravity" and isinstance(claim["files"], list) else None
    except (ValueError, KeyError, TypeError):
        claim = None
    names = [f["filename"] for f in files] + [f["previous_filename"] for f in files if f.get("previous_filename")]
    bad = crew.change_problems(task_id, claim, names, sum(f["changes"] for f in files), lane)
    note = f"00-hq/crew/handover/{task_id}.md"
    if note in names:
        body = get(f"/contents/{note}?ref={pr['head']['sha']}")
        bad += crew.note_problems(base64.b64decode(body["content"]).decode("utf-8", "replace") if body else "")
    return bad


if __name__ == "__main__":
    found = problems(int(os.environ["PR_NUMBER"]))
    print("\n".join("- " + b for b in found) or "Crew rules: OK")
    sys.exit(1 if found else 0)
