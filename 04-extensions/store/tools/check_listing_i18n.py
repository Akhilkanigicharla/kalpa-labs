"""Checks the dated store listings in listing-i18n/<date>/<locale>.md (Chrome Web Store rules read 23 Dec 2026).

- Title: store limit 75 characters (developer.chrome.com/docs/extensions/reference/manifest/name); house limit 45 until 31 Dec 2026; Akhil picked a 58-character name with search words, so 75
  (04-extensions/PLAN.md, enforced for _locales in src/tests/v05.test.ts).
- Short description: 132 characters (developer.chrome.com/docs/webstore/best-listing and .../manifest/description).
- Keyword spam: "Unnatural repetition of the same keyword more than 5 times" and at most 5 brands listed
  (developer.chrome.com/blog/policy-update-kwspam-and-circumvention, .../program-policies/spam-faq).
- No superlatives, no testimonials, no code-repository links, only the policy site's links.
Run: python3 04-extensions/store/tools/check_listing_i18n.py [date] [--json]   (prints a table; exit 1 on any FAIL)
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
LOCALES = ["en", "ro", "es", "de", "fr", "pt_BR", "it", "ja", "ru", "tr", "pl", "id", "hi"]
# the search keyword stem of "tab" in each language, as Chrome names it (support.google.com/chrome, 23 Dec 2026)
STEM = {"en": r"\btabs?\b", "ro": r"\bfil(?:ă|a|e|ele|ei)\b", "es": r"pestañas?", "de": r"\btabs?\b", "fr": r"onglets?",
        "pt_BR": r"\babas?\b", "it": r"\bschede?\b|\bscheda\b", "ja": r"タブ", "ru": r"вкладк\w*", "tr": r"\bsekme\w*",
        "pl": r"\bkart\w*", "id": r"\btab\b", "hi": r"टैब"}
BRANDS = ["OneTab", "Session Buddy", "Toby", "WhatsApp", "Telegram", "Pocket", "Arc", "Edge", "Firefox", "Safari"]
BANNED = [r"github\.com", r"gitlab", r"best extension", r"#1\b", r"number one", r"\bfastest\b", r"\bgreatest\b", r"★"]
ALLOWED_URL = re.compile(r"https://kalpalabs\.dpdns\.org/tab-lifeboat/(privacy|terms)\.html")


def sections(text: str) -> dict:
    out, cur = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip(); out[cur] = []
        elif cur:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def captions(block: str) -> list:
    rows = [re.match(r"\d+\.\s*(.+?)\s*\|\s*(.+)$", l) for l in block.splitlines() if l.strip()]
    return [[m.group(1), m.group(2)] for m in rows if m]


def check(day: str) -> tuple:
    rows, fails = [], []
    for loc in LOCALES:
        s = sections((HERE / "listing-i18n" / day / f"{loc}.md").read_text(encoding="utf-8"))
        title, short, desc = s["Title"], s["Short description"], s["Detailed description"]
        body = desc.replace("Tab Lifeboat", "")
        stem = len(re.findall(STEM[loc], body, flags=re.I))
        brands = [b for b in BRANDS if re.search(rf"\b{re.escape(b)}\b", desc)]
        caps = captions(s["Screenshot captions"])
        bad = [p for p in BANNED if re.search(p, desc + short + title, flags=re.I)]
        urls = [u for u in re.findall(r"https?://\S+", desc) if not ALLOWED_URL.fullmatch(u.rstrip(".,)"))]
        checks = {"title<=75": len(title) <= 75 and title.startswith("Tab Lifeboat"), "short<=132": len(short) <= 132,
                  "stem<=5": stem <= 5, "brands<=5": len(brands) <= 5, "5 captions": len(caps) == 5,
                  "no banned words": not bad, "only policy links": not urls}
        fails += [f"{loc}: {k}" for k, ok in checks.items() if not ok]
        rows.append({"locale": loc, "title": title, "title_len": len(title), "short": short, "short_len": len(short),
                     "desc_len": len(desc), "stem": stem, "brands": brands, "captions": caps})
    return rows, fails


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    day = args[0] if args else "2026-12-23"
    rows, fails = check(day)
    if "--json" in sys.argv:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    else:
        for r in rows:
            print(f"{r['locale']:6} title {r['title_len']:>2}  short {r['short_len']:>3}  desc {r['desc_len']:>4}  stem {r['stem']}  brands {len(r['brands'])}")
    print("FAIL:\n  " + "\n  ".join(fails) if fails else "PASS")
    sys.exit(1 if fails else 0)
