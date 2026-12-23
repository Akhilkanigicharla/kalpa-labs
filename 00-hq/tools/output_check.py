"""worlds_health "output" check (23 Dec 2026): a job can run green and still produce nothing. The deals poster did that
for 5 days (last post 18 Dec 22:39 IST). This reads the job's own record in the repo instead of its run status."""
import json, os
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


def check_output(c, now, root=ROOT):
    """The newest c["field"] timestamp in the list c["list"] of the JSON file c["file"] (repo path) is within max_hours."""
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
