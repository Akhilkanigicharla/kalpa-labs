import io, os, sys, tempfile
from contextlib import redirect_stdout
sys.path.insert(0, os.path.dirname(__file__))
from docs_map import build, query, backlinks, broken, write_obsidian, main

d = tempfile.mkdtemp()
os.makedirs(os.path.join(d, "00-hq", "research"))
files = {
    "00-hq/ROADMAP.md": "# Roadmap\n- [x] **A82** hq · Code map with Graphify\n- [ ] **A550** hq · Docs map\n",
    "00-hq/research/gold.md": "# Gold bot backtest\nBacktest of the gold bot v1.9 (A82). See [code map](../tools.md) and [gone](missing.md#x).\n",
    "00-hq/tools.md": "# Tools\nGraphify code map, A82 and A550. Web [link](https://example.com/x.md) is ignored.\n",
    "00-hq/other.md": "# Salon bot\nBotBhai replies in five languages. Root link [r](/00-hq/tools.md).\n",
    "node_modules/x.md": "# skipped gold gold gold\n",
}
for rel, text in files.items():
    p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(text)

pages = build(d)
assert "node_modules/x.md" not in pages, "skip folders"
assert pages["00-hq/research/gold.md"]["links"] == {"00-hq/tools.md", "00-hq/research/missing.md"}, pages["00-hq/research/gold.md"]["links"]
assert pages["00-hq/other.md"]["links"] == {"00-hq/tools.md"}, "root-relative link"
assert pages["00-hq/tools.md"]["links"] == set(), "web links ignored"
assert pages["00-hq/tools.md"]["items"] == {"A82", "A550"}
assert query(pages, "gold backtest")[0] == "00-hq/research/gold.md"
assert query(pages, "the and of") == [] and query(pages, "zzzz") == []
assert backlinks(pages)["00-hq/tools.md"] == {"00-hq/research/gold.md", "00-hq/other.md"}
assert broken(pages) == [("00-hq/research/gold.md", "00-hq/research/missing.md")]

n = write_obsidian(pages, d)
note = open(os.path.join(d, "docs-map-out", "items", "A82.md")).read()
assert n == 2 and "Code map with Graphify" in note and "[[00-hq/research/gold]]" in note, (n, note)

buf = io.StringIO()
with redirect_stdout(buf):
    assert main(["x", "item", "a550"], d) == 0
    assert main(["x", "query", "gold"], d) == 0
    assert main(["x", "nope"], d) == 2
out = buf.getvalue()
assert "A550 hq · Docs map" in out and "00-hq/tools.md" in out and "links to: 00-hq/tools.md" in out, out

# the real repo: enough pages to be useful, and a query finds the Graphify code map page
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
real = build(root)
assert len(real) > 500, len(real)
assert "00-hq/tools/graph/README.md" in query(real, "graphify code map", k=10)
print("docs_map tests passed")
