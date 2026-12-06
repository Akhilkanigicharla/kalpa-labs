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
