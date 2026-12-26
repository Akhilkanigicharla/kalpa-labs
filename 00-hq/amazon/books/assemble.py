"""Join a book's checked chapters into manuscript.md (23 Dec 2026).

Front matter (title page, copyright, how to use), chapters in book.json order from draft/, then a Sources list of
only the facts the text cites ([S#] -> numbered source with link and the date it was checked). No model involved.
Run: python3 00-hq/amazon/books/assemble.py <book folder>
"""
import glob, json, os, re, sys


def front(spec, listing, checked):
    year = checked[:4]
    return f"""---
title: "{spec['title']}"
subtitle: "{spec['subtitle']}"
author: "{listing.get('author', 'Kalpa Labs')}"
lang: en
---

# Copyright {{.unnumbered}}

Copyright © {year} {listing.get('author', 'Kalpa Labs')}. All rights reserved. No part of this book may be copied
without permission, except short quotes in reviews.

First edition, {year}.

This book is for education only. It is not medical, legal, financial or other professional advice.

Every research finding, statistic and piece of official advice in this book carries a source number in square brackets,
such as [S4]. The full list is in the Sources section at the end; each source was checked on {checked}. Worked examples
use invented people and numbers, and say so.

# How to Use This Book {{.unnumbered}}

Read one chapter at a time. Each chapter ends with a worked example, a checklist you can use straight away, a short
summary and a five-question quiz with answers. Try the quiz before you look at the answers: that is the method this
kind of book teaches.
"""


def sources(facts, cited):
    lines = ["# Sources {.unnumbered}", "",
             "Each source below was read at its own page on the date shown at the front of the book.", ""]
    for f in facts:
        if f["id"] in cited:
            lines.append(f"- [{f['id']}] {f['source']}. {f['url']}")
    return "\n".join(lines) + "\n"


def main(book):
    spec = json.load(open(os.path.join(book, "book.json"), encoding="utf-8"))
    listing = json.load(open(os.path.join(book, "listing.json"), encoding="utf-8"))
    pack = json.load(open(os.path.join(book, "sources.json"), encoding="utf-8"))
    files = sorted(glob.glob(os.path.join(book, "draft", "[0-9][0-9]-*.md")))
    if len(files) != len(spec["chapters"]):
        sys.exit(f"have {len(files)} chapters, book.json lists {len(spec['chapters'])}: write the rest first")
    body = "\n\n".join(open(f, encoding="utf-8").read().strip() for f in files)
    body = re.sub(r"^#\s+(?!Chapter)", "## ", body, flags=re.M)  # only chapter titles stay level 1
    cited = set(re.findall(r"\[(S\d+)\]", body))
    text = front(spec, listing, pack.get("checked", "")) + "\n" + body + "\n\n" + sources(pack["facts"], cited)
    open(os.path.join(book, "manuscript.md"), "w", encoding="utf-8").write(text)
    print(f"manuscript.md: {len(files)} chapters, {len(cited)} sources cited, {len(re.findall(r'\w+', text))} words")


if __name__ == "__main__":
    main(sys.argv[1])
