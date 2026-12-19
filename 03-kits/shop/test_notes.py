import importlib.util, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_s = importlib.util.spec_from_file_location("build_notes", HERE / "build_notes.py")
N = importlib.util.module_from_spec(_s); _s.loader.exec_module(N)


def test_only_kits_on_sale_with_checked_notes():
    for kit in N.EXAMS:
        if kit in N.NOTES_ONLY:  # free notes without a kit: its own three-way check file covers every note
            import json
            rows = json.loads((ROOT / N.NOTES_ONLY[kit]).read_text(encoding="utf-8"))
            assert len(rows) == len(json.loads((N.MEMORY / f"{N.EXAMS[kit][0]}.json").read_text(encoding="utf-8"))["notes"]), kit
            assert all(r["verdict"] in ("ok", "fix") and r["sources"] for r in rows), kit
            assert all(r.get("check3", {}).get("verdict") in ("ok", "fix") for r in rows if r["verdict"] == "fix"), kit
        else:
            assert kit in N.S.CFG["official_checked"], kit
        assert len(N.notes(kit)) >= 50, kit


def test_pages_build_and_carry_no_prices_or_payment(tmp_path):
    out, pages = N.build(tmp_path)
    assert len(pages) == 1 + len(N.EXAMS)
    for p in pages:
        t = (out / p).read_text(encoding="utf-8")
        body = t.split("<body>", 1)[1]
        page = re.sub(r'<article class="nt">.*?</article>', "", body.split("<footer")[0], flags=re.S)  # a note may teach a sum (₹1000 at 10%)
        assert not re.search(r"₹\s?\d|/pay/", page), p  # free notes: no price, no pay button
        assert t.count("<h1") == 1 and 'rel="canonical"' in t and "application/ld+json" in t, p


def test_hostile_note_text_is_escaped(monkeypatch):
    monkeypatch.setattr(N, "notes", lambda kit: [{"topic": "<b>x</b>", "en": "<script>alert(1)</script>", "te": ""}])
    _, _, body, _ = N.exam_page("ssc-cgl", "https://kalpalabs.dpdns.org/kits")
    assert "<script>alert" not in body and "&lt;script&gt;" in body


def test_dist_is_fresh_and_the_site_copy_matches(tmp_path):
    out, pages = N.build(tmp_path)
    for p in pages:
        fresh = (out / p).read_bytes()
        assert (N.S.DIST / p).read_bytes() == fresh, f"{p}: run python3 03-kits/shop/build_notes.py"
        assert (ROOT / "00-hq" / "site" / "kits" / p).read_bytes() == fresh, f"{p}: copy dist/{p} to 00-hq/site/kits/{p}"
