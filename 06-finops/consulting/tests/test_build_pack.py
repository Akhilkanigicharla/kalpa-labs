"""AI policy document pack (p2_guardrails/build_pack.py). Synthetic data only. No network."""
import copy
import csv
import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "p2_guardrails"))
import build_pack  # noqa: E402

EXAMPLE = KIT / "p2_guardrails" / "pack_example_SYNTHETIC.json"


def _answers():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def test_example_builds_clean_pack_with_no_blanks_or_internal_notes(tmp_path):
    blanks, problems, lawyer = build_pack.build(_answers(), tmp_path)
    assert blanks == [] and problems == [] and lawyer >= 20
    for f in ("ai-usage-policy.md", "privacy-notice.md"):
        text = (tmp_path / f).read_text()
        assert "{{" not in text and "build_pack" not in text and "[LAWYER CHECK]" in text
        assert "Kalpa Labs" not in text and "good practice" not in text and "\n> " not in text
    notice = (tmp_path / "privacy-notice.md").read_text()
    for s in ("**Phone number**: used to send order updates", "(optional)", "We reply within 30 days",
              "Data Protection Board of India", "privacy@demochai.example", "not meant for anyone under 18",
              "A person reviews AI answers before they count"):
        assert s in notice, s
    policy = (tmp_path / "ai-usage-policy.md").read_text()
    assert "emotion recognition; profiling children" in policy and "365 days" in policy
    rows = list(csv.DictReader((tmp_path / "model-register.csv").open()))
    assert rows[0]["system_id"] == "AI-001" and rows[0]["owner"] == "Support lead"
    readme = (tmp_path / "READ-ME-FIRST.md").read_text()
    assert "Nothing: every blank is filled" in readme and "13 May 2027" in readme and "SPDI" in readme
    marks = sum((tmp_path / f).read_text().count("[LAWYER CHECK]") for f in ("ai-usage-policy.md", "privacy-notice.md"))
    assert lawyer == marks - 2 and f"## {lawyer} points" in readme


def test_checks_catch_legal_limits_and_missing_items(tmp_path):
    a = _answers()
    a["notice"]["response_days"] = 120
    a["policy"]["log_retention_days"] = 90
    a["company"]["languages"] = ["Telugu"]
    a["notice"]["data_items"].append({"item": "Location"})
    a["systems"][0]["owner"] = ""
    a["systems"][0]["colour"] = "red"
    a["policy"]["review_date"] = "2029-01-15"
    problems = build_pack.checks(a)
    joined = " | ".join(problems)
    cap = build_pack.MAX_RESPONSE_DAYS_NOW if build_pack.date.today() < build_pack.SPDI_UNTIL else build_pack.MAX_RESPONSE_DAYS  # 30 days while SPDI applies (legal read 13 Dec)
    for s in (f"at most {cap}", "at least 365", "includes English", "'Location' has no purpose", "named owner",
              "unknown column(s) colour", "at most 12 months later"):
        assert s in joined, s
    blanks, probs, _ = build_pack.build(a, tmp_path)
    assert probs == problems and "(purpose missing)" in (tmp_path / "privacy-notice.md").read_text()


def test_children_yes_switches_text_and_missing_answers_leave_blanks(tmp_path):
    a = _answers()
    a["notice"]["children"] = True
    del a["policy"]["consequences"]
    blanks, _, _ = build_pack.build(a, tmp_path)
    assert "verifiable consent from your parent" in (tmp_path / "privacy-notice.md").read_text()
    assert blanks == ["ai-usage-policy.md: {{policy.consequences}}"]


def test_cli_fails_on_open_items_unless_draft(tmp_path):
    a = copy.deepcopy(_answers())
    a["systems"] = []
    p = tmp_path / "a.json"
    p.write_text(json.dumps(a))
    assert build_pack.main([str(p), "--out", str(tmp_path / "x")]) == 1
    assert build_pack.main([str(p), "--out", str(tmp_path / "y"), "--draft"]) == 0
    assert build_pack.main([str(EXAMPLE), "--out", str(tmp_path / "z")]) == 0
    bad = tmp_path / "bad.json"
    bad.write_text("[1, 2]")
    assert build_pack.main([str(bad), "--out", str(tmp_path / "w")]) == 1


def test_every_template_blank_is_answered_by_the_example():
    flat = build_pack.derive(_answers())
    for t in ("ai-use-policy.md", "dpdp-privacy-notice.md"):
        text = (build_pack.TPL / t).read_text()
        missing = {m.group(1) for m in build_pack.BLANK.finditer(text)} - set(flat)
        assert not missing, (t, missing)


def test_empty_injected_and_wrong_type_answers_are_caught(tmp_path):
    a = _answers()
    a["policy"]["purpose"] = "{{company.legal_name}} and {{ todo }}"
    a["policy"]["consequences"] = "   "
    a["company"]["languages"] = "English"
    a["notice"]["data_items"].append("Location")
    a["systems"].append("not a row")
    blanks, problems, _ = build_pack.build(a, tmp_path)
    joined = " | ".join(problems)
    assert "'{{' or '}}'" in joined and "a list that includes English" in joined
    assert "each as an object" in joined and "systems[2]: must be an object" in joined
    assert blanks == ["ai-usage-policy.md: {{policy.consequences}}"]
    assert build_pack.main([str(EXAMPLE), "--out", str(tmp_path / "ok")]) == 0


def test_no_ai_features_says_so_without_a_review_line(tmp_path):
    a = _answers()
    a["notice"]["ai_features"] = []
    build_pack.build(a, tmp_path)
    notice = (tmp_path / "privacy-notice.md").read_text()
    assert "We do not use AI on your personal data." in notice and "reviews AI answers" not in notice
