#!/usr/bin/env python3
"""Free fact-check & audit (18 Dec 2026): the job of the Claude "Fact-check & audit" scheduled task, on free models.

Akhil paused that Claude task ("Yes build it I will pause those"). Every 2 days this:
  1. re-checks the oldest VERIFIED rows of 00-hq/audit/facts.md (prices, free tiers, limits go stale after 30 days)
     with Gemini + Google Search (reads the live web), falling back to Qwen on Groq and then a free OpenRouter model
     (those two answer from their own knowledge, so their verdicts are marked "no live web");
  2. runs the deterministic claim check on agent drafts (00-hq/agents/facts_check.py: prices not in the price files,
     guarantees, invented customers);
  3. writes 00-hq/audit/free-YYYY-MM-DD.md and sends a short summary to Akhil's private Telegram.
It never edits facts.md or any product file: a CHANGED fact is a lead for a person to confirm (rule 8: two sources).
Live web without a paid search (22 Dec 2026: Gemini's free Google Search answered 429 and the report said "no live web"):
before asking, it fetches the pages each fact names as its sources (and, when none load, the top DuckDuckGo results), and
gives the model only those page excerpts. A fact with a page read today counts as checked on the live web, whichever free
model answers.
Usage: python3 00-hq/tools/free_audit.py [--max 8] [--out FILE] [--dry-run] [--offline]. Standard library only; never prints keys.
"""
import json, os, re, subprocess, sys, urllib.request
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "03-kits", "research", "factcheck"))
import free_model_check as M  # gemini() with Google Search, groq(), parse(): the kit fact-check's free-model callers

FACTS = os.path.join(ROOT, "00-hq", "audit", "facts.md")
STALE_DAYS = 30
OR_MODELS = ["nvidia/nemotron-3-ultra-550b-a55b:free", "google/gemma-4-31b-it:free", "openrouter/free"]
IST = timezone(timedelta(hours=5, minutes=30))

PROMPT = """You re-check facts a small Indian company relies on. Today is {today}. Each fact below was true on the date
shown. Say whether it is STILL TRUE today. Prices, free tiers, limits and rules change, so look for the provider's own
current page.
Reply with ONLY a JSON array, one object per fact, in this exact shape:
[{{"id": "F1", "verdict": "STILL_TRUE|CHANGED|UNSURE", "now": "what is true today, empty if unchanged",
  "sources": ["url"]}}]

Facts:
{facts}"""


def stale_rows(text, today, days=STALE_DAYS):
    """Rows of the facts table whose verdict starts with VERIFIED and whose check date is older than `days`, oldest first."""
    out = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[1].upper().startswith("VERIFIED"):
            continue
        try:
            checked = date.fromisoformat(cells[2][:10])
        except ValueError:
            continue
        if (today - checked).days > days:
            out.append({"fact": cells[0], "checked": checked.isoformat(), "sources": cells[3]})
    return sorted(out, key=lambda r: r["checked"])


URL = re.compile(r"(?:https?://)?(?:[a-z0-9-]+\.)+(?:com|org|net|io|ai|dev|in|co|app|cloud|so|sh|me|gov|edu|tech|info|page|site)"
                 r"(?:/[^\s;,|)\]]*)?", re.I)
UA = {"User-Agent": "Mozilla/5.0 (compatible; kalpa-factcheck/1.0; +https://kalpalabs.dpdns.org)", "Accept-Language": "en"}
EXCERPT = 2500


def urls_in(cell):
    out = []
    for m in URL.finditer(cell or ""):
        u = m.group(0).rstrip(".")
        if "." not in u.split("/")[0] or u.lower().startswith(("e.g", "i.e")):
            continue
        out.append(u if u.startswith("http") else "https://" + u)
    return out


def page_text(url, timeout=15):
    """Readable text of one public page (scripts, styles and tags removed), or "" if it does not load."""
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if "html" not in (r.headers.get("Content-Type") or "html") and "text" not in (r.headers.get("Content-Type") or ""):
                return ""
            raw = r.read(600_000).decode("utf-8", "replace")
    except Exception as e:
        print(f"  page {url[:60]} {type(e).__name__}", file=sys.stderr)
        return ""
    raw = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw)
    text = re.sub(r"(?s)<[^>]+>", " ", raw)
    text = re.sub(r"&nbsp;|&#160;", " ", text).replace("&amp;", "&")
    return re.sub(r"\s+", " ", text).strip()


def search_links(query, get=None, n=2):
    """Top result links from DuckDuckGo's plain HTML page (free, no key)."""
    from urllib.parse import quote_plus, unquote, urlparse, parse_qs
    url = "https://html.duckduckgo.com/html/?q=" + quote_plus(query[:180])
    try:
        html = get(url) if get else urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read(400_000).decode("utf-8", "replace")
    except Exception as e:
        print(f"  search {type(e).__name__}", file=sys.stderr)
        return []
    out = []
    for href in re.findall(r'class="result__a"[^>]*href="([^"]+)"', html):
        if "uddg=" in href:
            href = unquote(parse_qs(urlparse(href.replace("&amp;", "&")).query).get("uddg", [""])[0])
        if href.startswith("http") and "duckduckgo.com" not in href and href not in out:
            out.append(href)
        if len(out) >= n:
            break
    return out


def ground(rows, fetch=page_text, search=search_links, per_fact=2):
    """{row index: [(url, excerpt)]}: the fact's own source pages first, search results when none of them load."""
    pages = {}
    for i, r in enumerate(rows):
        got = []
        for u in urls_in(r["sources"])[:3]:
            t = fetch(u)
            if len(t) > 200:
                got.append((u, t[:EXCERPT]))
            if len(got) >= per_fact:
                break
        if not got:
            for u in search(r["fact"][:160]):
                t = fetch(u)
                if len(t) > 200:
                    got.append((u, t[:EXCERPT]))
                if len(got) >= per_fact:
                    break
        if got:
            pages[i] = got
    return pages


def openrouter(prompt, key):
    for model in OR_MODELS:
        body = {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1, "max_tokens": 6000}
        try:
            r = M.post("https://openrouter.ai/api/v1/chat/completions",
                       {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, body, timeout=180)
            return model, r["choices"][0]["message"]["content"], []
        except Exception as e:
            print(f"  openrouter {model} {type(e).__name__}", file=sys.stderr)
    return None, "", []


GROUNDED = """
Pages fetched from the live web today (each fact's own sources, or search results). Judge each fact ONLY from its pages:
if its pages do not show the answer, say UNSURE, and put the page URLs you relied on in "sources".
{pages}"""


def ask(rows, env, today, callers=None, pages=None):
    """One batch to the best free model that answers: Gemini (live web) -> Groq -> OpenRouter. Returns (model, live_web, verdicts).
    With pages (ground()), every model reads today's pages, so the answer counts as live web when every fact had a page."""
    pages = pages or {}
    facts = "\n".join(f"F{i + 1} (true on {r['checked']}): {r['fact']}" for i, r in enumerate(rows))
    prompt = PROMPT.format(today=today.strftime("%d %B %Y"), facts=facts)
    if pages:
        prompt += GROUNDED.format(pages="\n".join(f"--- F{i + 1} · {u}\n{t}" for i in sorted(pages) for u, t in pages[i]))
    grounded = bool(rows) and len(pages) == len(rows)
    callers = callers or [("GEMINI_API_KEY", M.gemini, True), ("GROQ_API_KEY", M.groq, False), ("OPENROUTER_API_KEY", openrouter, False)]
    for key_name, fn, web in callers:
        if not env.get(key_name):
            continue
        model, text, links = fn(prompt, env[key_name])
        got = M.parse(text) if model else None
        if got:
            return model, web or grounded, got
    return None, False, []


def report(rows, model, web, verdicts, drafts, today):
    by_id = {v.get("id"): v for v in verdicts if isinstance(v, dict)}
    lines = [f"# Free fact-check & audit · {today.isoformat()}", "",
             f"Model: {model or 'none answered'}" + ("" if web or not model else " (no live web: treat CHANGED as a lead only)"),
             "", "| Fact (as recorded) | Last checked | Now | What is true today | Sources |", "|---|---|---|---|---|"]
    counts = {"STILL_TRUE": 0, "CHANGED": 0, "UNSURE": 0}
    changed = []
    for i, r in enumerate(rows):
        v = by_id.get(f"F{i + 1}", {})
        verdict = v.get("verdict") if v.get("verdict") in counts else "UNSURE"
        counts[verdict] += 1
        now = (v.get("now") or "").replace("|", "/")[:200]
        if verdict == "CHANGED":
            changed.append(r["fact"][:90])
        src = ", ".join(str(s) for s in (v.get("sources") or [])[:2]).replace("|", "/")
        lines.append(f"| {r['fact'][:160].replace('|', '/')} | {r['checked']} | {verdict} | {now} | {src} |")
    s = drafts.get("summary", {})
    lines += ["", f"Agent drafts: {s.get('drafts', 0)} checked, {s.get('with_issues', 0)} with claim problems "
              f"({', '.join(f'{k} {n}' for k, n in s.get('issue_kinds', {}).items()) or 'none'}).",
              "", "A CHANGED row is a lead, not a fact: confirm it on the provider's page plus a second source before",
              "changing prices, plans or advice (CLAUDE.md rule 8). Nothing was edited."]
    return "\n".join(lines), counts, changed


def telegram_text(counts, changed, drafts, model, web, today):
    s = drafts.get("summary", {})
    out = [f"Kalpa free fact-check · {today:%d %b}", "",
           f"Old facts re-checked: {sum(counts.values())} ({counts['STILL_TRUE']} still true, {counts['CHANGED']} changed, {counts['UNSURE']} unsure)"
           + ("" if web else " · no live web today")]
    out += [f"• changed: {c}" for c in changed[:5]]
    out += [f"Agent drafts with claim problems: {s.get('with_issues', 0)} of {s.get('drafts', 0)}",
            "", f"Free models ({model or 'none answered'}), no Claude usage. Report: 00-hq/audit/free-{today.isoformat()}.md"]
    return "\n".join(out)[:3900]


def drafts_check():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "00-hq", "agents", "facts_check.py")], capture_output=True, text=True, timeout=300)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"summary": {}}


def send(text, env):
    tok, chat = env.get("TELEGRAM_BOT_TOKEN", ""), env.get("CEO_CHAT_ID", "1905524851")
    if not tok or not chat or chat.startswith("-"):
        print(text + "\n(not sent: no token or not a private chat)")
        return
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", headers={"Content-Type": "application/json"},
                                 data=json.dumps({"chat_id": chat, "text": text, "disable_web_page_preview": True}).encode())
    try:
        urllib.request.urlopen(req, timeout=20).read()
        print("sent")
    except Exception as e:
        print(f"telegram send failed: {type(e).__name__}", file=sys.stderr)


def main(argv):
    env, today = dict(os.environ), datetime.now(IST).date()
    n = int(argv[argv.index("--max") + 1]) if "--max" in argv else 8
    out = argv[argv.index("--out") + 1] if "--out" in argv else os.path.join(ROOT, "00-hq", "audit", f"free-{today.isoformat()}.md")
    rows = stale_rows(open(FACTS, encoding="utf-8").read(), today)[:n]
    pages = ground(rows) if rows and "--offline" not in argv else {}
    print(f"pages read live: {len(pages)} of {len(rows)} facts")
    model, web, verdicts = ask(rows, env, today, pages=pages) if rows else ("no stale facts", True, [])
    drafts = drafts_check()
    text, counts, changed = report(rows, model, web, verdicts, drafts, today)
    open(out, "w", encoding="utf-8").write(text + "\n")
    print(f"{len(rows)} stale facts, {counts}, model {model}; wrote {os.path.relpath(out, ROOT)}")
    msg = telegram_text(counts, changed, drafts, model, web, today)
    print(msg) if "--dry-run" in argv else send(msg, env)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
