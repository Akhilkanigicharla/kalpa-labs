"""Source tags on our own links (24 Dec 2026, Akhil: "show me real traffic"). The Tab Lifeboat visit counter reads
utm_source/utm_campaign, so each post's link says which channel and campaign brought the visit. Kept out of
autopilot.py, which may only shrink (file_size_check)."""
from __future__ import annotations

import re

OWN = "https://kalpalabs.dpdns.org/"


def tagged(link: str | None, channel: str, campaign: str = "") -> str | None:
    """Adds utm_source (and utm_campaign) to links on our own site; other sites' links and tagged links stay as they are."""
    if not link or not link.startswith(OWN) or "utm_source=" in link or not channel:
        return link
    camp = re.sub(r"[^a-z0-9_-]+", "-", (campaign or "").lower()).strip("-")[:32]
    q = f"utm_source={channel}" + (f"&utm_campaign={camp}" if camp else "")
    return link + ("&" if "?" in link else "?") + q
