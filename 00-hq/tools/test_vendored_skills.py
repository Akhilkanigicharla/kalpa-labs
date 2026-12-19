"""Vendored design skills stay legal and credited (reel of 19 Dec 2026: unslop, logo-design, pixelfx).
- logo-design ships without its 1,432 reference logos (other companies' trademarks, not MIT): none tracked by git.
- every copied skill keeps its licence, a SOURCE.txt pin and a Kalpa rules file, and is listed in THIRD_PARTY.md.
Run: python3 00-hq/tools/test_vendored_skills.py"""
import pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".claude/skills"
PINNED = {"unslop": "7b01aa9", "logo-design": "9e92d677c1c4b971c13f492d62d81a3de7d27442"}


def tracked(path):
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--", path], capture_output=True, text=True, check=True)
    return [l for l in out.stdout.splitlines() if l.strip()]


def test_no_trademark_logos_in_git():
    files = tracked(".claude/skills/logo-design/assets/library/svg")
    assert not files, f"{len(files)} reference logos are tracked: remove them (git rm --cached) and keep them local"


def test_svg_folder_is_ignored():
    r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q",
                        ".claude/skills/logo-design/assets/library/svg/x.svg"])
    assert r.returncode == 0, "add .claude/skills/logo-design/assets/library/svg/ to .gitignore"


def test_licence_pin_and_rules_present():
    for name, commit in PINNED.items():
        d = SKILLS / name
        for f in ("SKILL.md", "LICENSE", "SOURCE.txt", "KALPA.md"):
            assert (d / f).is_file(), f"{name}/{f} missing"
        assert commit in (d / "SOURCE.txt").read_text(encoding="utf-8"), f"{name}: SOURCE.txt must pin {commit}"


def test_unslop_credit_kept():
    lic = (SKILLS / "unslop/LICENSE").read_text(encoding="utf-8")
    assert "Attribution 4.0 International" in lic
    assert "Damir Sokolovsky" in (SKILLS / "unslop/SKILL.md").read_text(encoding="utf-8")
    assert "Damir Sokolovsky" in (SKILLS / "unslop/KALPA.md").read_text(encoding="utf-8")


def test_listed_in_third_party():
    text = (SKILLS / "THIRD_PARTY.md").read_text(encoding="utf-8")
    for repo in ("heydamir/unslop", "kaankiziltug/logo-design-skill"):
        assert repo in text, f"{repo} missing from .claude/skills/THIRD_PARTY.md"


if __name__ == "__main__":
    n = 0
    for k, f in list(globals().items()):
        if k.startswith("test_") and callable(f):
            f(); n += 1
    print(f"vendored skills: {n} checks pass")
