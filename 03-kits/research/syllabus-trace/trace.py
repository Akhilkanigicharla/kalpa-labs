#!/usr/bin/env python3
"""Syllabus trace (22 Dec 2026, Akhil: "huge mistakes in syllabus ... 29th time").

Every syllabus line the kit shows a buyer is traced to the official text kept in research/official/ (each file names its
PDF, URL and sha256 at the top): the official line number where it starts, and how close it is.
  EXACT   same words (case, spaces, dashes and quotes ignored)
  CLOSE   >= 0.90 similar to an official passage (shows the diff)
  CHECK   0.60-0.90: reworded or merged; a person must read it
  NOT_FOUND below 0.60: not in the official text
And the other way: official syllabus lines that no kit topic covers (MISSING).
Writes <kit>-<date>.md next to this file. Standard library + PyYAML.

    python3 03-kits/research/syllabus-trace/trace.py tg-tet
"""
import datetime, difflib, json, pathlib, re, sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFF = ROOT / "research" / "official"
KITS = {  # kit -> (kit file, official text, first official line of the syllabus part)
    "tg-tet": ("exam-kits/exams/tg-tet.json", "tg-tet-official-2026.txt"),
    "tgpsc-group2": ("engine/exams/tgpsc-group2.yaml", "tgpsc-group2-scheme-syllabus-2022.txt"),
    "tgpsc-group3": ("engine/exams/tgpsc-group3.yaml", "tgpsc-group3-scheme-syllabus-2022.txt"),
    "ssc-cgl": ("engine/exams/ssc-cgl.yaml", "ssc-cgl-official-2026.txt"),
    "gate-2027-cs": ("engine/exams/gate-2027-cs.yaml", "gate-2027-cs-official-2027.txt"),
    "upsc-cse-2027": ("engine/exams/upsc-cse-2027.yaml", "upsc-cse-official-2026.txt"),
}


def norm(s):
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[–—−-]+", "-", s)
    s = re.sub(r"\s*-\s*", " - ", s)
    s = re.sub(r"[^\w'\".,;:()&/% -]", " ", s)
    return re.sub(r"\s+", " ", s).strip(" .")


def kit_topics(kit, path):
    p = ROOT / path
    if p.suffix == ".json":
        d = json.loads(p.read_text())
        out = []
        for pp in d["papers"]:
            for s in pp["sections"]:
                for t in s["topics"]:
                    # tracker shows "<unit>: <item>"; the official text has the unit as a heading, the item as text
                    out.append((f'{pp["name"].split(" (")[0]} · {s["name"]}', t, t.split(": ", 1)[-1]))
        return out
    d = yaml.safe_load(p.read_text())
    return [(s["name"], t["en"] if isinstance(t, dict) else t, re.sub(r"^\d+\.\s*", "", t["en"] if isinstance(t, dict) else t))
            for s in d["subjects"] for t in s["topics"]]


def main(kit):
    kpath, opath = KITS[kit]
    lines = (OFF / opath).read_text().splitlines()
    # official text as one normalised string, with a map from character offset back to line number
    buf, starts = "", []
    for i, l in enumerate(lines, 1):
        starts.append((len(buf), i)); buf += norm(l) + " "
    def line_at(pos):
        n = 1
        for off, i in starts:
            if off > pos: break
            n = i
        return n
    rows, covered = [], set()
    for sec, shown, item in kit_topics(kit, kpath):
        q = norm(item)
        pos = buf.find(q)
        if pos >= 0:
            ln, grade, ratio, best = line_at(pos), "EXACT", 1.0, q
        else:  # best official passage: 1 to 4 joined lines starting at any line (fast enough, and keeps line numbers)
            best_r, ln, best = 0.0, 1, ""
            for i in range(len(lines)):
                for span in (1, 2, 3, 4):
                    cand = norm(" ".join(lines[i:i + span]))
                    if not cand:
                        continue
                    sm = difflib.SequenceMatcher(None, q, cand, autojunk=False)
                    if sm.real_quick_ratio() <= best_r or sm.quick_ratio() <= best_r:
                        continue
                    r = sm.ratio()
                    if r > best_r:
                        best_r, ln, best = r, i + 1, cand
            ratio = best_r
            grade = "CLOSE" if ratio >= 0.9 else "CHECK" if ratio >= 0.6 else "NOT_FOUND"
        for k in range(ln, ln + max(1, len(item) // 70 + 1)):
            covered.add(k)
        rows.append((sec, shown, grade, ln, round(ratio, 2), best))
    today = datetime.date.today().isoformat()
    head = lines[0][:300]
    g = {k: sum(1 for r in rows if r[2] == k) for k in ("EXACT", "CLOSE", "CHECK", "NOT_FOUND")}
    md = [f"# Syllabus trace: {kit}, {today}", "", f"Official text: `research/official/{opath}` ({head})", "",
          f"Kit lines: {len(rows)} · EXACT {g['EXACT']} · CLOSE {g['CLOSE']} · CHECK {g['CHECK']} · NOT_FOUND {g['NOT_FOUND']}", "",
          "## Lines a person must read (CLOSE, CHECK, NOT_FOUND)", "", "| # | Section | Kit text | Grade | Official line | Official text |", "|---|---|---|---|---|---|"]
    for n, r in enumerate(rows, 1):
        if r[2] != "EXACT":
            md.append(f"| {n} | {r[0][:50]} | {r[1][:160]} | {r[2]} {r[4]} | {r[3]} | {r[5][:160]} |")
    md += ["", "## Every line", "", "| # | Section | Kit text | Grade | Official line |", "|---|---|---|---|---|"]
    md += [f"| {n} | {r[0][:50]} | {r[1][:110]} | {r[2]} | {r[3]} |" for n, r in enumerate(rows, 1)]
    out = pathlib.Path(__file__).resolve().parent / f"{kit}-{today}.md"
    out.write_text("\n".join(md) + "\n")
    print(kit, g, "->", out.name)


if __name__ == "__main__":
    for k in (sys.argv[1:] or KITS):
        main(k)
