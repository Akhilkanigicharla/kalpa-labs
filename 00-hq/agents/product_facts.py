"""Product fact sheets for agent tasks (25 Dec 2026). A task that names a product gets that product's sheet from
00-hq/marketing/launch next to the company facts, so the writer sees the live facts and the checks (draft_checks: the
sheet's "Never say" list, numbers, open questions) compare the draft with them."""
import os
import re

SHEETS = {  # pattern in the task's title or details -> sheet file in 00-hq/marketing/launch
    r"\btab[- ]?lifeboat\b": "tab-lifeboat-facts.md",
    r"\bmap[- ]?story\b": "map-story-facts.md",
    r"\bchart[- ]?story\b": "chart-story-facts.md",
}
LIMIT = 3500  # per sheet: small enough for free models' context


def sheet(task, root):
    """'' when the task names no product; else the matching sheets, each under a PRODUCT FACTS heading."""
    text = f"{(task or {}).get('title', '')} {(task or {}).get('details', '')}"
    out = []
    for pat, name in SHEETS.items():
        path = os.path.join(root, "00-hq/marketing/launch", name)
        if re.search(pat, text, re.I) and os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                out.append(f"\n\nPRODUCT FACTS ({name}; live facts, they win over older files):\n" + f.read()[:LIMIT].strip())
    return "".join(out)
