"""KDP listing + manuscript gate (23 Dec 2026). Code, not a model: every rule here was read on KDP's own pages or
three independent sources (/mnt research notes, copied into 00-hq/amazon/research/). A book is 'ready for Akhil's
review' only when this prints no FAIL. Publishing itself stays Akhil's step (CLAUDE.md rule 9).

Run: python3 00-hq/amazon/books/kdp_lint.py <book folder>   (reads listing.json, manuscript.md, ../ledger.json)
"""
import datetime as dt, json, os, re, sys

# 70% eBook list-price bands (KDP pricing page; band top raised to 12.99 on 7 Jul 2026).
BANDS_70 = {"USD": (2.99, 12.99), "GBP": (1.77, 12.99), "EUR": (2.69, 12.99), "CAD": (2.99, 12.99), "AUD": (3.99, 15.99)}
BANNED_META = ["free", "bestseller", "best seller", "#1", "kindle unlimited", "kindle+", "amazon", "kindle", "sale",
               "discount", "new release", "chatgpt", "openai", "google", "anthropic", "claude", "gemini"]
WEEKLY_CAP = 2  # new titles per format per week since 21 Sep / 5 Oct 2026 (ALLi, vappingo, kdpmetric)
DISCLOSE = {"text", "images", "translations"}


def week_start(day):
    """KDP week resets Sunday 00:00 UTC."""
    return day - dt.timedelta(days=(day.weekday() + 1) % 7)


def lint_listing(L):
    out = []
    t, s = L.get("title", ""), L.get("subtitle", "")
    if not t:
        out.append("FAIL title missing")
    if len(t) + len(s) >= 200:
        out.append(f"FAIL title+subtitle is {len(t) + len(s)} chars (must be under 200)")
    kws = L.get("keywords", [])
    if len(kws) > 7:
        out.append(f"FAIL {len(kws)} keywords (max 7)")
    for k in kws:
        if len(k) > 50:
            out.append(f"FAIL keyword over 50 chars: {k}")
    meta = " ".join([t, s] + kws).lower()
    for w in BANNED_META:
        if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", meta):
            out.append(f"FAIL banned word in title/subtitle/keywords: {w}")
    d = L.get("description", "")
    if not 200 <= len(d) <= 4000:
        out.append(f"FAIL description is {len(d)} chars (200-4000)")
    if re.search(r"https?://|www\.|@|\+?\d[\d \-]{8,}\d", d):
        out.append("FAIL description has a link, email or phone number")
    ai = L.get("ai_disclosure", {})
    if set(ai) != DISCLOSE:
        out.append("FAIL ai_disclosure must answer text, images and translations")
    for cur, price in L.get("prices", {}).items():
        lo, hi = BANDS_70.get(cur, (None, None))
        if lo and not lo <= float(price) <= hi:
            out.append(f"WARN {cur} {price} is outside the 70% band {lo}-{hi} (35% royalty)")
    if L.get("author", "").strip().lower() in ("", "anonymous"):
        out.append("FAIL author/pen name missing")
    return out


def lint_manuscript(text):
    out = []
    body = text.split("\n# Sources")[0]
    if re.search(r"[\w.+-]+@[\w-]+\.\w+", text):
        out.append("FAIL manuscript contains an email address")
    if re.search(r"https?://", body):
        out.append("FAIL link in the main text (links belong in the Sources list only)")
    for w in ("as an ai", "this prompt", "language model", "kalpa labs internal", "lorem ipsum", "[insert", "todo"):
        if w in text.lower():
            out.append(f"FAIL leftover text: {w}")
    words = len(re.findall(r"\w+", text))
    if words < 8000:
        out.append(f"WARN only {words} words; buyers expect a full guide (aim 12,000+)")
    cited = set(re.findall(r"\[(S\d+)\]", text))
    if not cited:
        out.append("WARN no [S#] source ids found in the text")
    return out


def lint_ledger(ledger, fmt, today=None):
    today = today or dt.datetime.now(dt.timezone.utc).date()
    ws = week_start(today)
    n = sum(1 for r in ledger if r["format"] == fmt and week_start(dt.date.fromisoformat(r["date"])) == ws)
    return [f"FAIL weekly cap: {n} {fmt} titles already created this KDP week (max {WEEKLY_CAP})"] if n >= WEEKLY_CAP else []


def main(book):
    L = json.load(open(os.path.join(book, "listing.json"), encoding="utf-8"))
    out = lint_listing(L)
    ms = os.path.join(book, "manuscript.md")
    out += lint_manuscript(open(ms, encoding="utf-8").read()) if os.path.exists(ms) else ["FAIL manuscript.md missing"]
    led = os.path.join(book, "..", "ledger.json")
    ledger = json.load(open(led, encoding="utf-8")) if os.path.exists(led) else []
    for fmt in L.get("formats", ["ebook"]):
        out += lint_ledger(ledger, fmt)
    for line in out or ["OK no problems"]:
        print(line)
    return 1 if any(l.startswith("FAIL") for l in out) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
