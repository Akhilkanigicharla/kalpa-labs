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
        assert sorted(p.name for p in Path(d, "kit").iterdir()) == ["cv.md", "job-ready-kit.xlsx", "letter.md", "report.md"]


def test_xlsx_package_for_google_sheets():
    from openpyxl import load_workbook
    bad = '=HYPERLINK("http://evil","x")'
    hostile = POST["job-data-analyst"].replace("Junior Data Analyst", bad, 1)
    for lang in ("en", "te"):
        k = jr.kit(dict(PROFILE, name=bad), hostile, lang)
        with tempfile.TemporaryDirectory() as d:
            path = jr.to_xlsx(k, lang, Path(d) / "kit.xlsx")
            wb = load_workbook(path)
            assert wb.sheetnames == ["Fit", "CV", "Letter", "Questions", "Plan"]
            fit, qs, pl = wb["Fit"], wb["Questions"], wb["Plan"]
            assert fit["B3"].value == k["fit"]["score"]
            cells = [c for ws in wb for row in ws.iter_rows() for c in row if isinstance(c.value, str)]
            assert all(c.data_type != "f" for c in cells)  # pasted text never becomes a formula
            assert any(c.value.startswith("=HYPERLINK") and c.data_type == "s" for c in cells)
            assert qs.max_row == 21 and qs["D1"].value == jr.T[lang]["answer"]
            assert pl.data_validations.dataValidation, "Done? column has a dropdown"
            if lang == "te":
                assert TELUGU.search(fit["A1"].value) and TELUGU.search(qs["D1"].value)
            assert bad in "\n".join(str(c.value) for c in wb["CV"]["A"])


def test_k262_samples_unicode_languages_and_location():
    """3 more posts as a free model wrote them (K262): non-breaking hyphens/spaces, markdown bold, ranges."""
    post = {n: (HERE / f"samples/{n}.txt").read_text(encoding="utf-8") for n in ("job-support", "job-tester", "job-sales")}
    assert "\u2011" in post["job-support"] and "\u202f" in post["job-support"]  # the odd characters are really there
    jobs = {n: jr.parse_job(t) for n, t in post.items()}
    assert all(j["years"] == 0 for j in jobs.values()), "0-2 years (any dash) means freshers can apply"
    assert "\u202f" not in jobs["job-support"]["title"]
    assert {"MS Office", "Telugu", "Hindi"} <= set(jobs["job-support"]["must"])
    assert "CRM" in jobs["job-support"]["nice"] and "CRM" in jobs["job-sales"]["nice"]
    assert {"API testing", "JIRA", "Selenium"} <= set(jobs["job-tester"]["nice"])
    k = {n: jr.kit(PROFILE, t) for n, t in post.items()}
    sup = k["job-support"]["fit"]
    assert not {"Telugu", "Hindi"} & set(sup["missing"]), "languages the student speaks are not gaps"
    one = jr.kit(dict(PROFILE, languages="Telugu", skills=None), post["job-support"])["fit"]  # a string, not a list
    assert "Telugu" not in one["missing"] and "Hindi" in one["missing"]
    assert sup["location_ok"] and not k["job-tester"]["fit"]["location_ok"] and not k["job-sales"]["fit"]["location_ok"]
    da = jr.kit(PROFILE, POST["job-data-analyst"])["fit"]["score"]
    assert all(da > x["fit"]["score"] for x in k.values())


def test_sheet_labels_read_naturally_in_telugu():
    """K264 review: everyday Telugu for the answer/done columns; no English header left in the TE sheet."""
    assert jr.T["te"]["answer"] == "నా సమాధానం" and jr.T["te"]["done"] == "పూర్తయిందా?"
    from openpyxl import load_workbook
    k = jr.kit(PROFILE, POST["job-data-analyst"], "te")
    with tempfile.TemporaryDirectory() as d:
        qs = load_workbook(jr.to_xlsx(k, "te", Path(d) / "kit.xlsx"))["Questions"]
        assert all(TELUGU.search(str(c.value)) for c in qs[1][1:]), [c.value for c in qs[1]]


if __name__ == "__main__":
    fails = 0
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            try: f(); print("ok  ", n)
            except Exception as e: fails += 1; print("FAIL", n, repr(e)[:300])
    sys.exit(1 if fails else 0)
