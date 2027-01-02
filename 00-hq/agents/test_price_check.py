#!/usr/bin/env python3
"""price_check.py: locked prices pass, others are listed with file and line; free plans and study notes are left out."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import price_check as P  # noqa: E402

d = tempfile.mkdtemp()
facts = os.path.join(d, "facts.md")
open(facts, "w").write("- Map Story ₹299; both ₹499. Tab Lifeboat Pro $4 a month, $19 a year. Rs. 1,499 a year.\n")
site = os.path.join(d, "00-hq/site/x"); os.makedirs(site)
open(os.path.join(site, "index.html"), "w").write("<p>Map Story ₹299</p>\n<p>Video $20</p>\n<p>₹0 to try</p>\n<b>₹1,499</b>\n")
os.makedirs(os.path.join(d, "00-hq/site/kits/notes"))
open(os.path.join(d, "00-hq/site/kits/notes/a.html"), "w").write("SI ₹200")
assert P.locked(facts) == {("INR", 299.0), ("INR", 499.0), ("USD", 4.0), ("USD", 19.0), ("INR", 1499.0)}
r = P.check(d, facts)
assert r["not_locked"] == 1 and r["rows"][0]["price"] == "$20" and r["rows"][0]["line"] == 2, r
assert "| 00-hq/site/x/index.html | 2 | $20 |" in P.table(r)
print("price check: all checks passed")
