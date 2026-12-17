"""The 15 project docs (00-hq/PROJECT-DOCS.md, Akhil's reel of 17 Dec 2026): every Kalpa file the map names exists,
and every world's CLAUDE.md keeps its required sections. Run: python3 00-hq/tools/test_project_docs.py"""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[2]
MAP = ROOT / "00-hq/PROJECT-DOCS.md"
ROOT_SECTIONS = ["Project", "Commands", "Structure", "Style", "Rules", "Workflow", "Gotchas", "Done means"]   # CLAUDE.md reel
WORLD_SECTIONS = ["Project", "Commands", "Rules", "Done means"]   # worlds inherit Style + Workflow from the root file


def named_paths():
    """Every backticked repo path in the map's Kalpa-file column (globs and commands skipped)."""
    out = []
    for line in MAP.read_text(encoding="utf-8").splitlines():
        if not re.match(r"\| \d+ \|", line):
            continue
        for p in re.findall(r"`([^`\s]+)`", line.split("|")[4]):
            if "<" in p or "*" in p or p.startswith(("python3", "node", "git")) or "/" not in p and not p.endswith(".md"):
                continue
            out.append(p if "/" in p else p)
    return out


def test_map_has_15_rows():
    rows = [l for l in MAP.read_text(encoding="utf-8").splitlines() if re.match(r"\| \d+ \|", l)]
    assert len(rows) == 15, len(rows)


def test_every_named_file_exists():
    missing = [p for p in named_paths() if not (ROOT / p).exists() and not (ROOT / "00-hq" / p).exists()]
    assert not missing, missing


def heads(path):
    return [h.strip() for h in re.findall(r"^## (.+)$", path.read_text(encoding="utf-8"), re.M)]


def test_root_claude_md_has_8_sections():
    h = heads(ROOT / "CLAUDE.md")
    assert all(any(x.startswith(s) for x in h) for s in ROOT_SECTIONS), h


def test_world_claude_md_sections():
    worlds = sorted(d for d in ROOT.glob("0[1-8]-*") if d.is_dir())
    assert len(worlds) >= 8, worlds
    bad = {str(d.relative_to(ROOT)): ["no CLAUDE.md"] for d in worlds if not (d / "CLAUDE.md").exists()}
    for f in sorted(ROOT.glob("0[1-8]-*/CLAUDE.md")):
        h = heads(f)
        miss = [s for s in WORLD_SECTIONS if not any(x.startswith(s) for x in h)]
        if miss:
            bad[str(f.relative_to(ROOT))] = miss
    assert not bad, bad


if __name__ == "__main__":
    tests = [f for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    for t in tests:
        t()
    print(f"project docs tests: {len(tests)} passed")
