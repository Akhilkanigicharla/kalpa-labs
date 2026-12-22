#!/usr/bin/env python3
"""Kit coverage audit (22 Dec 2026, Akhil: "the material and data you provide is waste you missed telangana moment").

For every kit, every official syllabus unit is matched to what the kit actually teaches:
  notes  = short notes in exam-kits/memory/<exam>.json for that unit (count and words, English)
  chapter = a full study chapter in 03-kits/content/<exam>/ that names the unit in its `units:` list
  practice = practice questions with answers for that unit (chapter question banks)
Grade per unit:  READY   chapter + >= 10 practice questions
                 PART    a chapter covers only part of the unit (`partial_for` in the chapter)
                 THIN    notes only (memory tips, no chapter or practice)
                 MISSING nothing
Writes coverage-<date>.md and coverage-<date>.csv next to this file.

    python3 03-kits/research/coverage/audit_coverage.py
"""
import csv, datetime, json, pathlib, re
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]          # 03-kits
MEM = ROOT / "exam-kits" / "memory"
CONTENT = ROOT / "content"
OUT = pathlib.Path(__file__).resolve().parent
# kit -> (syllabus source, memory file, on sale?)
KITS = {
    "tgpsc-group2": ("engine/exams/tgpsc-group2.yaml", "tgpsc-group-2", True),
    "tgpsc-group3": ("engine/exams/tgpsc-group3.yaml", "tgpsc-group-3", True),
    "tg-tet": ("exam-kits/exams/tg-tet.json", "tg-tet", False),          # free notes pages
    "upsc-cse-2027": ("engine/exams/upsc-cse-2027.yaml", None, True),
    "ssc-cgl": ("engine/exams/ssc-cgl.yaml", "ssc-cgl", True),
    "gate-2027-cs": ("engine/exams/gate-2027-cs.yaml", "gate-2027-cs", True),
}


def units(kit, src):
    """[(section, unit text)] in syllabus order."""
    p = ROOT / src
    if p.suffix == ".yaml":
        d = yaml.safe_load(p.read_text())
        return [(s["name"], t["en"] if isinstance(t, dict) else t) for s in d["subjects"] for t in s["topics"]]
    d = json.loads(p.read_text())
    return [(f'{pp["name"].split(" (")[0]} · {s["name"]}', t) for pp in d["papers"] for s in pp["sections"] for t in s["topics"]]


def chapters(kit):
    """unit text -> (chapter file, practice count). A chapter in content/<kit>/ lists its units in `units:`;
    a chapter written for another kit can cover this kit's units through `also_for: {<kit>: [units]}`."""
    out = {}
    for f in sorted(CONTENT.glob("*/*.en.md")) if CONTENT.exists() else []:
        txt = f.read_text()
        m = re.match(r"---\n(.*?)\n---\n", txt, re.S)
        if not m:
            continue
        meta = yaml.safe_load(m.group(1))
        q = len(re.findall(r"^\*\*Q\d+\.", txt, re.M))
        mine = meta.get("units", []) if f.parent.name == kit else (meta.get("also_for") or {}).get(kit, [])
        for u in mine:
            out[u] = (f"{f.parent.name}/{f.name}", q, kit in (meta.get("partial_for") or []))
    return out


def main():
    today = datetime.date.today().isoformat()
    rows, summary = [], []
    for kit, (src, mem, sale) in KITS.items():
        us = units(kit, src)
        notes = {}
        if mem:
            for n in json.loads((MEM / f"{mem}.json").read_text())["notes"]:
                c, w = notes.get(n["topic"], (0, 0))
                notes[n["topic"]] = (c + 1, w + len(n["en"].split()))
        ch = chapters(kit)
        g = {"READY": 0, "PART": 0, "THIN": 0, "MISSING": 0}
        for sec, u in us:
            c, w = notes.get(u, (0, 0))
            chap, q, part = ch.get(u, ("", 0, False))
            grade = "PART" if chap and part else "READY" if chap and q >= 10 else ("THIN" if c or chap else "MISSING")
            g[grade] += 1
            rows.append([kit, sec, u[:140], c, w, chap, q, grade])
        summary.append((kit, sale, len(us), g, round(sum(r[4] for r in rows if r[0] == kit) / max(1, len(us)))))
    with open(OUT / f"coverage-{today}.csv", "w", newline="") as f:
        cw = csv.writer(f)
        cw.writerow(["kit", "section", "unit", "notes", "note_words", "chapter", "practice_qs", "grade"])
        cw.writerows(rows)
    md = [f"# Kit coverage audit, {today}", "",
          "Every official syllabus unit vs what the kit teaches. READY = full chapter + 10 or more practice questions with answers;",
          "PART = a chapter covers only part of the unit (e.g. 1948-70 of a 1948-2014 unit);",
          "THIN = short memory notes only; MISSING = nothing. Unit-level detail: the CSV beside this file.", "",
          "| Kit | On sale | Units | READY | PART | THIN | MISSING | Words per unit |", "|---|---|---|---|---|---|---|---|"]
    for kit, sale, n, g, wpu in summary:
        md.append(f"| {kit} | {'yes' if sale else 'free notes'} | {n} | {g['READY']} | {g['PART']} | {g['THIN']} | {g['MISSING']} | {wpu} |")
    md += ["", "## Telangana movement units (TGPSC G2 Paper IV, G3 Paper II item 5, TG TET Social)", "",
           "| Kit | Unit | Notes | Words | Chapter | Practice |", "|---|---|---|---|---|---|"]
    for r in rows:
        if ("Paper IV" in r[1] and r[0] == "tgpsc-group2") or ("formation of Telangana" in r[2]) or (r[0] == "tgpsc-group3" and r[2].startswith("5. Integration")):
            md.append(f"| {r[0]} | {r[2][:90]} | {r[3]} | {r[4]} | {r[5] or '-'} | {r[6]} |")
    (OUT / f"coverage-{today}.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:14]))


if __name__ == "__main__":
    main()
