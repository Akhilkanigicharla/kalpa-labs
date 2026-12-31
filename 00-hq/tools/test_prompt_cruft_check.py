"""Prompt cruft check (A553, Akhil's reel 23 Dec 2026: Anthropic's prompt-audit signals, run for free in CI).
Run: python3 00-hq/tools/test_prompt_cruft_check.py"""
import pathlib, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import prompt_cruft_check as pcc  # noqa: E402


def run(files, eng_rows=3, worlds=("01-a", "02-b")):
    with tempfile.TemporaryDirectory() as d:
        tmp = pathlib.Path(d)
        for w in worlds:
            (tmp / w).mkdir()
        eng = tmp / "00-hq/design/ENGINEERING-CHECKS.md"
        eng.parent.mkdir(parents=True)
        eng.write_text("| # | Item |\n|---|---|\n" + "".join(f"| {i} | x |\n" for i in range(1, eng_rows + 1)),
                       encoding="utf-8")
        for rel, text in files.items():
            p = tmp / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        return pcc.check(tmp, list(files))


def test_clean_claude_md_passes():
    out = run({"CLAUDE.md": "# Rules\nUse the design system. Say what was done, then what Akhil does next.\n"})
    assert out == {"fail": [], "warn": [], "files": 1}


def test_scaffold_and_booster_fail():
    out = run({"01-a/CLAUDE.md": "Think carefully step by step.\nBe thorough and double-check your work.\n"})
    names = " ".join(out["fail"])
    assert "reasoning scaffold" in names and "generic booster" in names
    assert out["fail"][0].startswith("01-a/CLAUDE.md:1:")


def test_caps_pressure_needs_three():
    two = run({"CLAUDE.md": "You MUST test. NEVER deploy.\n"})
    three = run({"CLAUDE.md": "You MUST test.\nNEVER deploy.\nIMPORTANT: log it.\n"})
    assert two["fail"] == [] and len(three["fail"]) == 1 and "x3" in three["fail"][0]


def test_fenced_code_is_ignored():
    text = "Run this:\n```\necho 'think step by step' MUST NEVER ALWAYS\n```\nDone.\n"
    assert run({"CLAUDE.md": text})["fail"] == []


def test_free_model_skills_only_warn():
    out = run({"00-hq/agents/skills/copy/SKILL.md": "You MUST, MUST, MUST reply. Think step by step.\n"})
    assert out["fail"] == [] and len(out["warn"]) == 2


def test_vendored_and_other_files_are_skipped():
    out = run({".claude/skills/unslop/SKILL.md": "Think step by step.\n",
               "00-hq/vendor/x/CLAUDE.md": "Think step by step.\n",
               "docs/notes.md": "Think step by step.\n"})
    assert out == {"fail": [], "warn": [], "files": 0}


def test_own_and_product_skills_are_claude_files():
    out = run({".claude/skills/short-answers/SKILL.md": "Do not be lazy.\n",
               "08-microapps/map-story/skill/map-story/SKILL.md": "Use claude-3 for this.\n"})
    assert len(out["fail"]) == 2 and out["files"] == 2


def test_stale_counts_warn_not_fail():
    out = run({"CLAUDE.md": "The standard: 143 engineering checks. The map of HQ + seven worlds.\n"
                            "Also 3 engineering checks and HQ + two worlds.\n"})
    assert out["fail"] == []
    assert len(out["warn"]) == 2
    assert "143" in out["warn"][0] and "3 rows" in out["warn"][0]
    assert "seven" in out["warn"][1] and "2 world folders" in out["warn"][1]


def test_real_repo_has_no_fail():
    res = pcc.check(pcc.ROOT, pcc.tracked_files(pcc.ROOT))
    assert res["files"] >= 12, res["files"]
    assert res["fail"] == [], res["fail"]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"prompt cruft check: {len(tests)} tests pass")
