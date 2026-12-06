"""Cut an official TGPSC syllabus text (research/official/*.txt) into its own numbered items, word for word."""
import re, pathlib
OFF = pathlib.Path(__file__).resolve().parents[1] / "research" / "official"
def norm(s): return re.sub(r"\s+", " ", s).strip()
def body(fname, start, end):
    t = (OFF / fname).read_text(encoding="utf-8")
    a = t.index(start); b = t.index(end, a + len(start)) if end else len(t)
    lines = [l for l in t[a + len(start):b].split("\n") if not re.fullmatch(r"\s*\d{1,2}\s*", l)]   # drop page numbers
    return "\n".join(lines)
def items(txt):
    parts = re.split(r"(?m)^\s*(\d{1,2})\.\s+", txt)
    out = []
    for i in range(1, len(parts), 2):
        out.append(norm(f"{parts[i]}. {parts[i+1]}"))
    return out

G2 = ("tgpsc-group2-scheme-syllabus-2022.txt", [
 ("Paper I", "General Studies and General Abilities", "PAPER-I: GENERAL STUDIES AND GENERAL ABILITIES", "PAPER.II HISTORY"),
 ("Paper II", "I. Socio-Cultural History of India and Telangana", "I. Socio-Cultural History of India and Telangana.", "II. Overview of the Indian Constitution"),
 ("Paper II", "II. Overview of the Indian Constitution and Politics", "II. Overview of the Indian Constitution and Politics.", "III.    Social Structure"),
 ("Paper II", "III. Social Structure, Issues and Public Policies", "III.    Social Structure, Issues and Public Policies.", "PAPER-III: ECONOMY"),
 ("Paper III", "I. Indian Economy: Issues and Challenges", "I. Indian Economy: Issues and Challenges", "II. Economy and Development of Telangana"),
 ("Paper III", "II. Economy and Development of Telangana", "II. Economy and Development of Telangana", "III. Issues of Development and Change"),
 ("Paper III", "III. Issues of Development and Change", "III. Issues of Development and Change", "PAPER-IV TELANGANA"),
 ("Paper IV", "I. The idea of Telangana (1948-1970)", "I. The idea of Telangana (1948-1970)", "II. Mobilisational phase"),
 ("Paper IV", "II. Mobilisational phase (1971-1990)", "II. Mobilisational phase (1971 -1990)", "III. Towards Formation"),
 ("Paper IV", "III. Towards Formation of Telangana State (1991-2014)", "III. Towards Formation of Telangana State (1991-2014)", None)])
def kit_items(spec):
    f, secs = spec
    return [(p, s, items(body(f, a, b))) for p, s, a, b in secs]

G3 = ("tgpsc-group3-scheme-syllabus-2022.txt", [
 ("Paper I", "General Studies and General Abilities", "PAPER-I: GENERAL STUDIES AND GENERAL ABILITIES", "P APER- I I"),
 ("Paper II", "I. Socio-Cultural History of Telangana and Formation of Telangana State", "I. Socio-Cultural History of Telangana and Formation of Telangana State.", " II. Overview of the Indian Constitution"),
 ("Paper II", "II. Overview of the Indian Constitution and Politics", " II. Overview of the Indian Constitution and Politics.", "III.    Social Structure"),
 ("Paper II", "III. Social Structure, Issues and Public Policies", "III.    Social Structure, Issues and Public Policies.", "PAPER-III: ECONOMY AND DEVELOPMENT"),
 ("Paper III", "I. Indian Economy: Issues and Challenges", "I. Indian Economy: Issues and Challenges", "II. Economy and Development of Telangana"),
 ("Paper III", "II. Economy and Development of Telangana", "II. Economy and Development of Telangana", "III.        Issues of Development"),
 ("Paper III", "III. Issues of Development and Change", "III.        Issues of Development and Change", None),
])


def items_lines(fname, a, b):
    """Numbered items between two 1-based line numbers of the official text (inclusive), page numbers dropped."""
    t = (OFF / fname).read_text(encoding="utf-8").split("\n")[a - 1:b]
    return items("\n".join(l for l in t if not re.fullmatch(r"\s*\d{1,2}\s*", l)))


_G1 = "tgpsc-group1-scheme-syllabus-2024.txt"
G1 = (_G1, [   # (paper, section, first line, last line) of research/official/tgpsc-group1-scheme-syllabus-2024.txt
 ("Preliminary Test", "General Studies and Mental Ability", 83, 97),
 ("Main", "General English (Qualifying Test) (X Class Standard)", 101, 110),
 ("Main", "Paper-I: General Essay · Section-I", 116, 117),
 ("Main", "Paper-I: General Essay · Section-II", 119, 121),
 ("Main", "Paper-I: General Essay · Section-III", 123, 125),
 ("Main", "Paper-II · I. History and Culture of India, with special reference to Modern Period (1757 to 1947 A.D.)", 130, 155),
 ("Main", "Paper-II · II. History and Cultural Heritage of Telangana.", 157, 184),
 ("Main", "Paper-II · III. Geography of India and Telangana.", 186, 221),
 ("Main", "Paper-III · I. Indian Society, Structure, Issues and Social Movements", 224, 242),
 ("Main", "Paper-III · II. Constitution of India.", 244, 260),
 ("Main", "Paper-III · III. Governance", 262, 291),
 ("Main", "Paper-IV · I. Indian Economy and Development.", 294, 308),
 ("Main", "Paper-IV · II. Telangana Economy.", 310, 330),
 ("Main", "Paper-IV · III. Development and Environmental Problems.", 332, 347),
 ("Main", "Paper-V · I. The role and impact of Science and Technology.", 351, 374),
 ("Main", "Paper-V · II. Modern Trends in application of knowledge of Science.", 376, 396),
 ("Main", "Paper-V · III. Data Interpretation and Problem Solving.", 398, 410),
 ("Main", "Paper-VI · I. The idea of Telangana (1948-1970)", 414, 447),
 ("Main", "Paper-VI · II. Mobilizational Phase (1971 -1990)", 449, 469),
 ("Main", "Paper-VI · III. Towards Formation of Telangana State (1991-2014)", 471, 504),
])


def g1_items():
    return [(p, s, items_lines(_G1, a, b)) for p, s, a, b in G1[1]]


_G4 = "tgpsc-group4-scheme-syllabus-2022.txt"
G4 = (_G4, [("Paper I", "Paper-I: General Studies", 27, 37), ("Paper II", "Paper-II: Secretarial Abilities", 41, 45)])


def g4_items():
    """Paper-II numbers its items "1)" in the notification; kept exactly as printed."""
    t = (OFF / _G4).read_text(encoding="utf-8").split("\n")
    return [(p, s, [norm(l) for l in t[a - 1:b] if l.strip()]) for p, s, a, b in G4[1]]
