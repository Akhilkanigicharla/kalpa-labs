"""The 09:10 CEO job's money note (sales, buy pages, marketing, today's picks and why), for the brain's /more.
Since 25 Dec 2026 the CEO job sends nothing itself, so Akhil gets one morning message; its note is read here from
00-hq/log/ceo/<date>.md, newest of today and yesterday, with its date, so nothing in it is lost."""
import re
from datetime import timedelta

from util import IST, now_utc


def ceo_note(read):
    """read(path) -> text, raising when the file is missing. Returns lines for /more, or []."""
    for k in (0, 1):
        day = (now_utc().astimezone(IST) - timedelta(days=k)).date().isoformat()
        try:
            m = re.search(r"```\n(.*?)\n```", str(read(f"00-hq/log/ceo/{day}.md")), re.S)
        except Exception:  # noqa: BLE001  (no note that day)
            continue
        if m:
            # Buy-page lines and "your part" are left out: the brain's own list above is read live and dated, and an
            # older note can say a page takes money when it no longer does (24 Dec: Photo Studio).
            body = [ln for ln in m.group(1).splitlines()[1:] if not ln.startswith(("Runs on free tools", "🟢", "🔴", "⚪", "👉"))]
            return [f"CEO job's money note ({day}, 09:10):"] + body
    return []
