"""A140 checks: 3 sample posts give a fit score, CV and letter; Telugu view; worst-case input.
Run: python3 03-kits/job-ready/test_jobready.py (or pytest)."""
import json, re, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import jobready as jr

PROFILE = json.loads((HERE / "samples/profile-fresher.json").read_text(encoding="utf-8"))
POST = {n: (HERE / f"samples/{n}.txt").read_text(encoding="utf-8") for n in ("job-data-analyst", "job-java-dev", "job-accounts")}
TELUGU = re.compile(r"[ఀ-౿]")


def test_three_samples_give_score_cv_letter():
    seen = {}
    for name, post in POST.items():
        k = jr.kit(PROFILE, post)
        f = k["fit"]
        assert 0 <= f["score"] <= 100 and f["verdict"] in ("strong", "good", "moderate", "weak", "poor"), name
        assert PROFILE["name"] in k["cv"] and "## Skills" in k["cv"] and "## Projects" in k["cv"], name
        assert k["job"]["company"] in k["letter"] and k["letter"].rstrip().endswith(PROFILE["name"]), name
        assert len(jr.questions(k["job"], f)) == 20 and k["report"].count("\n20. ") == 1, name
        assert len(jr.plan(f)) == 4, name
        seen[name] = f
    # the data-analyst post is the student's target: it must rank first and the job ladder must make sense
    da, java, acc = seen["job-data-analyst"], seen["job-java-dev"], seen["job-accounts"]
    assert da["score"] >= 75 and da["verdict"] == "strong", da
    assert da["score"] > java["score"] and da["score"] > acc["score"]
    assert {"SQL", "Excel", "Python"} <= set(da["matched"]) and "Power BI" in da["missing"]
    assert java["parts"]["experience"] < 70 and "Spring Boot" in java["missing"]
    assert not java["location_ok"] and not acc["location_ok"]  # Bengaluru / Vijayawada, will not relocate


def test_parse_job_sections_years_and_html():
    j = jr.parse_job(POST["job-java-dev"])
    assert j["years"] == 2 and j["company"].startswith("Sample Soft") and j["location"] == "Bengaluru"
    assert set(j["must"]) >= {"Java", "Spring Boot", "SQL", "Git"} and set(j["nice"]) == {"AWS", "Docker"}
    a = jr.parse_job(POST["job-accounts"])
    assert a["title"] == "Accounts Executive" and a["years"] == 1 and "<" not in a["company"]
    assert {"Tally", "GST", "Excel", "Telugu", "English"} <= set(a["must"])
    assert jr.parse_job(POST["job-data-analyst"])["years"] == 0  # "Freshers welcome"


def test_cv_puts_matched_skills_first():
    k = jr.kit(PROFILE, POST["job-data-analyst"])
    skills = k["cv"].split("## Skills\n", 1)[1].splitlines()[0].split(", ")
    assert skills[:3] == [s for s in k["fit"]["matched"]][:3]
    k = jr.kit(dict(PROFILE, skills=PROFILE["skills"] + ["Figma"]), POST["job-data-analyst"])
    assert "Figma" in k["cv"] and k["cv"].count("SQL") >= 1 and "MS Excel" not in k["cv"].split("## Skills")[1].split("##")[0]


def test_letter_names_one_gap_and_a_project():
    k = jr.kit(PROFILE, POST["job-java-dev"])
    assert "College canteen sales dashboard" in k["letter"] and "learning Java" in k["letter"] and "with SQL and Git," in k["letter"]


def test_telugu_view():
    k = jr.kit(PROFILE, POST["job-data-analyst"], "te")
    heads = [l for l in k["report"].splitlines() if l.startswith("#") or l.startswith("**")]
    assert heads and all(TELUGU.search(h) for h in heads), heads
    assert "Power BI" in k["report"]  # skill names stay as employers write them
    assert len(set(jr.T["en"]) ^ set(jr.T["te"])) == 0  # every label has a Telugu line


def test_worst_case_input():
    for post in ["", "   \n", "🙂" * 5000, "<script>alert(1)</script>Engineer", "x" * 200_000, "Python " * 10_000]:
        k = jr.kit({}, post)
        assert 0 <= k["fit"]["score"] <= 100 and "<script" not in k["report"]
    long_name = {"name": "Venkata Sai Lakshmi Narasimha " * 4, "skills": ["Python"], "projects": [{}], "education": []}
    k = jr.kit(long_name, POST["job-data-analyst"])
    assert "## Education\n-" in k["cv"]
    try:
        jr.kit(PROFILE, POST["job-java-dev"], "fr"); raise AssertionError("bad lang accepted")
    except ValueError:
        pass


def test_cli_saves_nothing_without_out():
    with tempfile.TemporaryDirectory() as d:
        cmd = [sys.executable, str(HERE / "jobready.py"), "--job", str(HERE / "samples/job-data-analyst.txt"),
               "--profile", str(HERE / "samples/profile-fresher.json"), "--lang", "te"]
        r = subprocess.run(cmd, cwd=d, capture_output=True, text=True, check=True)
        assert re.match(r"\d+/100 \w+", r.stdout) and not any(Path(d).iterdir())
        subprocess.run(cmd + ["--out", d + "/kit"], capture_output=True, check=True)
        assert sorted(p.name for p in Path(d, "kit").iterdir()) == ["cv.md", "letter.md", "report.md"]


if __name__ == "__main__":
    fails = 0
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("ok  ", n)
            except Exception as e: fails += 1; print("FAIL", n, repr(e)[:300])
    sys.exit(1 if fails else 0)
