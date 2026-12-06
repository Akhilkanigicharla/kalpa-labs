"""Every named item in the official TGPSC Group-II syllabus must appear in a kit topic.

Source: research/official/tgpsc-group2-scheme-syllabus-2022.txt (text of the TGPSC PDF,
downloaded 4 Dec 2026 from websitenew.tgpsc.gov.in, sha256 f333288e18697e66...).
If TGPSC changes the syllabus, replace that file and this list together.
"""
import json
import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/tgpsc-group2-scheme-syllabus-2022.txt").read_text()
YAML = yaml.safe_load((ROOT / "engine/exams/tgpsc-group2.yaml").read_text())
SHEET = json.loads((ROOT / "exam-kits/exams/tgpsc-group-2.json").read_text())

# Named items from the official text, paper by paper (a few spelt the standard way: Osman, Qutb, fluorosis).
TERMS = {
    "Paper I": ["current affairs", "international relations", "general science", "science and technology",
                "environmental issues", "disaster management", "world geography", "indian geography",
                "geography of telangana", "cultural heritage of india", "literature of telangana",
                "policies of telangana", "social exclusion", "inclusive policies", "logical reasoning",
                "analytical ability", "data interpretation", "basic english"],
    "Paper II": ["indus valley", "vedic", "jainism", "buddhism", "mauryas", "guptas", "pallavas", "chalukyas",
                 "cholas", "harsha", "rajput", "delhi sultanate", "sufi", "bhakti", "mughals", "marathas",
                 "bahmanis", "vijayanagara", "europeans", "cornwallis", "wellesley", "bentinck", "dalhousie",
                 "reform movements", "phule", "ayyankali", "narayana guru", "periyar", "ambedkar", "1885",
                 "satavahanas", "ikshvakus", "vishnukundins", "mudigonda", "vemulawada", "kakatiyas",
                 "rachakonda", "devarakonda", "qutb shahis", "composite culture", "moharram", "urs", "jataras",
                 "asaf jahi", "nizam-ul-mulk", "osman ali khan", "salar jung", "jagirdars", "deshmukhs", "doras",
                 "vetti", "bhagela", "position of women", "arya samaj", "andhra maha sabha", "andhra mahila sabha",
                 "adi-hindu", "library", "ramji gond", "kumaram bheemu", "armed struggle", "police action",
                 "preamble", "fundamental rights", "directive principles", "fundamental duties", "federalism",
                 "president", "prime minister", "governor", "chief minister", "amendment", "73rd", "74th",
                 "election commission", "political parties", "anti-defection", "electoral reforms",
                 "judicial review", "judicial activism", "supreme court", "high courts", "ews",
                 "national commissions", "human rights", "insurgency", "internal security",
                 "inter-state disputes", "kinship", "ethnicity", "casteism", "communalism", "regionalism",
                 "violence against women", "child labour", "human trafficking", "disability", "aged",
                 "transgender", "peasant", "tribal", "backward classes", "dalit", "environmental movement",
                 "women's movement", "regional autonomy", "civil rights", "affirmative", "poverty alleviation",
                 "child welfare", "rural and urban", "service communities", "jogini", "devadasi", "girl child", "fluorosis", "migration", "artisan"],
    "Paper III": ["demographic dividend", "population policies", "national income", "per capita income",
                  "sectoral distribution", "recent union budgets", "social transformation", "cropping pattern", "green revolution", "irrigation", "agricultural finance", "marketing",
                  "agricultural pricing", "subsidies", "food security", "agricultural labour", "allied sectors",
                  "industrial policies", "msme", "industrial finance", "services", "economic infrastructure",
                  "foreign trade", "five year plans", "niti aayog", "budget", "deficit", "frbm",
                  "public debt", "finance commissions", "undivided andhra pradesh", "dhar commission",
                  "wanchu", "lalit", "bhargava", "land reforms", "since 2014", "age structure",
                  "gsdp", "land holdings", "state budgets", "welfare policies", "human development",
                  "health and education", "social security", "poverty", "unemployment", "income inequalit",
                  "urbanisation", "land acquisition", "resettlement", "pollution", "sustainable development",
                  "environmental policies"],
    "Paper IV": ["distinct cultural unit", "dialects", "mulki", "farman", "1919", "mulki league", "1935",
                 "1948", "vellodi", "burgula", "city college", "jagan mohan reddy", "states reorganisation commission",
                 "fazal ali", "smaller states", "gentlemen's agreement", "regional committee", "safeguards",
                 "coastal andhra", "kothagudem", "ravindranath", "1969", "intellectuals", "praja samithi",
                 "all party accord", "suppression of the movement", "post-1970", "g.o. 36", "eight-point", "five-point", "court judgements", "jai andhra",
                 "six-point", "371-d", "presidential order", "jayabharat reddy", "g.o. 610", "employees' representations", "naxalite",
                 "jagityal", "siricilla", "rytu-cooli", "tribal lands", "jal, jungle", "regional parties",
                 "telugu jathi", "real estate", "contracts", "other parts of telangana", "finance companies", "film", "corporate education",
                 "self-respect", "liberalisation", "madiga dandora", "tudum debba", "agrarian crisis",
                 "handicrafts", "quest for telangana identity", "civil society", "telangana information trust",
                 "aikya vedika", "bhuvanagiri", "jana sabha", "maha sabha", "warangal declaration",
                 "vidyavanthula vedika", "osmania", "kakatiya university", "2001", "upa", "2004 alliances", "2009: elections", "manifestos", "girglani",
                 "employees' jac", "pranab mukherjee", "free zone", "fast unto death", "political jac",
                 "congress", "bjp", "left", "tdp", "mim", "praja front", "united front", "dalit-bahujan",
                 "suicides", "cultural revivalism", "performing arts", "advocates", "nris",
                 "sakala janula samme", "non-cooperation", "million march", "all-party meeting",
                 "antony committee", "home minister", "srikrishna committee", "assembly and parliament", "declaration of telangana", "reorganisation act, 2014",
                 "first government"],
}
# Topics that belong to other exams (Group 1, banking), not to the Group-II syllabus.
# The topics are now TGPSC's own words (6 Dec 2026), so these terms appear in the notification's spelling.
OFFICIAL_SPELLING = {
    "bahmanis": "bahamani", "qutb shahis": "qutub shahis", "asaf jahi": "asafjahi", "nizam-ul-mulk": "nizam –ul- mulk",
    "osman ali khan": "osaman ali khan", "salar jung": "salarjung", "deshmukhs": "deshmuks", "anti-defection": "anti defection",
    "transgender": "trans-gender", "women's movement": "women’s movement", "fluorosis": "flourosis",
    "green revolution": "green revelation", "urbanisation": "urbanization", "distinct cultural unit": "distinctive cultural unit",
    "states reorganisation commission": "states reorganization commission", "gentlemen's agreement": "gentlemen agreement",
    "suppression of the movement": "suppression of telangana movement", "eight-point": "eight point", "six-point": "six point",
    "employees' representations": "representations of telangana employees", "self-respect": "self respect",
    "liberalisation": "liberalization", "warangal declaration": "warangal decleration", "kakatiya university": "kakatiya universities",
    "2004 alliances": "alliances in 2004", "2009: elections": "2009-elections", "employees' jac": "employees joint action committee",
    "free zone": "free-zone", "political jac": "political joint action committee", "bjp": "b.j.p", "tdp": "t.d.p", "mim": "m.i.m",
    "dalit-bahujan": "dalit- bahujan", "sakala janula samme": "sakalajanula samme", "antony committee": "anthony committee",
    "srikrishna committee": "sri krishna committee", "reorganisation act, 2014": "reorganization act, 2014",
}

NOT_IN_SYLLABUS = ["rbi", "monetary policy", "balance of payments", "inflation", "banking"]


def _topics(paper):
    return [t["en"].lower() for s in YAML["subjects"] if s["paper"] == paper for t in s["topics"]]


def test_official_text_is_the_group2_pdf():
    assert "GROUP – II SERVICES" in OFFICIAL and "TOTAL MARKS 600" in " ".join(OFFICIAL.split())


def test_every_official_item_is_a_topic():
    missing = [f"{p}: {term}" for p, terms in TERMS.items() for term in terms
               if not any(term in t or OFFICIAL_SPELLING.get(term, term) in t for t in _topics(p))]
    assert not missing, f"{len(missing)} official items missing: {missing}"


def test_nothing_outside_the_official_syllabus():
    extra = [t for s in YAML["subjects"] for t in (x["en"].lower() for x in s["topics"])
             if any(w in t for w in NOT_IN_SYLLABUS)]
    assert not extra, extra


def test_papers_match_official_sections():
    # Papers II-IV: 3 sections each, in the official order
    names = [(s["paper"], s["name"]) for s in YAML["subjects"] if s["paper"] != "Paper I"]
    assert [n.split(" · ", 1)[1] for _, n in names] == [
        "I. Socio-Cultural History of India and Telangana", "II. Overview of the Indian Constitution and Politics",
        "III. Social Structure, Issues and Public Policies", "I. Indian Economy: Issues and Challenges",
        "II. Economy and Development of Telangana", "III. Issues of Development and Change",
        "I. The idea of Telangana (1948-1970)", "II. Mobilisational phase (1971-1990)",
        "III. Towards Formation of Telangana State (1991-2014)"]


def test_sheet_and_app_have_the_same_topics():
    app = [t["en"] for s in YAML["subjects"] for t in s["topics"]]
    sheet = [t for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]
    assert app == sheet
