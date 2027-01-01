import json
import os
import re
import sys

TOPICS = [
    ("lost tabs", ("lost", "gone", "disappeared", "missing", "not restored", "crash")),
    ("sync or backup", ("sync", "backup", "drive", "export", "import")),
    ("slow", ("slow", "lag", "freeze", "memory")),
    ("confusing", ("confusing", "how do i", "can't find", "where is", "difficult")),
    ("wish", ("wish", "please add", "would love", "feature")),
]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
DIGITS_RE = re.compile(r"\d{7,}")


def _clean(text):
    text = " ".join(str(text).split())
    text = EMAIL_RE.sub("[hidden]", text)
    text = DIGITS_RE.sub("[hidden]", text)
    if len(text) > 140:
        text = text[:140]
    return text


def _topic_for(text):
    low = text.lower()
    for name, words in TOPICS:
        for w in words:
            if w in low:
                return name
    return "other"


def group(items):
    buckets = {}
    for it in items:
        if not isinstance(it, dict):
            continue
        text = it.get("text")
        if not isinstance(text, str) or not text.strip():
            continue
        topic = _topic_for(text)
        b = buckets.setdefault(topic, {"count": 0, "stars": [], "examples": []})
        b["count"] += 1
        stars = it.get("stars")
        if isinstance(stars, int) and not isinstance(stars, bool):
            b["stars"].append(stars)
        if len(b["examples"]) < 3:
            b["examples"].append(_clean(text))
    out = []
    for topic, b in buckets.items():
        stars = b["stars"]
        avg = round(sum(stars) / len(stars), 1) if stars else None
        out.append({"topic": topic, "count": b["count"], "avg_stars": avg, "examples": b["examples"]})
    
    def sort_key(g):
        count_desc = -g["count"]
        is_none = 1 if g["avg_stars"] is None else 0
        avg_val = g["avg_stars"] if g["avg_stars"] is not None else 0
        return (count_desc, is_none, avg_val, g["topic"])

    out.sort(key=sort_key)
    return out


def to_markdown(groups, week):
    lines = ["# Fix list, week " + str(week)]
    if not groups:
        lines.append("No feedback this week.")
        return "\n".join(lines)
    for g in groups:
        avg = g["avg_stars"]
        avg_s = "n/a" if avg is None else str(avg)
        lines.append("- %s: %d, avg stars %s" % (g["topic"], g["count"], avg_s))
        for ex in g["examples"]:
            lines.append("  - %s" % ex)
    return "\n".join(lines)


def main(argv):
    if len(argv) != 3:
        print("usage: python3 fixlist.py reviews.json 2026-W52")
        return 1
    path, week = argv[1], argv[2]
    if not os.path.exists(path):
        print("file not found: " + path)
        return 1
    try:
        with open(path, "r", encoding="utf-8") as f:
            items = json.load(f)
    except (ValueError, OSError) as e:
        print("could not read " + path + ": " + str(e))
        return 1
    if not isinstance(items, list):
        print("expected a JSON list of items")
        return 1
    print(to_markdown(group(items), week))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
