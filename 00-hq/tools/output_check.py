"""worlds_health "output" check (23 Dec 2026): a job can run green and still produce nothing. The deals poster did that
for 5 days (last post 18 Dec 22:39 IST). This reads the job's own record in the repo instead of its run status.
With "artifacts" it asks GitHub whether the job's saved copies exist: the nightly database backup was green from 9 to
24 Dec 2026 while its secrets were missing and it had saved nothing."""
import json, os, urllib.request
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _ts(s):
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=IST)  # the poster writes IST times


def _ago(hours):
    return f"{hours:.0f} h ago" if hours >= 1.5 else f"{hours * 60:.0f} min ago"


def saved_copies(name):
    """The newest saved files with this name from GitHub (names and dates only), or None when the list can't be read."""
    url = f"https://api.github.com/repos/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/artifacts?per_page=5&name={name}"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "kalpa-worlds-health",
                                               "Authorization": f"Bearer {os.environ.get('GITHUB_TOKEN', '')}"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read())["artifacts"]
    except (OSError, ValueError, KeyError):
        return None


def check_copies(c, now, artifacts):
    for name in c["artifacts"]:
        rows = artifacts(name)
        if rows is None:
            return "could not read the list of saved copies"
        times = [t for t in (_ts(r.get("created_at", "")) for r in rows if not r.get("expired")) if t]
        if not times:
            return f"no copy saved for {name}"
        h = (now - max(times)).total_seconds() / 3600
        if h > c["max_hours"]:
            return f"last copy of {name} is from {_ago(h)}"
    return None


def check_output(c, now, root=ROOT, artifacts=saved_copies):
    """The newest c["field"] timestamp in the list c["list"] of the JSON file c["file"] (repo path) is within max_hours.
    A check with "artifacts" looks for the job's saved copies on GitHub instead."""
    if c.get("artifacts"):
        return check_copies(c, now, artifacts)
    path = os.path.normpath(os.path.join(root, c["file"]))
    if not path.startswith(os.path.normpath(root) + os.sep):
        return "file is outside the repo"
    try:
        rows = json.load(open(path, encoding="utf-8")).get(c["list"]) or []
    except (OSError, ValueError):
        return "could not read its record"
    times = [t for t in (_ts(r.get(c["field"], "")) for r in rows if isinstance(r, dict)) if t]
    if not times:
        return "nothing recorded yet"
    newest = max(times)
    h = (now - newest).total_seconds() / 3600
    return f"last one {_ago(h)} (job runs green but produced nothing)" if h > c["max_hours"] else None
