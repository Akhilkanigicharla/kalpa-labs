"""DESIGN.md (A510) is generated from tokens.css: every role token is read in light and dark, and the committed file
is up to date. Run: python3 00-hq/design/test_design_md.py"""
import pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import design_md  # noqa: E402


def test_every_token_has_light_and_dark():
    light, dark = design_md.parse(design_md.TOKENS.read_text(encoding="utf-8"))
    for t, _, _ in design_md.ROLES + [(w, "", "") for w, _ in design_md.WORLDS]:
        assert light.get(t, "").startswith("#") and dark.get(t, "").startswith("#"), t


def test_nine_sections_in_order():
    text = design_md.build(design_md.TOKENS.read_text(encoding="utf-8"))
    heads = [l for l in text.splitlines() if l.startswith("## ")]
    assert [h.split(". ", 1)[0] for h in heads] == [f"## {i}" for i in range(1, 10)], heads


def test_committed_file_is_fresh():
    assert design_md.main(["--check"]) == 0


def test_no_em_dash_in_sentences():
    assert "\u2014" not in design_md.OUT.read_text(encoding="utf-8")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
