"""TS DSC SGT memory notes (A418, 11 Dec 2026): one EN + TE note per official 'Perspectives in Education' line, in syllabus order."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
KIT = json.loads((ROOT / "exam-kits/exams/ts-dsc-sgt.json").read_text(encoding="utf-8"))
DOC = json.loads((ROOT / "exam-kits/memory/ts-dsc-sgt.json").read_text(encoding="utf-8"))
PERSP = KIT["papers"][0]["sections"][1]


def test_notes_sit_only_on_real_official_lines():
    lines = {t for s in KIT["papers"][0]["sections"] for t in s["topics"]}
    assert DOC["exam"] == "ts-dsc-sgt" and DOC["review"]["source"] and DOC["review"]["open"]
    assert all(n["topic"] in lines for n in DOC["notes"])


def test_memory_notes_for_perspectives_lines_1_to_11():
    assert PERSP["name"] == "Part II: Perspectives in Education" and len(PERSP["topics"]) == 31
    assert [n["topic"] for n in DOC["notes"][:11]] == PERSP["topics"][:11]
    for n in DOC["notes"][:11]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][:11])
    for fact in ("Charter Act 1813", "Macaulay's Minute 1835", "Wood's Despatch 1854", "Hunter Commission 1882",
                 "Kothari Commission 1964-66", "NEP 2020 (5+3+3+4", "John Adams", "John Dewey", "Rishi Valley School (1926)",
                 "Bal Mandir (1920)", "RTE Section 17", "RTE Section 28", "RTE Section 21", "Article 21A",
                 "Theodore Schultz 1961", "Beti Bachao Beti Padhao (2015)", "cause and an effect"):
        assert fact in text, fact
    assert "Part II lines 1-11 done 11 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_child_development_lines_12_to_16():
    assert [n["topic"] for n in DOC["notes"][11:16]] == PERSP["topics"][11:16]
    for n in DOC["notes"][11:16]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][11:16])
    for fact in ("Introspection", "Case study", "cephalocaudal", "proximodistal", "concrete operational 7-11",
                 "identity vs role confusion", "Language Acquisition Device", "6 stages", "divergent",
                 "Thorndike", "Pavlov", "Skinner", "insight", "Bandura", "zone of proximal development"):
        assert fact in text, fact
    assert "Sir John Adams" in DOC["notes"][2]["en"]
    assert "lines 12-16 done 11 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_professional_development_lines_17_to_22():
    assert [n["topic"] for n in DOC["notes"][16:22]] == PERSP["topics"][16:22]
    for n in DOC["notes"][16:22]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][16:22])
    for fact in ("RTE Section 23", "NISHTHA (from 21 August 2019)", "50 hours of CPD", "Action research", "cascade model",
                 "reflective practitioner", "5+3+3+4", "RTE Section 24", "statutory 17 August 1995, NCTE Act 1993",
                 "RCI Act 1992", "DIET (NPE 1986)"):
        assert fact in text, fact
    assert "lines 17-22 done 11 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_contemporary_concerns_lines_23_to_31_finish_part_ii():
    assert [n["topic"] for n in DOC["notes"][22:31]] == PERSP["topics"][22:31]
    for n in DOC["notes"][22:31]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][22:31])
    for fact in ("Brundtland Report 1987", "Census 2011", "10-19 years", "10 core life skills", "21 disabilities",
                 "RTE Section 12(1)(c), 25%", "Kothari Commission", "8 limbs", "11 December 2014", "DIKSHA (5 September 2017",
                 "SWAYAM (9 July 2017", "Creative Commons", "21A", "51A(k)", "UNCRC 1989", "RPwD Act 2016"):
        assert fact in text, fact
    assert len(DOC["notes"]) >= 31 and "lines 23-31 done 11 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_iii_telugu_lines_1_to_5():
    tel = KIT["papers"][0]["sections"][2]
    assert tel["name"] == "Part III: Language-I (Indian Languages): Telugu" and len(tel["topics"]) == 5
    assert [n["topic"] for n in DOC["notes"][31:36]] == tel["topics"]
    for n in DOC["notes"][31:36]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][31:36])
    for fact in ("Nannaya", "Pothana", "Manucharitra", "Kanyasulkam", "Jnanpith 1970", "Rajasekhara Charitramu",
                 "Kasi Yatra Charitra", "Kalamalla", "Gidugu", "29 August", "Telugu Akademi (1968)", "hari",
                 "5 parts of speech", "8 vibhaktulu", "dvigu"):
        assert fact in text, fact
    assert "Part III lines 1-5 done 11 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_iv_english_lines_1_to_5():
    eng = KIT["papers"][0]["sections"][3]
    assert eng["name"] == "Part IV: Language-II (English)" and len(eng["topics"]) == 19
    assert [n["topic"] for n in DOC["notes"][36:41]] == eng["topics"][:5]
    for n in DOC["notes"][36:41]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][36:41])
    for fact in ("8 parts of speech", "FANBOYS", "12 tenses", "an hour", "a university", "much (uncountable)",
                 "between (2)", "since + a point of time", "on 15 August"):
        assert fact in text, fact
    assert "Part IV English lines 1-5 done 12 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_iv_english_lines_6_to_10():
    eng = KIT["papers"][0]["sections"][3]["topics"]
    assert [n["topic"] for n in DOC["notes"][41:46]] == eng[5:10]
    for n in DOC["notes"][41:46]:
        assert 120 <= len(n["en"]) <= 420 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][41:46])
    for fact in ("be + past participle", "one step back", "as + positive + as", "unless = if not",
                 "who (people)", "Too ... to", "noun clause", "look after", "a piece of cake", "in spite of"):
        assert fact in text, fact
    assert "Part IV English lines 6-10 done 12 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_iv_english_lines_11_to_15():
    eng = KIT["papers"][0]["sections"][3]["topics"]
    assert [n["topic"] for n in DOC["notes"][46:51]] == eng[10:15]
    for n in DOC["notes"][46:51]:
        assert 120 <= len(n["en"]) <= 420 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][46:51])
    for fact in ("Skimming", "scanning", "Précis", "one-third", "Homophones", "prefix", "suffix",
                 "autobiography", "Illegible", "subject-verb agreement", "One of the"):
        assert fact in text, fact
    assert "i before e" not in text  # K376's rule has too many exceptions (rejected)
    assert "Part IV English lines 11-15 done 12 Dec 2026" in DOC["review"]["open"]
    assert "although + clause" in DOC["notes"][45]["en"] and "but although" not in DOC["notes"][45]["en"]


def test_memory_notes_for_part_iv_english_lines_16_to_19():
    eng = KIT["papers"][0]["sections"][3]["topics"]
    assert len(eng) == 19 and [n["topic"] for n in DOC["notes"][51:55]] == eng[15:19]
    for n in DOC["notes"][51:55]:
        assert 120 <= len(n["en"]) <= 420 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][51:55])
    for fact in ("Simile", "Metaphor", "Personification", "Hyperbole", "Alliteration", "isn't she?",
                 "won't you?", "shall we?", "aren't I?", "A stitch in time saves nine", "apostrophe", "its"):
        assert fact in text, fact
    assert "Part IV English lines 16-19 done 12 Dec 2026, so Part IV is complete" in DOC["review"]["open"]


def test_memory_notes_for_part_v_maths_lines_1_to_5():
    maths = KIT["papers"][0]["sections"][4]["topics"]
    assert len(maths) == 10 and [n["topic"] for n in DOC["notes"][55:60]] == maths[0:5]
    for n in DOC["notes"][55:60]:
        assert 120 <= len(n["en"]) <= 420 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][55:60])
    for fact in ("only even prime", "6 × 36 = 216 = 12 × 18", "7/20 = 0.35", "8, 15, 17", "15 workers take 4 days",
                 "8:15", "Rs 1200", "Rs 2100", "20 m/s", "together 6 days", "102² = 10404", "x = 7", "2^10 = 1024"):
        assert fact in text, fact
    assert "Part V Maths lines 1-5 done 12 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_v_maths_lines_6_to_10():
    maths = KIT["papers"][0]["sections"][4]["topics"]
    assert [n["topic"] for n in DOC["notes"][60:65]] == maths[5:10]
    for n in DOC["notes"][60:65]:
        assert 120 <= len(n["en"]) <= 420 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][60:65])
    for fact in ("divides each median 2:1", "tree of 8 m", "RHS", "co-interior angles add to 180", "rotational order 4",
                 "10 × 7 - 40 = 30", "C = 44 cm", "A = 154", "1 m³ = 1000 litres", "40 ÷ 5 = 8", "gives 6",
                 "Mode = 3 Median - 2 Mean", "90 degrees", "class mark 15", "at the median"):
        assert fact in text, fact
    assert "Part V Maths lines 6-10 done 12 Dec 2026, so Part V is complete" in DOC["review"]["open"]


def test_memory_notes_for_part_vi_science_lines_1_to_5():
    science = KIT["papers"][0]["sections"][5]
    assert science["name"] == "Part VI: Science (content)" and len(science["topics"]) == 30
    assert [n["topic"] for n in DOC["notes"][65:70]] == science["topics"][:5]
    for n in DOC["notes"][65:70]:
        assert 120 <= len(n["en"]) <= 420 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][65:70])
    for fact in ("stack 10 coins", "1 mL = 1 cm³", "78% nitrogen", "76 cm of mercury", "cholera", "rain gauge",
                 "about 25 years", "anemometer", "coke (nearly pure carbon", "dead sea organisms",
                 "ignition temperature", "kJ/kg", "CO2 for oil and electrical fires", "inner dark (unburnt wax vapour)"):
        assert fact in text, fact
    assert "Part VI Science lines 1-5 done 12 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vi_science_lines_6_to_10():
    science = KIT["papers"][0]["sections"][5]["topics"]
    assert [n["topic"] for n in DOC["notes"][70:75]] == science[5:10]
    for n in DOC["notes"][70:75]:
        assert 120 <= len(n["en"]) <= 420 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][70:75])
    for fact in ("angle of incidence = angle of reflection", "laterally inverted", "cannot travel in vacuum", "longitudinal",
                 "343 m/s in air at 20°C", "20 Hz to 20,000 Hz", "above 80 dB", "100°C = 212°F", "37°C = 98.6°F",
                 "35°C to 42°C", "like charges repel", "Mulugu, 5.3, 4 Dec 2024", "Seasons come from Earth's tilt",
                 "Moon between Sun and Earth (new moon)", "Jupiter largest"):
        assert fact in text, fact
    assert "Part VI Science lines 6-10 done 12 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vi_science_lines_11_to_15():
    science = KIT["papers"][0]["sections"][5]["topics"]
    assert [n["topic"] for n in DOC["notes"][75:80]] == science[10:15]
    for n in DOC["notes"][75:80]:
        assert 120 <= len(n["en"]) <= 420 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][75:80])
    for fact in ("oscillatory", "120 km in 3 h = 40 km/h", "72 km/h = 20 m/s", "newton (N)", "10 N and 4 N",
                 "pascal (Pa)", "static > sliding > rolling", "ball bearings", "streamlined",
                 "20 oscillations in 40 s", "86,400 s", "iron, nickel, cobalt", "Repulsion is the sure test",
                 "magnetic south pole", "Magnetic induction"):
        assert fact in text, fact
    assert "Part VI Science lines 11-15 done 12 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vi_science_lines_16_to_20():
    science = KIT["papers"][0]["sections"][5]["topics"]
    assert [n["topic"] for n in DOC["notes"][80:85]] == science[15:20]
    for n in DOC["notes"][80:85]:
        assert 120 <= len(n["en"]) <= 450 and 60 <= len(n["te"]) <= 520 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][80:85])
    for fact in ("1.5 V", "tungsten", "in parallel (house wiring)", "low melting point", "MCB", "Distilled water hardly conducts",
                 "object at negative terminal", "translucent", "Physical change makes no new substance", "sublime",
                 "blue litmus red", "China rose", "salt + water + heat", "sulphur dioxide", "wood pulp", "nylon (1931)",
                 "melt into a bead", "bakelite", "Resin code 1 is PET", "recover", "sonorous", "graphite",
                 "Metal oxides are basic", "kerosene", "Iron displaces copper"):
        assert fact in text, fact
    assert "Part VI Science lines 16-20 done 12 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vi_science_lines_21_to_25():
    science = KIT["papers"][0]["sections"][5]["topics"]
    assert [n["topic"] for n in DOC["notes"][85:90]] == science[20:25]
    for n in DOC["notes"][85:90]:
        assert 120 <= len(n["en"]) <= 450 and 60 <= len(n["te"]) <= 520 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][85:90])
    for fact in ("winnowing", "alum", "Sublimation", "Chromatography", "respiration, excretion", "roughage",
                 "iodine turns starch blue-black", "Mendel", "Whittaker", "Linnaeus", "in-situ", "Red Data Book",
                 "endemic", "water hyacinth", "Lactobacillus", "Rhizobium", "female Anopheles", "Antibiotics do not kill viruses",
                 "1665", "Robert Brown", "lack a nuclear membrane", "suicide bags", "meiosis gives 4", "epithelial"):
        assert fact in text, fact
    assert "Part VI Science lines 21-25 done 12 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vi_science_lines_26_to_30():
    science = KIT["papers"][0]["sections"][5]["topics"]
    assert len(science) == 30 and [n["topic"] for n in DOC["notes"][90:95]] == science[25:30]
    for n in DOC["notes"][90:95]:
        assert 120 <= len(n["en"]) <= 490 and 60 <= len(n["te"]) <= 560 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][90:95])
    for fact in ("Xylem", "phloem", "stomata", "pitcher plant", "Potato and ginger are stems", "pistil",
                 "Kharif", "Oviparous", "viviparous", "night blindness", "scurvy", "kwashiorkor", "Cataract",
                 "Murrah", "Operation Flood", "Abiotic", "about 10%", "pneumatophores", "methane", "Jim Corbett (1936)",
                 "Rhizobium", "Primary pollutants", "marble cancer", "Montreal Protocol 1987", "decibels",
                 "Catla (surface), Rohu (middle) and Mrigal (bottom)", "Bombyx mori", "broilers", "Ranikhet",
                 "National Egg Coordination Committee"):
        assert fact in text, fact
    assert "Part VI Science lines 26-30 done 13 Dec 2026, so Part VI is complete" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_1_to_5():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert len(social) == 49 and [n["topic"] for n in DOC["notes"][95:100]] == social[0:5]
    for n in DOC["notes"][95:100]:
        assert 120 <= len(n["en"]) <= 490 and 60 <= len(n["te"]) <= 560 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][95:100])
    for fact in ("Survey of India (1767)", "representative fraction", "legend", "Milky Way", "nebular",
                 "west to east", "23½°", "82½°E", "Mirzapur", "5 hours 30 minutes", "180°", "4 minutes",
                 "fold mountains", "Deccan", "weathering", "alluvial", "78%", "21%", "troposphere", "ozone",
                 "6.5 °C", "trade winds", "westerlies", "orographic", "Loo", "lithosphere", "hydrosphere",
                 "71%", "97%", "biosphere"):
        assert fact in text, fact
    assert "Part VII Social lines 1-5 done 13 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_6_to_10():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert [n["topic"] for n in DOC["notes"][100:105]] == social[5:10]
    for n in DOC["notes"][100:105]:
        assert 120 <= len(n["en"]) <= 560 and 60 <= len(n["te"]) <= 640 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][100:105])
    for fact in ("Tsunami", "Tornado", "epicentre", "Richter", "Bay of Bengal", "Mission Kakatiya (2015)",
                 "water table", "fluoride", "recharge", "dry deciduous", "Forest Rights Act 2006", "Amrabad",
                 "social forestry", "tendu", "Equatorial", "Sahara", "Savanna", "pampas", "Mediterranean",
                 "Taiga", "Tundra", "7 continents", "Andes", "Antarctica", "Maitri"):
        assert fact in text, fact
    assert "K401" in DOC["review"]["source"] and "12%" in DOC["review"]["source"]
    assert "Part VII Social lines 6-10 done 13 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_11_to_15():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert [n["topic"] for n in DOC["notes"][105:110]] == social[10:15]
    for n in DOC["notes"][105:110]:
        assert 120 <= len(n["en"]) <= 560 and 60 <= len(n["te"]) <= 640 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][105:110])
    for fact in ("Tropic of Cancer", "82.5 E", "1,12,077 sq km", "Godavari", "Singareni", "regur",
                 "Mohenjo-daro", "Lothal", "Rig Veda", "Later Vedic", "24th tirthankara", "Bodh Gaya",
                 "Sarnath", "Eightfold Path", "16 Mahajanapadas", "326 BC", "Arthashastra", "Kalinga",
                 "Kotilingala", "78 AD", "320 AD", "Allahabad pillar", "Fa-Hien", "606-647 AD", "Hiuen Tsang"):
        assert fact in text, fact
    assert "ecostat.telangana.gov.in" in DOC["review"]["source"]
    assert "Part VII Social lines 11-15 done 13 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_16_to_20():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert [n["topic"] for n in DOC["notes"][110:115]] == social[15:20]
    for n in DOC["notes"][110:115]:
        assert 120 <= len(n["en"]) <= 560 and 60 <= len(n["te"]) <= 640 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][110:115])
    for fact in ("Pulakeshin II", "Mahabalipuram", "Brihadeeswara", "Uttaramerur", "Kailasa temple", "Devagiri",
                 "Orugallu", "712 AD", "17 raids", "Somnath", "Tarain", "Qutub Minar", "Razia Sultana",
                 "Daulatabad", "Chishti", "Rudramadevi", "1336", "Talikota", "1347", "1518", "Charminar (1591)",
                 "1724", "Panipat (1526)", "Sher Shah", "Raigad (1674)", "Khalsa (1699)"):
        assert fact in text, fact
    assert "Charminar 1591" in DOC["review"]["source"]
    assert "Part VII Social lines 16-20 done 13 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_21_to_25():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert [n["topic"] for n in DOC["notes"][115:120]] == social[20:25]
    for n in DOC["notes"][115:120]:
        assert 120 <= len(n["en"]) <= 560 and 60 <= len(n["te"]) <= 640 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][115:120])
    for fact in ("Calicut in 1498", "Wandiwash (1760)", "Plassey (1757)", "1857", "Brahmo Samaj", "Aligarh",
                 "Wood's Despatch (1854)", "Osmania University (1918)", "Annamayya", "Proclamation (1858)",
                 "1919 (dyarchy)", "Act 1935", "Durand Line (1893)", "Permanent Settlement", "Thane (1853)",
                 "Jamshedpur (1907)", "1885 at Bombay", "1905 partition of Bengal", "Quit India 1942",
                 "3 June 1947", "Operation Polo (17 September 1948)", "Goa in 1961"):
        assert fact in text, fact
    assert "Operation Polo 17 September 1948" in DOC["review"]["source"]
    assert "Part VII Social lines 21-25 done 13 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_26_to_30():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert [n["topic"] for n in DOC["notes"][120:125]] == social[25:30]
    for n in DOC["notes"][120:125]:
        assert 120 <= len(n["en"]) <= 660 and 60 <= len(n["te"]) <= 700 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][120:125])
    for fact in ("Renaissance", "95 theses (1517)", "Copernicus", "Westphalia (1648)", "Bismarck", "Sarajevo (28 June 1914)",
                 "Versailles (1919)", "League of Nations (1920, Geneva)", "1 September 1939", "Hiroshima",
                 "United Nations (24 October 1945)", "73rd Amendment (1992)", "at most 550", "Telangana Assembly (119)",
                 "1 January 2019", "Lok Adalats", "26 January 1950", "42nd Amendment, 1976", "Articles 12-35",
                 "Article 51A", "86th Amendment, 2002", "Nagaur", "Article 324", "61st Amendment (1988)",
                 "12 October 2005", "30 days, 48 hours"):
        assert fact in text, fact
    assert "131st Amendment" in DOC["review"]["source"] and "1 January 2019" in DOC["review"]["source"]
    assert "Part VII Social lines 26-30 done 13 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_31_to_35():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert [n["topic"] for n in DOC["notes"][125:130]] == social[30:35]
    for n in DOC["notes"][125:130]:
        assert 120 <= len(n["en"]) <= 760 and 60 <= len(n["te"]) <= 760 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][125:130])
    for fact in ("Communist Manifesto 1848", "Articles 25-28", "44th Amendment (1978)", "Article 300A", "Article 24",
                 "29 April 1954", "Belgrade 1961", "London Declaration 1949", "Shimla Agreement", "8 December 1985",
                 "24 October 1945", "15 members, 5 permanent", "The Hague", "UDHR 10 December 1948", "Rio Earth Summit 1992",
                 "drives on the left", "Section 134A", "30 mg alcohol per 100 ml", "108", "112",
                 "Pochampally Ikat", "Cheriyal", "UNESCO World Heritage Site in July 2021", "Gussadi", "Padma Shri 2022"):
        assert fact in text, fact
    assert "Ramappa Temple UNESCO" in DOC["review"]["source"] and "Section 134A" in DOC["review"]["source"]
    assert "Part VII Social lines 31-35 done 13 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_36_to_40():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert [n["topic"] for n in DOC["notes"][130:135]] == social[35:40]
    for n in DOC["notes"][130:135]:
        assert 120 <= len(n["en"]) <= 760 and 60 <= len(n["te"]) <= 760 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][130:135])
    for fact in ("Wealth of Nations, 1776", "Lionel Robbins (1932)", "Ragnar Frisch (1933)", "Wealth = stock, income = flow",
                 "land, labour, capital, organisation", "co-operative", "Dx = f(Px, Y, Pr, T)", "Giffen", "Veblen",
                 "curve slopes down", "Sx = f(Px, C, T)", "curve slopes up", "backward-bending", "homogeneous product",
                 "price taker", "oligopoly", "duopoly (2 sellers)", "Marginal productivity", "David Ricardo (1817)",
                 "quasi-rent", "real wage", "Keynes (1936) liquidity preference", "risk and uncertainty"):
        assert fact in text, fact
    assert "Ragnar Frisch named micro/macro in 1933" in DOC["review"]["source"] and "1817" in DOC["review"]["source"]
    assert "Part VII Social lines 36-40 done 13 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_41_to_45():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert [n["topic"] for n in DOC["notes"][135:140]] == social[40:45]
    for n in DOC["notes"][135:140]:
        assert 120 <= len(n["en"]) <= 760 and 60 <= len(n["te"]) <= 760 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][135:140])
    for fact in ("invisible hand", "central planning authority", "India is a mixed economy", "1991 reforms",
                 "GNP = GDP + net factor income from abroad", "NNP = GNP - depreciation", "- indirect taxes + subsidies",
                 "disposable income = personal income - direct taxes", "base-year prices", "Human Development Report 1990",
                 "Article 112", "Article 202", "primary deficit = fiscal deficit - interest payments", "non-debt capital receipts",
                 "double coincidence of wants", "standard of deferred payments", "M3 (broad money) = M1 + time deposits",
                 "lender of last resort", "RBI Act, 1934", "1 April 1935", "nationalised in 1949"):
        assert fact in text, fact
    assert "1 April 1935" in DOC["review"]["source"] and "Article 202" in DOC["review"]["source"]
    assert "Part VII Social lines 41-45 done 17 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_vii_social_lines_46_to_49():
    social = KIT["papers"][0]["sections"][6]["topics"]
    assert len(social) == 49 and [n["topic"] for n in DOC["notes"][140:144]] == social[45:49]
    for n in DOC["notes"][140:144]:
        assert 120 <= len(n["en"]) <= 1200 and 60 <= len(n["te"]) <= 1200 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][140:144])
    for fact in ("growth plus qualitative change", "per capita income", "drain of wealth", "Unorganised sector",
                 "per 1,000 people", "published by UNDP", "Pochampally (Telangana) on 18 April 1951", "Norman Borlaug",
                 "agro-based", "disguised", "Planning Commission was set up in 1950", "First Five Year Plan ran 1951-56",
                 "NITI Aayog replaced the Commission on 1 January 2015", "Disaster Management Act 2005"):
        assert fact in text, fact
    assert "18 April 1951" in DOC["review"]["source"] and "1 January 2015" in DOC["review"]["source"]
    assert "Part VII Social lines 46-49 done 17 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_viii_telugu_methodology_lines_1_to_5():
    method = KIT["papers"][0]["sections"][7]
    assert method["name"].startswith("Part VIII") and [n["topic"] for n in DOC["notes"][144:149]] == method["topics"][:5]
    for n in DOC["notes"][144:149]:
        assert 120 <= len(n["en"]) <= 1200 and 60 <= len(n["te"]) <= 1200 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][144:149])
    for fact in ("Sapir (1921)", "bow-wow", "South-Central Dravidian", "Comparative Grammar (1856)",
                 "classical language status in 2008", "report of 1991", "Kothari Commission (1964-66)", "adopted in 1968",
                 "receptive", "RPwD Act 2016 lists 21 disabilities", "NCF 2005", "five formal steps",
                 "Language laboratory", "Reference books"):
        assert fact in text, fact
    assert "1856" in DOC["review"]["source"] and "21 disabilities" in DOC["review"]["source"]
    assert "Part VIII Telugu methodology lines 1-5 done 17 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_viii_lines_6_to_10():
    method = KIT["papers"][0]["sections"][7]
    assert [n["topic"] for n in DOC["notes"][149:154]] == method["topics"][5:10]
    for n in DOC["notes"][149:154]:
        assert 120 <= len(n["en"]) <= 1200 and 60 <= len(n["te"]) <= 1200 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][149:154])
    for fact in ("Section 29(2)(h)", "slip test", "2 February 1835", "Wood's Despatch (1854)", "Official Languages Act 1963",
                 "habit formation", "four skills (LSRW)", "19,569", "121 languages", "Eighth Schedule",
                 "44 sounds", "24 consonants and 20 vowels", "1886", "rising tone"):
        assert fact in text, fact
    assert "19,569" in DOC["review"]["source"] and "2 Feb 1835" in DOC["review"]["source"]
    assert "Part VIII lines 6-10 done 18 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_viii_lines_11_to_15():
    method = KIT["papers"][0]["sections"][7]
    assert [n["topic"] for n in DOC["notes"][154:159]] == method["topics"][10:15]
    for n in DOC["notes"][154:159]:
        assert 120 <= len(n["en"]) <= 1200 and 60 <= len(n["te"]) <= 1200 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][154:159])
    for fact in ("receptive skills", "skimming", "coined 'communicative competence' in 1966", "1972",
                 "Edward Anthony (1963)", "C.J. Dodson, 1967", "diagnostic test", "General Service List (1953)",
                 "2,000", "Cone of Experience (1946", "Audio-Visual Methods in Teaching", "NCF 2005", "Supplementary readers"):
        assert fact in text, fact
    assert "2,000 headwords" in DOC["review"]["source"] and "Anthony 1963" in DOC["review"]["source"]
    assert "Part VIII lines 11-15 done 18 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_viii_lines_16_to_20():
    method = KIT["papers"][0]["sections"][7]
    assert [n["topic"] for n in DOC["notes"][159:164]] == method["topics"][15:20]
    for n in DOC["notes"][159:164]:
        assert 120 <= len(n["en"]) <= 1200 and 60 <= len(n["te"]) <= 1200 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][159:164])
    for fact in ("conventions of writing", "creative expression", "biography", "Herbart (1776-1841)", "generalisation",
                 "pre-reading", "at least 50 hours", "action research", "5 September 2017", "CALL",
                 "section 29(2)(h)", "diagnostic test", "validity", "reliability", "objectivity", "usability"):
        assert fact in text, fact
    assert "DIKSHA launched 5 Sep 2017" in DOC["review"]["source"] and "1655703" in DOC["review"]["source"]
    assert "Part VIII lines 16-20 done 18 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_viii_lines_21_to_25():
    method = KIT["papers"][0]["sections"][7]
    assert [n["topic"] for n in DOC["notes"][164:169]] == method["topics"][20:25]
    for n in DOC["notes"][164:169]:
        assert 120 <= len(n["en"]) <= 1200 and 60 <= len(n["te"]) <= 1200 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][164:169])
    for fact in ("Benjamin Peirce (1870)", "counter-example", "Sulba Sutra", "499 at age 23", "62832/20000 = 3.1416",
                 "Brahmasphutasiddhanta (628)", "Siddhanta Siromani (1150)", "22 December 1887", "1729",
                 "concrete operational (7 to 11", "zone of proximal development", "ELPS", "1984",
                 "Bloom's taxonomy (1956)", "revision (2001)", "metacognitive", "reasoning and proof",
                 "analytic", "H.E. Armstrong", "5E", "Mathematisation"):
        assert fact in text, fact
    assert "Bloom 1956" in DOC["review"]["source"] and "62832/20000" in DOC["review"]["source"]
    assert "Part VIII lines 21-25 done 18 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_viii_lines_26_to_30():
    method = KIT["papers"][0]["sections"][7]
    assert [n["topic"] for n in DOC["notes"][169:174]] == method["topics"][25:30]
    for n in DOC["notes"][169:174]:
        assert 120 <= len(n["en"]) <= 1400 and 60 <= len(n["te"]) <= 1500 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][169:174])
    for fact in ("Mathematics kit", "Mathematics club", "Resource centre", "Mathematical modelling", "Year (annual) plan",
                 "Herbart (1776-1841)", "Classroom observation", "prognostic", "diagnostic", "29(2)(h)",
                 "5 marks each, 20 in all", "blueprint", "p = (RU + RL) / N", "D = (RU - RL) / (N/2)",
                 "Action research", "mathematisation of the child's thought processes", "APSCF-2011",
                 "23 August 2023", "Mathematics and Computational Thinking", "concentric", "Bruner", "1960"):
        assert fact in text, fact
    assert "PIB 1951485" in DOC["review"]["source"] and "The Process of Education 1960" in DOC["review"]["source"]
    assert "Part VIII lines 26-30 done 18 Dec 2026" in DOC["review"]["open"]


def test_memory_notes_for_part_viii_lines_31_to_35():
    method = KIT["papers"][0]["sections"][7]
    assert [n["topic"] for n in DOC["notes"][174:179]] == method["topics"][30:35]
    for n in DOC["notes"][174:179]:
        assert 120 <= len(n["en"]) <= 1400 and 60 <= len(n["te"]) <= 1500 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in DOC["notes"][174:179])
    for fact in ("true to the child, true to life and true to science", "cognitive, content, process, historical, environmental and ethical",
                 "NPE 1986", "inculcation of scientific temper", "small family norm", "pre-operational", "concrete operational",
                 "conservation", "observing, classifying, measuring, communicating, inferring and predicting", "facilitator",
                 "asking questions and making hypotheses", "concern for biodiversity", "1972", "Cornell", "Ausubel", "Primary science kit"):
        assert fact in text, fact
    assert "Theory Underlying Concept Maps" in DOC["review"]["source"] and "K438 rejected" in DOC["review"]["source"]
    assert "Part VIII lines 31-35 done 18 Dec 2026" in DOC["review"]["open"]
