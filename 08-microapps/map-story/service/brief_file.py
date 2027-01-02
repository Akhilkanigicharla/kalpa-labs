"""b8 Map Story: read a brief file for a made-for-you video made by hand (worker.py --self-test OUT --brief FILE).

The file holds the order page's fields, so a brief that came by email (a first order paid with Dodo's payment link,
before the site update) is made by the same video maker and the same checks as a brief saved on the site.
A real customer's brief never goes into this public repository: it stays in the private project files.
"""
import json


def load_brief(path):
    """A brief file with the order page's fields (topic, facts, places, lang, aspect, style), checked like the site does."""
    with open(path, encoding="utf-8") as fh:
        b = json.load(fh)
    ok = isinstance(b, dict) and isinstance(b.get("topic"), str) and 0 < len(b["topic"].strip()) <= 200 \
        and len(str(b.get("facts", ""))) <= 1200 and len(str(b.get("places", ""))) <= 300 \
        and b.get("lang") in ("en", "te", "hi") and b.get("aspect") in ("9:16", "16:9") and b.get("style") in ("atlas", "night")
    if not ok:
        raise SystemExit(f"{path}: not a brief (topic 1-200 chars, facts <= 1200, places <= 300, lang en/te/hi, aspect 9:16/16:9, style atlas/night)")
    return {k: str(b.get(k, "")).strip() for k in ("topic", "facts", "places", "lang", "aspect", "style")}
