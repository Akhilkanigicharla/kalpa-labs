#!/usr/bin/env python3
"""Offline tests for free_audit.py (no network). Run: python3 00-hq/tools/test_free_audit.py"""
import os, sys, tempfile
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import free_audit as A

T = date(2026, 12, 18)
n = 0
def check(c, name):
    global n
    assert c, name
    n += 1

table = """| Fact | Verdict | Checked | Sources / test |
|---|---|---|---|
| Groq free: 8k tokens/min | VERIFIED | 2026-10-18 | console.groq.com |
| Old wrong thing | WRONG | 2026-10-18 | x |
| Fresh fact | VERIFIED (live) | 2026-12-10 | y |
| Sarvam ₹100 credit | VERIFIED (official) | 2026-10-01 | docs |
| bad date row | VERIFIED | soon | z |
"""
rows = A.stale_rows(table, T)
check([r["fact"] for r in rows] == ["Sarvam ₹100 credit", "Groq free: 8k tokens/min"], f"stale VERIFIED rows, oldest first {rows}")
check(A.stale_rows(open(A.FACTS, encoding="utf-8").read(), T), "the real facts register has stale rows to re-check")

calls = []
def dead(prompt, key):
    calls.append("gemini"); return None, "", []
def groq(prompt, key):
    calls.append("groq"); assert "F1 (true on 2026-10-01): Sarvam" in prompt and "18 December 2026" in prompt
    return "qwen", 'sure: [{"id": "F1", "verdict": "CHANGED", "now": "₹1,000 credit", "sources": ["docs.sarvam.ai"]}, {"id": "F2", "verdict": "STILL_TRUE"}]', []
env = {"GEMINI_API_KEY": "g", "GROQ_API_KEY": "q"}
model, web, v = A.ask(rows, env, T, [("GEMINI_API_KEY", dead, True), ("GROQ_API_KEY", groq, False), ("OPENROUTER_API_KEY", dead, False)])
check(calls == ["gemini", "groq"] and model == "qwen" and web is False and len(v) == 2, "falls back from Gemini to Groq; OpenRouter skipped without a key")
check(A.ask(rows, {}, T)[0] is None, "no keys: no model")

# live web without a paid search: each fact's own source pages, then DuckDuckGo when none load (22 Dec 2026)
check(A.urls_in("developers.facebook.com/docs/whatsapp/messaging-limits; blueticks.co (Aug 2026), e.g. x") ==
      ["https://developers.facebook.com/docs/whatsapp/messaging-limits", "https://blueticks.co"], "source cell to page links")
served = {"https://console.groq.com": "Groq free tier: 8k tokens per minute. " * 20}
fetch = lambda u: served.get(u, "")
pages = A.ground(rows, fetch, lambda q: ["https://found.example.com/sarvam"] if "Sarvam" in q else [])
check(list(pages) == [1] and pages[1][0][0] == "https://console.groq.com", "own source page read; a fact whose pages fail and search finds nothing gets none")
served["https://found.example.com/sarvam"] = "Sarvam gives every new account a one-time credit. " * 20
pages = A.ground(rows, fetch, lambda q: ["https://found.example.com/sarvam"] if "Sarvam" in q else [])
check(sorted(pages) == [0, 1] and pages[0][0][0].startswith("https://found"), "search results stand in when the fact's own sources do not load")
seen = []
def grounded_model(prompt, key):
    seen.append(prompt); return "free", '[{"id": "F1", "verdict": "STILL_TRUE"}, {"id": "F2", "verdict": "STILL_TRUE"}]', []
m2, web2, _ = A.ask(rows, {"OPENROUTER_API_KEY": "k"}, T, [("OPENROUTER_API_KEY", grounded_model, False)], pages)
check(web2 is True and "Pages fetched from the live web today" in seen[0] and "--- F2 · https://console.groq.com" in seen[0],
      "a model without its own search counts as live web when every fact had a page read today")
m3, web3, _ = A.ask(rows, {"OPENROUTER_API_KEY": "k"}, T, [("OPENROUTER_API_KEY", grounded_model, False)], {1: pages[1]})
check(web3 is False, "one fact without a page keeps the report's 'no live web' warning")
html = ('<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fdevelopers.facebook.com%2Fdocs%2Fx&amp;rut=1">A</a>'
        '<a class="result__a" href="https://example.org/b">B</a><a class="result__a" href="https://example.org/c">C</a>')
check(A.search_links("q", get=lambda u: html) == ["https://developers.facebook.com/docs/x", "https://example.org/b"], "DuckDuckGo result links")

drafts = {"summary": {"drafts": 10, "with_issues": 2, "issue_kinds": {"price": 3}}}
text, counts, changed = A.report(rows, model, web, v, drafts, T)
check(counts == {"STILL_TRUE": 1, "CHANGED": 1, "UNSURE": 0} and changed == ["Sarvam ₹100 credit"], f"counts {counts}")
check("no live web" in text and "| CHANGED | ₹1,000 credit | docs.sarvam.ai |" in text and "Nothing was edited." in text, "report text")
_, c2, _ = A.report(rows, "m", True, [{"id": "F1", "verdict": "maybe"}], drafts, T)
check(c2["UNSURE"] == 2, "odd or missing verdicts count as UNSURE")
msg = A.telegram_text(counts, changed, drafts, model, web, T)
check("2 (1 still true, 1 changed, 0 unsure)" in msg and "changed: Sarvam" in msg and "2 of 10" in msg and "no Claude usage" in msg, "telegram text")
check(len(A.telegram_text(counts, changed * 50, drafts, model, web, T)) <= 3900, "fits one message")

# end to end, dry run, no keys: writes the report, sends nothing
out = os.path.join(tempfile.mkdtemp(), "r.md")
for k in ("GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "TELEGRAM_BOT_TOKEN"):
    os.environ.pop(k, None)
check(A.main(["--max", "3", "--out", out, "--dry-run", "--offline"]) == 0 and "Free fact-check & audit" in open(out).read(), "main dry run")
print(f"PASS free_audit: {n} checks")
