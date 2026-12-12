#!/usr/bin/env python3
"""Pull every fact-bearing line of the on-sale exam kits into claim files (one JSONL per unit)."""
import json, pathlib, re, sys, yaml

K = pathlib.Path(sys.argv[1])  # 03-kits
OUT = pathlib.Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
units = {}


def add(unit, cid, where, en, te=None, ctx=None):
    if not en or not str(en).strip():
        return
    units.setdefault(unit, []).append({"id": cid, "where": where, "en": str(en).strip(), "te": (te or "").strip(), "ctx": ctx or ""})


def exam_json(unit, ex):
    p = f"exam-kits/exams/{ex}.json"
    d = json.loads((K / p).read_text(encoding="utf-8"))
    add(unit, f"{unit}:pattern", p + " pattern", d.get("pattern"))
    add(unit, f"{unit}:target", p + " target_note", d.get("target_note"))
    for pi, pa in enumerate(d.get("papers", [])):
        secs = "; ".join(f"{s['name']} ({s.get('marks','?')} marks, {len(s['topics'])} topics)" for s in pa["sections"])
        add(unit, f"{unit}:paper{pi}", p + f" papers[{pi}]", f"{pa['name']}: {secs}", ctx="Paper/section names and marks as the kit's syllabus sheet shows them")
    g = d.get("guide") or {}
    for si, s in enumerate(g.get("sections", [])):
        for ii, it in enumerate(s["items"]):
            add(unit, f"{unit}:guide{si}.{ii}", p + f" guide '{s['h']}'", it.get("en"), it.get("te"), ctx=s["h"])


def yaml_exam(unit, ex):
    p = f"engine/exams/{ex}.yaml"
    d = yaml.safe_load((K / p).read_text(encoding="utf-8"))
    for i, s in enumerate(d.get("stages", [])):
        add(unit, f"{unit}:stage{i}", p + " stages", s.get("name"), s.get("name_te"))
    for i, kd in enumerate(d.get("key_dates", [])):
        add(unit, f"{unit}:date{i}", p + " key_dates", f"{kd.get('event')}: status {kd.get('status')}, date {kd.get('date')}. {kd.get('note') or ''}")
    g = d.get("guide") or {}
    for si, s in enumerate(g.get("sections", [])):
        for ii, it in enumerate(s["items"]):
            add(unit, f"{unit}:yguide{si}.{ii}", p + f" guide '{s['h']}'", it.get("en"), it.get("te"), ctx=s["h"])


def memory(unit, ex, skip_same_as=None, chunk=None):
    p = f"exam-kits/memory/{ex}.json"
    d = json.loads((K / p).read_text(encoding="utf-8"))
    same = set()
    if skip_same_as:
        o = json.loads((K / f"exam-kits/memory/{skip_same_as}.json").read_text(encoding="utf-8"))
        same = {n["en"] for n in o["notes"]}
    notes = [(i, n) for i, n in enumerate(d["notes"]) if n["en"] not in same]
    for j, (i, n) in enumerate(notes):
        u = unit if not chunk else f"{unit}-m{j // chunk + 1}"
        add(u, f"{ex}:mem{i}", p + f" notes[{i}]", n["en"], n.get("te"), ctx="Topic: " + n["topic"])
    return len(d["notes"]) - len(notes)


def playbook(unit, ex):
    p = f"exam-kits/playbooks/{ex}.md"
    for i, line in enumerate((K / p).read_text(encoding="utf-8").splitlines()):
        s = line.strip()
        if not s or s.startswith("#") or set(s) <= set("-|: ") or len(re.sub(r"[^A-Za-z0-9]", "", s)) < 12:
            continue
        add(unit, f"{unit}:pb{i+1}", p + f" line {i+1}", s)


# TGPSC Group 2
exam_json("g2", "tgpsc-group-2"); yaml_exam("g2", "tgpsc-group2"); playbook("g2", "tgpsc-group-2")
memory("g2", "tgpsc-group-2", chunk=36)
# TGPSC Group 3 (notes copied word for word from Group 2 take Group 2's verdict)
exam_json("g3", "tgpsc-group-3"); yaml_exam("g3", "tgpsc-group3")
copied = memory("g3", "tgpsc-group-3", skip_same_as="tgpsc-group-2")
# SSC CGL
exam_json("ssc", "ssc-cgl"); yaml_exam("ssc", "ssc-cgl"); memory("ssc", "ssc-cgl", chunk=40)
# GATE 2027 CS
yaml_exam("gate", "gate-2027-cs"); memory("gate", "gate-2027-cs", chunk=36)
src = (K / "gate-2027/build_kit.py").read_text(encoding="utf-8")
for m in re.finditer(r'\("([^"]+)", \((\d+), (\d+), (\d+)\)', src):
    add("gate", f"gate:weight:{m.group(1)}", "gate-2027/build_kit.py SUBJECTS", f"GATE CS marks for {m.group(1)}: 2023 = {m.group(2)}, 2024 = {m.group(3)}, 2025 average = {m.group(4)} (kit cites GO Classes analysis)")
# UPSC CSE 2027 + Tax
exam_json("upsc", "upsc-cse"); yaml_exam("upsc", "upsc-cse-2027")
tax = (K / "tax-sip/build_kit.py").read_text(encoding="utf-8")
for i, l in enumerate(tax.splitlines()):
    if re.search(r'label\(ws, "A\d+", "|\("Sec |Standard deduction|Rebate|new = \[|Below 60|60 to 80|80 and above|"Delhi"|Rules used|surcharge|landlord|0\.4,0\.5|0\.1\*B4', l):
        add("tax", f"tax:L{i+1}", f"tax-sip/build_kit.py line {i+1}", l.strip()[:600], ctx="Code line of the Salary Tax + SIP planner 2026-27; check the tax facts it encodes")

for u, items in units.items():
    (OUT / f"{u}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), encoding="utf-8")
    print(u, len(items))
print("g3 notes copied from g2 (inherit g2 verdict):", copied)
