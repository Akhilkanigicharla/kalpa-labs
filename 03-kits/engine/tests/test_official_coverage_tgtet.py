"""TG TET: the kit's topics are the official TGTET-January-2027 syllabus, word for word, and nothing else.

Source: research/official/tg-tet-official-2026.txt (Information Bulletin paragraphs 5, 8, 9 + the Paper I and Paper II
syllabus PDFs, Telugu medium, of notification Rc.No. 555/TGTET-January-2027/2026 dt 13.11.2026; downloaded 5 Dec 2026 from
tgtet.aptonline.in; the PDFs' sha256 are in that file's header).
English parts: every word of each official section is in that kit section, and every kit word is in the official section.
Language I (Telugu) is printed in Telugu and pdftotext breaks the script, so its English topics are pinned here item by item.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/tg-tet-official-2026.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/tg-tet.json").read_text(encoding="utf-8"))
HEAD, SCHEME, P1_DOC, P2_DOC = re.split(r"(?m)^===== DOCUMENT \d: .*=====$", OFFICIAL)
P1, P2 = SHEET["papers"]
FOOT = re.compile(r"(?m)^\s*Paper II?, TGTET-January-2027\s*$|^\s*\d\s*$")           # page footers and page numbers

# The syllabus PDF's spelling slips, and the standard spelling the kit uses instead.
SPELLING = [("Child hood", "Childhood"), ("Factors effecting", "Factors affecting"), ("Marshal Arts", "Martial Arts"), ("a cuboids", "a cuboid"),
            ("Fermat’s Principal", "Fermat’s Principle"), ("auditable range", "audible range"), ("Dobenier", "Dobereiner"),
            ("Newlands law of octave", "Newlands law of octaves"), ("Mendaliev", "Mendeleev"), ("Skelton system", "Skeletal system"),
            ("Mouryas", "Mauryas"), ("Rastrakutas", "Rashtrakutas"), ("Kushants", "Kushans"), ("Moghals", "Mughals"), ("Facism", "Fascism"),
            ("gentle men's agreement", "Gentlemen's Agreement"), ("meria paibi", "Meira Paibi"), ("Buddism", "Buddhism"),
            ("Christionity", "Christianity"), ("culpture and Buildings", "Sculpture and Buildings"), ("Percapita", "Per capita"),
            ("as on integrating", "as an integrating")]

# kit section -> the headings that fence its text in the official syllabus (found in this order; the text is between the last two)
C24, P06 = "CONTENT (Marks: 24)", "PEDAGOGY (Marks: 06)"
ENG, MAT1, EVS = "III. LANGUAGE - II (ENGLISH) (Marks: 30)", "IV. MATHEMATICS (Marks: 30)", "V. ENVIRONMENTAL STUDIES (Marks: 30)"
MAT2, SCI, SOC = "IVa. MATHEMATICS & SCIENCE (Marks: 60)", "IV(a). SCIENCE", "IVb. SOCIAL STUDIES (Marks : 60)"
FENCES_P1 = {
    "Child Development and Pedagogy": ("I. CHILD DEVELOPMENT AND PEDAGOGY (Marks: 30)", "II. LANGUAGE"),
    "Language II (English): Content": (ENG, C24, P06),
    "Language II (English): Pedagogy": (ENG, P06, MAT1),
    "Mathematics: Content": (MAT1, C24, P06),
    "Mathematics: Pedagogy": (MAT1, P06, EVS),
    "Environmental Studies: Content": (EVS, C24, P06),
    "Environmental Studies: Pedagogy": (EVS, P06, None),
}
FENCES_P2 = {
    "Child Development and Pedagogy": ("I. CHILD DEVELOPMENT AND PEDAGOGY (Marks: 30)", "II. LANGUAGE"),
    "Language II (English): Content": (ENG, C24, P06),
    "Language II (English): Pedagogy": (ENG, P06, MAT2),
    "Part IV option (a) Mathematics: Content": (MAT2, C24, P06),
    "Part IV option (a) Mathematics: Pedagogy": (MAT2, P06, SCI),
    "Part IV option (a) Science: Content": (SCI, C24, P06),
    "Part IV option (a) Science: Pedagogy": (SCI, P06, SOC),
    "Part IV option (b) Social Studies: Content": (SOC, "CONTENT (Marks 48)", "PEDAGOGY (Marks: 12)"),
    "Part IV option (b) Social Studies: Pedagogy": (SOC, "PEDAGOGY (Marks: 12)", None),
}
# official items per section, and how many extra topics came from cutting a very long unit at its own full stops / semicolons
ITEMS_P1 = {"Child Development and Pedagogy": (32, 0), "Language II (English): Content": (16, 0), "Language II (English): Pedagogy": (10, 0),
            "Mathematics: Content": (7, 3), "Mathematics: Pedagogy": (11, 0), "Environmental Studies: Content": (15, 0),
            "Environmental Studies: Pedagogy": (6, 0)}
ITEMS_P2 = {"Child Development and Pedagogy": (32, 0), "Language II (English): Content": (20, 0), "Language II (English): Pedagogy": (10, 0),
            "Part IV option (a) Mathematics: Content": (8, 3), "Part IV option (a) Mathematics: Pedagogy": (11, 0),
            "Part IV option (a) Science: Content": (17, 8), "Part IV option (a) Science: Pedagogy": (10, 0),
            "Part IV option (b) Social Studies: Content": (50, 0), "Part IV option (b) Social Studies: Pedagogy": (10, 0)}

# Language I (Telugu): one kit topic per official item, each with the words that item must carry (read from the PDF pages)
TELUGU_CONTENT = [["reading comprehension", "poetry", "prose"],
                  ["telangana literature and culture", "ancient", "modern", "2015", "poets and writers", "literary forms", "satakams",
                   "arts and artists", "celebrations", "games/songs"],
                  ["vocabulary", "proverbs", "idioms", "riddles", "telangana vocabulary", "meanings", "nanarthalu", "synonyms",
                   "vyutpattyarthalu", "prakruti-vikrutulu"],
                  ["language elements", "dvitva", "samyukta", "samslesha", "sentences", "varga yukkulu", "parushalu", "saralalu",
                   "parts of speech", "genders", "numbers", "tenses", "vibhaktulu", "avyayalu", "punctuation", "sandhis", "samasalu",
                   "verbs (finite, non-finite)", "exclamatory", "imperative", "interrogative", "doubt", "permission", "prohibitive",
                   "direct and indirect", "kartari, karmani", "chandassu", "alankaralu", "artha viparinamam"]]
TELUGU_PEDAGOGY = {
    "I": [["mother tongue", "aims"], ["concepts", "nature", "classroom application"], ["language skills", "competencies", "classroom application"],
          ["teaching methods"], ["planning", "use of resources", "co-curricular"], ["teaching-learning aids"],
          ["continuous comprehensive evaluation", "formative", "summative"]],
    "II": [["mother tongue", "aims"], ["concepts", "nature", "classroom application"], ["language skills", "competencies", "classroom application"],
           ["planning", "textbooks"], ["literary forms", "teaching methods", "modern trends", "teaching skills"], ["teaching-learning material"],
           ["continuous comprehensive evaluation", "formative", "summative"]]}
TELUGU_INTACT = ["పఠనావగాహన (పద్యం, గద్యం)", "తెలంగాణ సాహిత్యం", "జాతీయాలు", "సమాసాలు", "ప్రకృతి వికృతులు", "కళలు, కళాకారులు", "బోధనా పద్ధతులు"]


def _flat(s):
    return " ".join(s.split())


def _part(doc, fences):
    pos = 0
    for mark in fences[:-1]:
        pos = doc.index("\n", doc.index(mark, pos))
    return FOOT.sub(" ", doc[pos:doc.index(fences[-1], pos) if fences[-1] else len(doc)])


def _words(s, official=False):
    if official:
        s = re.sub(r"(?m)^\s*(?:I|II|III|IV|V|VI)\.\s", " ", s)        # theme numbers in Social Studies
        s = _flat(s)
        for wrong, right in SPELLING:
            s = s.replace(wrong, right)
    s = re.sub(r"\b(\d+)[o°]", r"\1", s)                                # 30o in the PDF text = 30°
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 1 and not re.fullmatch(r"\d{1,2}", w)}


def _count_items(name, text):
    if name == "Child Development and Pedagogy":                        # dash items; one dash line ending in a comma runs on
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        dashes = [i for i, l in enumerate(lines) if l.startswith("-")]
        run_on = sum(1 for i in dashes if i and lines[i - 1].endswith(","))
        return len(dashes) - run_on + text.count("Longitudinal - Developmental tasks")
    if name == "Language II (English): Content":                        # 1. 2. 3. or (1) (2) (3) inside running lines
        t, k, pos = _flat(text), 1, 0
        while True:
            m = re.compile(rf"(?<![\w(]){k}\.|\({k}\)").search(t, pos)
            if not m:
                return k - 1
            k, pos = k + 1, m.end()
    total = 0
    for theme in re.split(r"(?m)^\s*(?:I|II|III|IV|V|VI)\.\s+[A-Z –-]+$", text):   # numbering restarts under each Social theme
        k = 1
        for line in theme.splitlines():
            if re.match(rf"^\s*{k}\.\s*\S", line):
                k += 1
        total += k - 1
    return total


def _sections(paper, fences):
    return [(s, _part(P1_DOC if paper is P1 else P2_DOC, fences[s["name"]])) for s in paper["sections"] if s["name"] in fences]


def test_official_text_is_the_january_2027_bulletin_and_syllabus():
    flat = _flat(OFFICIAL)
    assert "Rc.No. 555/TGTET-January-2027/2026, Dt.13.11.2026" in HEAD and HEAD.count("PDF sha256: ") == 4
    assert "8. STRUCTURE AND CONTENT OF TGTET:" in _flat(SCHEME) and "9. MEDIUM OF QUESTION PAPER:" in _flat(SCHEME)
    assert "TGTET-January-2027 PAPER I – SYLLABUS" in _flat(P1_DOC) and "TGTET-January-2027 PAPER II – SYLLABUS" in _flat(P2_DOC)
    assert "II. LANGUAGE - I - Telugu (Marks: 30)" in P1_DOC and "II. LANGUAGE - I Telugu (Marks : 30)" in P2_DOC
    assert flat.count("Paper I, TGTET-January-2027") == 5 and flat.count("Paper II, TGTET-January-2027") == 8      # every page is there


def test_every_official_word_is_in_the_kit_section_and_nothing_else_is():
    seen = 0
    for paper, fences in ((P1, FENCES_P1), (P2, FENCES_P2)):
        for sec, text in _sections(paper, fences):
            official, kit = _words(text, official=True), _words(" ".join(sec["topics"]))
            assert not official - kit, (paper["name"], sec["name"], "official words missing from the kit", sorted(official - kit))
            assert not kit - official, (paper["name"], sec["name"], "kit words not in the official syllabus", sorted(kit - official))
            seen += 1
    assert seen == 16 and seen + 3 == len(P1["sections"]) + len(P2["sections"])        # the 3 others are Language I (Telugu), pinned below


def test_one_topic_per_official_item():
    for paper, fences, items in ((P1, FENCES_P1, ITEMS_P1), (P2, FENCES_P2, ITEMS_P2)):
        for sec, text in _sections(paper, fences):
            n, extra = items[sec["name"]]
            assert _count_items(sec["name"], text) == n, (paper["name"], sec["name"], _count_items(sec["name"], text))
            assert len(sec["topics"]) == n + extra, (paper["name"], sec["name"], len(sec["topics"]))
    topics = [(p["name"], s["name"], t) for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]
    assert len(topics) == len(set(topics)) == 301 and all(t.strip() == t and t for _, _, t in topics)


def test_telugu_language_one_matches_the_official_items():
    for doc, roman in ((P1_DOC, "I"), (P2_DOC, "II")):
        block = FOOT.sub(" ", doc[doc.index("ఎ) విషయం"):doc.index("III. LANGUAGE")])
        content, pedagogy = block.split("బి) బోధనా పద్ధతులు")
        assert len(re.findall(r"(?m)^\s*[1-9]\.\s", content)) == 4 and len(re.findall(r"(?m)^\s*[1-9]\.\s", pedagogy)) == 7
        assert all(w in block for w in TELUGU_INTACT)
    one = {s["name"]: s["topics"] for s in P1["sections"]}
    two = {s["name"]: s["topics"] for s in P2["sections"]}["Language I (Telugu)"]
    assert two[:4] == one["Language I (Telugu): Content"] and all(t.startswith("Pedagogy: ") for t in two[4:])
    for topics, want in ((one["Language I (Telugu): Content"], TELUGU_CONTENT), (one["Language I (Telugu): Pedagogy"], TELUGU_PEDAGOGY["I"]),
                         (two[4:], TELUGU_PEDAGOGY["II"])):
        assert len(topics) == len(want)
        for topic, terms in zip(topics, want):
            assert all(term in topic.lower() for term in terms), (topic, [t for t in terms if t not in topic.lower()])


def test_papers_and_marks_match_the_scheme():
    scheme = _flat(SCHEME)
    for row in ("Pedagogy 30 MCQs 30 Marks", "ii Language I 30 MCQs 30 Marks", "iii Language II (English) 30 MCQs 30 Marks",
                "iv Mathematics 30 MCQs 30 Marks", "V Environmental Studies 30 MCQs 30 Marks", "Total 150 MCQs 150 Marks",
                "i Child Development & Pedagogy 30 MCQs 30 marks", "ii Language I 30 MCQs 30 marks", "iii Language II (English) 30 MCQs 30 marks",
                "60 MCQs 60 marks", "Total 150 MCQs 150 Marks", "each carrying one mark",
                "In Mathematics 24 MCQs will be on Content and 6 MCQs on Pedagogy",
                "in Environmental Studies 24 MCQs will be on content and 6 MCQs on Pedagogy",
                "In 30 MCQs under Language I & II, each shall include 6 questions on Pedagogy of a Language",
                "(i) Mathematics - 30 MCQs (Content 24; Pedagogy 06)", "(ii) Science - 30 MCQs (Content 24; Pedagogy 06)",
                "Out of 60 marks, 48 will be on content and the remaining 12 on Pedagogy"):
        assert row in scheme, row
    assert [p["name"] for p in SHEET["papers"]] == ["Paper I (Classes I to V)", "Paper II (Classes VI to VIII)"]
    assert [(s["name"], s["marks"]) for s in P1["sections"]] == [
        ("Child Development and Pedagogy", 30), ("Language I (Telugu): Content", 24), ("Language I (Telugu): Pedagogy", 6),
        ("Language II (English): Content", 24), ("Language II (English): Pedagogy", 6), ("Mathematics: Content", 24),
        ("Mathematics: Pedagogy", 6), ("Environmental Studies: Content", 24), ("Environmental Studies: Pedagogy", 6)]
    assert sum(s["marks"] for s in P1["sections"]) == 150
    common = [s for s in P2["sections"] if "option" not in s["name"]]
    opt_a = [s for s in P2["sections"] if "option (a)" in s["name"]]
    opt_b = [s for s in P2["sections"] if "option (b)" in s["name"]]
    assert [(s["name"], s["marks"]) for s in common] == [("Child Development and Pedagogy", 30), ("Language I (Telugu)", 30),
                                                         ("Language II (English): Content", 24), ("Language II (English): Pedagogy", 6)]
    assert [s["marks"] for s in opt_a] == [24, 6, 24, 6] and [s["marks"] for s in opt_b] == [48, 12]
    assert len(common) + len(opt_a) + len(opt_b) == len(P2["sections"])
    assert sum(s["marks"] for s in common + opt_a) == 150 and sum(s["marks"] for s in common + opt_b) == 150      # choose (a) or (b)
    assert all(s["questions"] == s["marks"] for p in SHEET["papers"] for s in p["sections"])                    # one mark per question


def test_pattern_says_only_what_the_bulletin_says():
    pattern, scheme = SHEET["pattern"], _flat(SCHEME)
    claims = {"Computer-based test": "conducted Online as Computer Based Test (CBT)",
              "150 multiple-choice questions": "No. of Multiple-Choice Questions (MCQs) – 150",
              "one mark each": "each carrying one mark",
              "2 hours 30 minutes": "Duration of Examination: 2 hours and 30 minutes",
              "no negative marking": "There will be no negative marking.",
              "classes I to V": "topics of Classes I to V",
              "classes VI to VIII": "topics of Classes VI to VIII",
              "(a) Mathematics and Science": "a) For Mathematics and Science teachers: Mathematics and Science.",
              "(b) Social Studies": "b) For Social Studies Teacher: Social",
              "60-mark": "60 MCQs 60 marks"}
    for said, official in claims.items():
        assert said in pattern and official in scheme, (said, official)
    assert set(re.findall(r"\d+", pattern)) <= {"150", "2", "30", "60", "2027"}
    assert not re.search(r"0\.25|1/4|per wrong|deduct|OMR|offline|pen and paper|pass|cut[- ]?off|%|qualif", pattern, re.I)
    assert "Telugu" in pattern and len(pattern) <= 500 and pattern.count(". ") <= 1                              # one or two sentences


def test_sources_are_the_official_site_only():
    assert SHEET["checked"] == "2026-12-05" and SHEET["sources"][0] == SHEET["official_url"] == "https://schooledu.telangana.gov.in"
    assert len(SHEET["sources"]) >= 3 and all(u.startswith("https://tgtet.aptonline.in/") for u in SHEET["sources"][1:])
    assert "name https://schooledu.telangana.gov.in as the website" in HEAD and "Downloaded 2026-12-05 from tgtet.aptonline.in" in HEAD
    for url in SHEET["sources"][3:]:
        assert url in HEAD, url
