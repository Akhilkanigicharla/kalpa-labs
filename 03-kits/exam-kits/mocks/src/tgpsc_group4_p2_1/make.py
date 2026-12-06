"""Builds the TGPSC Group 4 Paper II practice paper (150 questions) and checks every answer while it builds.

  python3 make.py            # writes ../../tgpsc-group-4-paper2-1.json
  python3 make.py --check    # rebuilds in memory and fails if the JSON on disk differs
"""
import json, pathlib, random, re, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from qlib import QS
import s1, s2, s3, s4, s5                       # noqa: E402,F401  (each file adds 30 questions)
OUT = HERE.parent.parent / "tgpsc-group-4-paper2-1.json"
UNIT_TE = [(" days", " రోజులు"), (" hours", " గంటలు"), (" seconds", " సెకన్లు"), (" km/h", " కి.మీ./గం."), (" m/s", " మీ./సె.")]
SECTIONS = [("1) Mental Ability. (Verbal and non-verbal)", "1) మానసిక సామర్థ్యం. (శాబ్దిక, అశాబ్దిక)"), ("2) Logical Reasoning.", "2) తార్కిక వివేచన."),   # TGPSC's own words (6 Dec 2026)
            ("3) Comprehension.", "3) అవగాహన (కాంప్రహెన్షన్)."), ("4) Re-arrangement of sentences with a view to improving analysis of a passage.", "4) ఒక పేరాను బాగా విశ్లేషించేలా వాక్యాల పునర్వ్యవస్థీకరణ."),
            ("5) Numerical and Arithmetical abilities.", "5) సంఖ్యా, అంకగణిత సామర్థ్యాలు.")]

def build():
    assert len(QS) == 150 and [sum(1 for q in QS if q["s"] == s) for s in range(5)] == [30] * 5
    rnd = random.Random(19022)                   # fixed seed: the same paper every build
    out, spots = [], ([0, 1, 2, 3] * 38)[:150]
    rnd.shuffle(spots)                           # the right answer sits under A, B, C and D about equally often
    for n, q in enumerate(QS, 1):
        o = [list(x) for x in q["o"]]
        if q["s"] == 4:
            for x in o:
                for a, b in UNIT_TE: x[1] = x[1].replace(a, b)
        rest = [1, 2, 3]; rnd.shuffle(rest); idx = rest[:]; idx.insert(spots[n - 1], 0)
        row = {"n": n, "s": q["s"], "q": q["q"], "o": [{"en": o[i][0], "te": o[i][1]} for i in idx], "a": idx.index(0), "e": q["e"]}
        if q.get("p") is not None: row["p"] = q["p"]
        if q.get("l"): row["l"] = q["l"]
        out.append(row)
    hits = [sum(1 for r in out if r["a"] == k) for k in range(4)]
    assert min(hits) >= 37, hits                 # the right answer is spread over A, B, C, D
    for r in out:
        for lang in ("en", "te"):
            txt = r["q"][lang] + " " + " ".join(x[lang] for x in r["o"]) + " " + r["e"][lang] + " " + " ".join(r.get("l", {}).get(lang, []))
            assert txt.strip() and "  " not in r["q"][lang], r["n"]
        assert re.search(r"[ఀ-౿]", r["q"]["te"] + r["e"]["te"]), r["n"]
    return {"v": 1, "exam": "tgpsc-group-4", "id": "p2-1", "paper": 1, "minutes": 150, "checked": "2026-12-06",
            "title": {"en": "Practice paper 1: Paper II, Secretarial Abilities", "te": "అభ్యాస పత్రం 1: పేపర్ II, సెక్రటేరియల్ ఎబిలిటీస్"},
            "note": {"en": "Made by Kalpa Labs to the official pattern (150 questions, 150 minutes). Not a TGPSC paper. The split of questions between the five topics is ours. No picture questions in this paper.",
                     "te": "అధికారిక విధానం ప్రకారం (150 ప్రశ్నలు, 150 నిమిషాలు) కల్ప ల్యాబ్స్ తయారుచేసింది. ఇది TGPSC పత్రం కాదు. ఐదు అంశాల మధ్య ప్రశ్నల విభజన మాది. ఈ పత్రంలో బొమ్మల ప్రశ్నలు లేవు."},
            "sections": [{"en": a, "te": b} for a, b in SECTIONS], "passages": s3.PASS, "questions": out}

if __name__ == "__main__":
    doc = json.dumps(build(), ensure_ascii=False, indent=1) + "\n"
    if "--check" in sys.argv:
        sys.exit(0 if OUT.read_text(encoding="utf-8") == doc else "practice paper JSON is out of date: run make.py")
    OUT.write_text(doc, encoding="utf-8"); print("wrote", OUT.name, len(doc))
