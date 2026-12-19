"""The vendored Vercel Web Interface Guidelines skill (A510, Akhil's reel of 19 Dec 2026) stays exactly the pinned,
MIT-licensed upstream file, with its credit row. Run: python3 00-hq/tools/test_web_guidelines_skill.py"""
import hashlib, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKILL = ROOT / ".claude/skills/web-interface-guidelines"


def test_rules_file_matches_recorded_hash():
    recorded = re.search(r"sha256 ([0-9a-f]{64})", (SKILL / "SOURCE.txt").read_text(encoding="utf-8")).group(1)
    actual = hashlib.sha256((SKILL / "references/command.md").read_bytes()).hexdigest()
    assert actual == recorded, f"references/command.md changed: {actual} != {recorded} (update SOURCE.txt only after a review)"


def test_licence_and_credit():
    assert (SKILL / "LICENSE").read_text(encoding="utf-8").startswith("MIT License")
    assert "Vercel Labs" in (SKILL / "LICENSE").read_text(encoding="utf-8")
    assert "web-interface-guidelines" in (ROOT / ".claude/skills/THIRD_PARTY.md").read_text(encoding="utf-8")


def test_wrapper_is_ours_and_reads_kalpa_rules_first():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert text.startswith("---\nname: web-interface-guidelines\n")
    assert "KALPA.md" in text and "Do not fetch rules from the network" in text
    assert "44 px" in (SKILL / "KALPA.md").read_text(encoding="utf-8")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
