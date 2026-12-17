"""GATE 2027 CS: the kit's topics, pattern and dates are the official ones, nothing more and nothing less.

Source: research/official/gate-2027-cs-official-2027.txt (IIT Madras, gate2027.iitm.ac.in, downloaded 5 Dec 2026):
the CS and GA syllabus PDFs, the Information Brochure (revised 17 Oct 2026) and the official important-dates page.
The PDFs' sha256 are in that file's header.
"""
import datetime as dt
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/gate-2027-cs-official-2027.txt").read_text(encoding="utf-8")
YAML = yaml.safe_load((ROOT / "engine/exams/gate-2027-cs.yaml").read_text(encoding="utf-8"))
FLAT = " ".join(OFFICIAL.split())
SITE = "https://gate2027.iitm.ac.in"
SKIP = {"and"}                                             # "hardwired and microprogrammed" is two topics in the kit
CS_SECTIONS = ["Engineering Mathematics", "Digital Logic", "Computer Organization and Architecture", "Programming and Data Structures",
               "Algorithms", "Theory of Computation", "Compiler Design", "Operating System", "Databases", "Computer Networks"]
# In the kit before 5 Dec 2026 (copied from a coaching summary) but NOT in the official 2027 syllabus.
NOT_IN_SYLLABUS = ["data-path", "flooding", "udp", "framing", "bridging", "machine instructions", "(2027", "only these two"]
# In the official 2027 syllabus but missing from the kit before 5 Dec 2026.
WAS_MISSING = ["karnaugh map", "tabular method", "memory interfacing", "principles of layering", "performance metrics",
               "network address translation", "socket api", "narrative sequencing", "data interpretation", "paper folding"]


def _words(s):
    return {w for w in re.sub(r"[^a-z0-9]+", " ", s.lower()).split() if w not in SKIP}


def _part(n):
    marks = [m.start() for m in re.finditer(r"^===== ", OFFICIAL, re.M)] + [len(OFFICIAL)]
    i = OFFICIAL.index(f"===== ({n}) "); j = min(m for m in marks if m > i)
    return OFFICIAL[OFFICIAL.index("\n", i):j]


def _sections(part):
    """{section name: its text} for one syllabus PDF; the page header line is dropped."""
    text = "\n".join(l for l in _part(part).splitlines() if "IIT Madras | Organizing Institute" not in l)
    bits = re.split(r"^Section \d+:\s*(.+?)\s*$", text, flags=re.M)
    return {bits[k].strip(): bits[k + 1] for k in range(1, len(bits), 2)}


def _topics(subject):
    return [t["en"] for s in YAML["subjects"] if s["name"] == subject for t in s["topics"]]


def test_official_text_is_the_gate_2027_cs_material():
    assert "Revised version, Date: 17th October 2026" in FLAT and "GATE2027-IB.pdf" in FLAT and "CS_GATE2027_Syllabus.pdf" in FLAT
    assert len(re.findall(r"PDF sha256: [0-9a-f]{64}", OFFICIAL)) == 3
    assert "CS Computer Science and Information Technology" in FLAT and "GA General Aptitude" in FLAT
    assert list(_sections(2)) == CS_SECTIONS
    assert list(_sections(3)) == ["Verbal Aptitude", "Quantitative Aptitude", "Analytical Aptitude", "Spatial Aptitude"]


def test_subjects_are_the_official_sections():
    assert [s["name"] for s in YAML["subjects"]] == CS_SECTIONS + ["General Aptitude"]


def test_every_official_word_is_in_the_kit_and_nothing_else():
    # per section: the words of the official text == the words of the kit's topics for that subject
    for name, text in _sections(2).items():
        official, kit = _words(text), _words(" ".join(_topics(name)))
        assert official == kit, (name, "missing from kit:", sorted(official - kit), "not official:", sorted(kit - official))
    ga = _sections(3)
    official = _words(" ".join(f"{name} {text}" for name, text in ga.items()))
    kit = _words(" ".join(_topics("General Aptitude")))
    assert official == kit, ("General Aptitude", sorted(official - kit), sorted(kit - official))
    for name, text in ga.items():                         # each GA topic sits under its own official section
        mine = [t for t in _topics("General Aptitude") if t.lower().startswith(name.lower() + ":")]
        assert mine and _words(" ".join(mine)) == _words(f"{name} {text}"), name


def test_old_coaching_items_are_gone_and_missing_official_items_are_in():
    topics = [t["en"].lower() for s in YAML["subjects"] for t in s["topics"]]
    assert not [(w, t) for w in NOT_IN_SYLLABUS for t in topics if w in t]
    assert not [w for w in WAS_MISSING if not any(w in t for t in topics)]
    networks = " ".join(_topics("Computer Networks")).lower()
    assert "shortest path" not in networks                # 2027 lists only distance vector and link state routing
    assert 60 <= len(topics) == len(set(topics)) <= 120


def test_pattern_and_marks_match_the_brochure():
    test, marking = YAML["stages"][0]["name"], YAML["stages"][1]["name"]
    assert "Mode of examination Computer Based Test (CBT)" in FLAT and "Language of examination English" in FLAT and "Duration 3 hours*" in FLAT
    assert "10 (General Aptitude) + 55 (Subject) = 65 Questions" in FLAT
    for claim in ("General Aptitude: 15 marks", "Engineering Mathematics$: 13 marks", "Subject Questions: 72 marks", "Total: 100 marks"):
        assert claim in FLAT, claim
    assert "AE, AG, BM, BT, CE, CH, CS, EC, EE," in FLAT                      # CS is in the 15 + 13 + 72 group
    for said in ("Computer Based Test (CBT)", "English", "3 hours", "65 questions", "100 marks", "10 questions for 15 marks",
                 "55 questions for 85 marks", "Engineering Mathematics 13 marks", "72 marks"):
        assert said in test, said
    assert sorted(int(n) for n in re.findall(r"\d+", test)) == [3, 10, 13, 15, 55, 65, 72, 85, 100]   # no other number is claimed


def test_negative_marking_is_exactly_what_the_brochure_says():
    marking = YAML["stages"][1]["name"]
    assert "For a 1-mark MCQ, 1/3 of a mark will be deducted for a wrong answer" in FLAT and "2/3 of a mark will be deducted" in FLAT
    assert "There is NO negative marking for a wrong answer in MSQ" in FLAT and "There is NO negative marking for a wrong answer in NAT questions" in FLAT
    assert "Questions carry either 1 mark or 2 marks each" in FLAT and "There is no partial marking for any question." in FLAT
    assert "1/3 mark (1-mark question)" in marking and "2/3 mark (2-mark question)" in marking
    assert "No negative marking for MSQ and NAT" in marking and "No partial marks" in marking
    everything = " ".join(s["name"] for s in YAML["stages"])
    assert not re.search(r"0\.25|1/4|0\.33|0\.66", everything)
    assert "THREE years from the date of announcement of results" in FLAT and "three years" in YAML["stages"][2]["name"]


def test_no_marks_per_subject_that_the_brochure_does_not_give():
    # the brochure splits marks only into GA 15, Engineering Mathematics 13 and the rest 72: no per-subject weights
    assert not any("weight_marks" in s or "marks" in s for s in YAML["subjects"])


def test_dates_are_the_official_ones():
    confirmed = {k["event"].split(" (")[0]: [] for k in YAML["key_dates"] if k["status"] == "CONFIRMED"}
    for k in YAML["key_dates"]:
        assert (k["source"] or "").startswith(SITE), k["event"]
        if k["status"] == "CONFIRMED":
            d = k["date"] if isinstance(k["date"], dt.date) else dt.date.fromisoformat(k["date"])
            confirmed[k["event"].split(" (")[0]].append(d)
            brochure = f"{d:%B %d, %Y}"                                        # February 06, 2027
            page = re.compile(rf"\b{d.day} (st|nd|rd|th) {d:%B %Y}")            # 6 th February 2027
            assert brochure in FLAT and page.search(_part(4)), (k["event"], brochure)
    assert confirmed == {"City allotment notification": [dt.date(2027, 1, 4)], "Result": [dt.date(2027, 3, 19)],
                         "Exam day": [dt.date(2027, 2, d) for d in (6, 7)]}   # CS papers only: official tentative schedule, 14 Dec 2026
    admit = [k for k in YAML["key_dates"] if "admit card" in k["event"].lower() and "exam day" not in k["event"].lower()]
    assert len(admit) == 1 and admit[0]["status"] == "NOT_ANNOUNCED" and admit[0]["date"] is None
    assert "Admit Cards download To be Announced (TBA)" in FLAT and re.search(r"Admit Card download\s+TBA", _part(4))
    assert "Forenoon: 9:30 AM to 12:30 PM" in FLAT and "Afternoon: 2:30 PM to 5:30 PM" in FLAT
    assert str(YAML["checked_on"]) == "2026-12-10" and YAML["official_site"] == SITE


def test_exam_guide_says_only_what_the_brochure_and_the_2026_cut_off_page_say():
    """Guide added 5 Dec 2026. Pattern lines from the brochure text above; last exam's numbers from gate2026.iitg.ac.in/cut-off.html
    (CS row read 5 Dec 2026: 259922 registered, 211020 appeared, cut-off 30 / 27 / 20; same marks in three other sources)."""
    g = YAML["guide"]; lines = [it["en"] for sec in g["sections"] for it in sec["items"]]; text = " ".join(lines)
    assert str(g["checked"]) == "2026-12-05" and len(g["sections"]) == 5 and len(lines) == 19 and all(len(x) <= 400 for x in lines)
    for said, official in (("3 hours, 65 questions, 100 marks", "10 (General Aptitude) + 55 (Subject) = 65 Questions"),
                           ("5 of 1 mark and 5 of 2 marks", "5 questions carrying 1 mark each and 5 questions carrying 2 marks each"),
                           ("13 of those marks are Engineering Mathematics", "out of which Engineering Mathematics will carry 13 marks"),
                           ("loses 1/3 mark on a 1-mark question and 2/3 mark on a 2-mark question", "For a 1-mark MCQ, 1/3 will be deducted"),
                           ("valid for three years", "will remain valid for THREE years"),
                           ("round off only at the end", "only at the end of the calculation"),
                           ("keyboard is switched off", "keyboard of the computer will be disabled"),
                           ("only one pad at a time", "can possess only one scribble pad"),
                           ("6, 7, 13, 14, 20 and 21 February 2027", "February 6, 7, 13, 14, 20 & 21, 2027")):
        assert said in text and official in FLAT, (said, official)
    assert 25 + 30 == 55 and 25 * 1 + 30 * 2 == 85                                              # the "works out to" line is this sum
    assert "2,59,922" in text and "2,11,020" in text and "30 for General, 27 for OBC-NCL and EWS, 20 for SC, ST and PwD" in text
    assert not re.search(r"guarantee[sd]? (?:a |you)|sure shot|crack", text, re.I) and "does not guarantee" in text
    links = [m["url"] for kind in YAML["resources"].values() for m in kind]
    assert len(links) == 8 and all(u.startswith(("https://gate2027.iitm.ac.in", "https://gate2027ib.iitm.ac.in", "https://nptel.ac.in")) for u in links)


def test_memory_notes_one_for_every_topic():
    """A 'how to remember it' note for each of the 71 official lines (5 Dec 2026): same lines, same order, short, English."""
    import json
    doc = json.loads((ROOT / "exam-kits/memory/gate-2027-cs.json").read_text(encoding="utf-8"))
    names = [t["en"] for s in YAML["subjects"] for t in s["topics"]]
    assert [n["topic"] for n in doc["notes"]] == names and len(names) == 71
    assert doc["review"]["open"]                                                                # what is still not done stays written in the file
    for n in doc["notes"]:
        assert 120 <= len(n["en"]) <= 400 and n["te"] == "", (n["topic"], len(n["en"]))        # the app cuts a note at 400 characters
        assert not re.search(r"guarantee|sure shot|[\u3040-\u30ff\u4e00-\u9fff]", n["en"], re.I), n["topic"]

