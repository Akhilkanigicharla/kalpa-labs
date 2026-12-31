"""Docs map (A550): a knowledge graph of the repo's own Markdown, stdlib only, no model, no install.

Idea from the 23 Dec 2026 reel (Chase AI: Graphify + Obsidian, so Claude Code walks a graph of docs
instead of grepping 145 files). Graphify's docs mode sends files to a model, which our rules keep off
(00-hq/tools/graph/README.md), so this builds the same kind of map from what the pages already say:
explicit Markdown links and the roadmap ids (A82, A550...) each page mentions.

  python3 00-hq/tools/docs_map.py query "gold bot backtest"   # best pages + what they link to / from
  python3 00-hq/tools/docs_map.py item A82                     # the roadmap line + every page that mentions it
  python3 00-hq/tools/docs_map.py lint                         # broken internal links (the wiki "lint" step)
  python3 00-hq/tools/docs_map.py obsidian                     # notes in docs-map-out/ (git-ignored); open the
                                                               # repo folder as an Obsidian vault to see the graph
Output is short on purpose (token rule): paths and titles, never page bodies.
"""
import math
import os
import re
import sys
from collections import Counter, defaultdict

SKIP = {".git", "node_modules", "vendor", "archive", ".claude", "graphify-out", "docs-map-out", "graft", "dist"}
OUT = "docs-map-out"
LINK = re.compile(r"\[[^\]]*\]\(([^)\s#]+\.md)(?:#[^)]*)?\)")
ITEM = re.compile(r"\bA(\d{1,4})\b")
PATH = re.compile(r"(?<![\w/.-])((?:0\d-[a-z]+|docs)/[\w./-]*[\w/])")  # repo paths written as text, e.g. `00-hq/tools/graph/`
WORD = re.compile(r"[a-z0-9]+")
STOP = set("the a an and or of to in on for with is are be it this that as at by from not no your you we our".split())


def _words(text):
    return [w for w in WORD.findall(text.lower()) if len(w) > 2 and w not in STOP]


def build(root="."):
    """Return {path: {title, words, links, items}} for every .md file under root (repo-relative paths)."""
    pages = {}
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP)
        for f in sorted(files):
            if not f.endswith(".md"):
                continue
            full = os.path.join(d, f)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            try:
                text = open(full, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            h1 = re.search(r"^#\s+(.+)$", text, re.M)
            links = set()
            for target in LINK.findall(text):
                if "://" in target:
                    continue
                base = root if target.startswith("/") else os.path.dirname(full)
                links.add(os.path.relpath(os.path.normpath(os.path.join(base, target.lstrip("/"))), root).replace(os.sep, "/"))
            pages[rel] = {"title": (h1.group(1).strip() if h1 else f[:-3])[:90],
                          "words": Counter(_words(text)),
                          "links": links,
                          "paths": set(PATH.findall(text)),
                          "items": {"A" + n for n in ITEM.findall(text)}}
    for rel, info in pages.items():  # most pages name others as plain paths, not [](links): keep the real ones
        for t in info.pop("paths"):
            t = t.rstrip("/.")
            hit = t if t in pages else t + "/README.md" if t + "/README.md" in pages else None
            if hit and hit != rel:
                info["links"].add(hit)
    return pages


def backlinks(pages):
    back = defaultdict(set)
    for p, info in pages.items():
        for t in info["links"]:
            if t in pages:
                back[t].add(p)
    return back


def query(pages, text, k=5):
    """Rank pages by BM25 on the query words (long pages like ROADMAP.md don't win by size); title and path
    words add a bonus."""
    terms = _words(text)
    if not terms:
        return []
    n = len(pages)
    size = {p: sum(i["words"].values()) for p, i in pages.items()}
    avg = sum(size.values()) / max(n, 1)
    df = Counter(w for info in pages.values() for w in set(info["words"]) if w in terms)
    scored = []
    for p, info in pages.items():
        head = set(_words(info["title"] + " " + p))
        tf = lambda w: info["words"][w] * 2.2 / (info["words"][w] + 1.2 * (0.25 + 0.75 * size[p] / avg))
        s = sum((tf(w) + (1.5 if w in head else 0)) * math.log(1 + n / (1 + df[w]))
                for w in terms if info["words"][w] or w in head)
        if s > 0:
            scored.append((round(s, 3), p))
    return [p for _, p in sorted(scored, key=lambda x: (-x[0], x[1]))[:k]]


def roadmap_lines(root="."):
    lines = {}
    path = os.path.join(root, "00-hq", "ROADMAP.md")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            m = re.search(r"\*\*(A\d+)\*\*\s*(.*)", line)
            if m and m.group(1) not in lines:
                lines[m.group(1)] = re.sub(r"\s+", " ", m.group(2)).strip()[:140]
    return lines


def broken(pages):
    return sorted((p, t) for p, info in pages.items() for t in info["links"] if t not in pages and not t.startswith(".."))


def write_obsidian(pages, root=".", out=OUT):
    """One note per roadmap id with [[links]] to the pages that mention it. Vault = the repo folder."""
    road = roadmap_lines(root)
    by_item = defaultdict(set)
    for p, info in pages.items():
        for i in info["items"]:
            by_item[i].add(p)
    folder = os.path.join(root, out, "items")
    os.makedirs(folder, exist_ok=True)
    for i, ps in by_item.items():
        if i not in road and len(ps) < 2:
            continue  # a stray "A4" in prose, not a roadmap item
        body = [f"# {i}", "", road.get(i, "(not in ROADMAP.md)"), "", "Mentioned in:"]
        body += [f"- [[{p[:-3]}]]" for p in sorted(ps)]
        with open(os.path.join(folder, f"{i}.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(body) + "\n")
    return len(os.listdir(folder))


def main(argv, root="."):
    if len(argv) < 2 or argv[1] not in {"query", "item", "lint", "obsidian", "stats"}:
        print(__doc__.strip().splitlines()[0]); print("usage: docs_map.py query <words> | item <A-id> | lint | obsidian | stats")
        return 2
    pages = build(root)
    cmd = argv[1]
    if cmd == "query":
        back = backlinks(pages)
        for p in query(pages, " ".join(argv[2:])):
            info = pages[p]
            print(f"{p}  {info['title']}")
            out = sorted(t for t in info["links"] if t in pages)[:3]
            inn = sorted(back[p])[:3]
            if out:
                print("   links to:", ", ".join(out))
            if inn:
                print("   linked from:", ", ".join(inn))
            if info["items"]:
                print("   items:", " ".join(sorted(info["items"], key=lambda x: int(x[1:]))[:8]))
    elif cmd == "item":
        i = argv[2].upper() if len(argv) > 2 else ""
        print(i, roadmap_lines(root).get(i, "(not in ROADMAP.md)"))
        for p in sorted(p for p, info in pages.items() if i in info["items"])[:20]:
            print("  ", p)
    elif cmd == "lint":
        bad = broken(pages)
        print(f"{len(bad)} broken internal links")
        for p, t in bad[:10]:
            print(f"  {p} -> {t}")
    elif cmd == "obsidian":
        n = write_obsidian(pages, root)
        print(f"{n} item notes in {OUT}/items; open the repo folder as an Obsidian vault and use Graph view")
    else:
        links = sum(len(i["links"]) for i in pages.values())
        print(f"{len(pages)} pages, {links} links, {len(broken(pages))} broken")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
