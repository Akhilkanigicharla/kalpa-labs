"""Our own free notes pages that a study tip may end with (approved 24 Dec 2026).

A study tip on Telegram may close with one link: the free notes page for exactly the exam it covers.
Only the pages listed here pass; any other address in an audience post is still held by the lint.
Add a page only after someone has opened it live and checked it is free and matches its exam.
"""

ALLOWED = frozenset({
    "https://kalpalabs.dpdns.org/kits/notes/tgpsc-group3/",   # 79 notes, Telugu and English, checked 24 Dec 2026
    "https://kalpalabs.dpdns.org/kits/notes/gate-2027-cs/",   # 71 notes, checked 24 Dec 2026
})


def ok(url: str, link: str | None) -> bool:
    """True if an audience post may carry this address: the slot's own link or one of our free notes pages."""
    u = url.rstrip(".,)")
    return u == link or u in ALLOWED
