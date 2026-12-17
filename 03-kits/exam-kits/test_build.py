#!/usr/bin/env python3
"""A159 checks: every exam file is complete and sourced; every kit builds; with TODAY() pinned to 6 Nov 2026 and sample
inputs, LibreOffice recalculation gives the right days left, % done, revisions due, study days, needed pace, mock %, date
countdowns; no error cells; only Google-Sheets-portable functions. Run: python3 03-kits/exam-kits/test_build.py"""
import datetime as dt, pathlib, re, subprocess, sys, tempfile
from openpyxl import load_workbook
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402

TODAY = dt.date(2026, 11, 6)
PORTABLE = {"IF", "MAX", "MIN", "N", "CHOOSE", "COUNTA", "COUNTIF", "COUNTIFS", "COUNT", "ROUND", "OR", "AND", "DATE", "TODAY", "ISNUMBER", "HYPERLINK",
            "INDEX", "MATCH", "LARGE", "IFERROR"}  # A365 Final Stretch: all four work in Google Sheets and LibreOffice
fails = []


def check(cond, msg):
    if not cond:
        fails.append(msg)


def recalc(src, tmp):
    out = pathlib.Path(tmp) / "recalc"
    subprocess.run(["soffice", f"-env:UserInstallation=file://{tmp}/lo", "--headless", "--calc", "--convert-to", "xlsx:Calc MS Excel 2007 XML",
                    "--outdir", str(out), str(src)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    return load_workbook(out / pathlib.Path(src).name, data_only=True)


exams = B.load_exams()
check(len(exams) >= 5, "need at least 5 exams")
families = {e["family"].split(" · ")[0] for e in exams}
for fam in ("State PSC", "Teachers", "Banks", "Central Government"):
    check(fam in families, f"family missing: {fam}")

with tempfile.TemporaryDirectory() as tmp:
    for e in exams:
        eid = e["id"]
        # data checks
        check(e["official_url"].startswith("https://"), f"{eid}: official_url must be https")
        check(len(e["sources"]) >= 3 and e["sources"][0] == e["official_url"], f"{eid}: official site + 2 more sources")
        rows = B.topics(e)
        check(len(rows) >= 10, f"{eid}: only {len(rows)} topics")
        check(len(rows) == len(set(rows)), f"{eid}: duplicate topic rows")
        check(all(t.strip() for _, _, t in rows), f"{eid}: empty topic")
        # A160/A180: verified resources (official links on the exam body's own domain, YouTube channels, one video per topic)
        res = e.get("resources")
        if res:
            host = re.sub(r"^https://(www\.)?", "", e["official_url"]).split("/")[0]
            check(res.get("checked"), f"{eid}: resources need a checked date")
            hosts = [host] + e.get("official_hosts", [])  # exam portals run for the board on another govt-contracted domain (TG TET: tgtet.aptonline.in)
            check(res["official"] and all(any(h in o["url"] for h in hosts) for o in res["official"]), f"{eid}: official links must be on {hosts}")
            if not res.get("official_only"):  # official_only: only the exam body's own links are checked so far (Resources shows no empty sections)
                check(len(res.get("mocks", [])) >= 2 and all(o.get("note") for o in res["mocks"]), f"{eid}: 2+ free mocks, each with a note (sign-up etc.)")
                check(len(res.get("channels", [])) >= 4 and all(c["url"].startswith("https://www.youtube.com/@") for c in res["channels"]), f"{eid}: 4+ YouTube channels as @handle links")
            else:
                check(not res.get("mocks") and not res.get("channels"), f"{eid}: official_only resources list no mocks or channels")
            vids = e.get("topic_videos", {})
            names = {t for _, _, t in rows}
            check(set(vids) <= names, f"{eid}: video for unknown topic {set(vids) - names}")
            check(all(re.fullmatch(r"https://www\.youtube\.com/watch\?v=[\w-]{11}", v["url"]) and v.get("channel") for v in vids.values()), f"{eid}: bad video link")
            for o in res.get("official", []) + res.get("mocks", []) + res.get("channels", []):  # .get: a half-done kit fails its check, not the whole run
                check(o["url"].startswith("https://"), f"{eid}: link must be https: {o['url']}")
        # build with sample inputs
        src = pathlib.Path(tmp) / B.filename(e)
        B.build(e, src, TODAY)
        wb = load_workbook(src)
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        for fn in re.findall(r"([A-Z]+)\(", c.value):
                            check(fn in PORTABLE, f"{eid}: non-portable {fn} in {ws.title}!{c.coordinate}")
        for name in ("Resources", "Exam day", "Mind", "Mistakes"):
            check(name in wb.sheetnames, f"{eid}: sheet {name} missing")
        # Mistake Notebook: retries on day 1, 3, 7 and a topic list from Syllabus
        mi = wb["Mistakes"]
        check(mi["F5"].value == '=IF(A5="","",A5+1)' and mi["H5"].value == '=IF(A5="","",A5+7)', f"{eid}: Mistakes retry formulas wrong: {mi['F5'].value}")
        check(any("Syllabus!$C$" in (dv.formula1 or "") for dv in mi.data_validations.dataValidation), f"{eid}: Mistakes topic dropdown should come from Syllabus")
        # target score: every kit with target_pct colours the Mocks % column
        if e.get("target_pct"):
            rules = [r for cf in wb["Mocks"].conditional_formatting for r in cf.rules]
            check(any(str(e["target_pct"]) in "".join(r.formula) for r in rules), f"{eid}: Mocks should colour against target {e['target_pct']}%")
        if res:
            first_topic = rows[0][2]
            h5 = str(wb["Syllabus"]["H5"].value or "")
            check(first_topic not in e.get("topic_videos", {}) or h5.startswith('=HYPERLINK("https://www.youtube.com/watch?v='), f"{eid}: Syllabus H5 should link the topic video, got {h5[:40]}")
            links = sum(1 for row in wb["Resources"].iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=HYPERLINK("))
            check(links >= len(res.get("official", [])) + len(res.get("mocks", [])) + len(res.get("channels", [])), f"{eid}: Resources has {links} links")
        st, sy, lg, mk, ds = wb["Start"], wb["Syllabus"], wb["Daily log"], wb["Mocks"], wb["Dates"]
        st["B4"] = dt.date(2026, 12, 6)
        for r in (5, 6, 7):
            sy[f"D{r}"] = "Done"
        sy["D8"] = "Learning"; sy["E8"] = dt.date(2026, 11, 5); sy["F8"] = 0          # next = 6 Nov → due today
        sy["D9"] = "Learning"; sy["E9"] = dt.date(2026, 11, 1); sy["F9"] = 2          # next = 8 Nov → not due
        sy["D10"] = "Learning"; sy["E10"] = dt.date(2026, 10, 1); sy["F10"] = 5       # 3+ revisions → +21 → 22 Oct, due
        for i, d in enumerate(range(1, 7)):                                            # 1..6 Nov; window is 31 Oct..6 Nov
            lg[f"A{5+i}"] = dt.date(2026, 11, d); lg[f"B{5+i}"] = 2
        lg["A11"] = dt.date(2026, 10, 20); lg["B11"] = 3                               # outside the window
        mk["A5"] = dt.date(2026, 11, 2); mk["C5"] = 120; mk["D5"] = 200
        mk["A6"] = dt.date(2026, 11, 5); mk["C6"] = 150; mk["D6"] = 200
        ds["B9"] = dt.date(2026, 11, 10)                                               # exam row → 4 days
        ds["B5"] = dt.date(2026, 10, 1)                                                # past → "over"
        wb.save(src)
        v = recalc(src, tmp)
        s, y, m, d = v["Start"], v["Syllabus"], v["Mocks"], v["Dates"]
        n = len(rows)
        check(s["B5"].value == 30, f"{eid}: days left {s['B5'].value} != 30")
        check(s["B6"].value == n, f"{eid}: topics {s['B6'].value} != {n}")
        check(s["B7"].value == 3, f"{eid}: done {s['B7'].value} != 3")
        check(s["B8"].value == round(3 / n * 100), f"{eid}: % done {s['B8'].value}")
        check(s["B9"].value == 2, f"{eid}: revisions due {s['B9'].value} != 2")
        check(s["B10"].value == 6, f"{eid}: study days {s['B10'].value} != 6")
        check(abs(s["B11"].value - (n - 3) / 20) <= 0.051, f"{eid}: pace {s['B11'].value}")
        check(s["B12"].value == 75, f"{eid}: best mock {s['B12'].value} != 75")
        check(m["E5"].value == 60, f"{eid}: mock % {m['E5'].value}")
        check(d["C9"].value == 4 and d["C5"].value == "over", f"{eid}: date countdown {d['C9'].value} / {d['C5'].value}")
        nxt = y["G8"].value
        check(nxt is not None and getattr(nxt, "date", lambda: nxt)() == dt.date(2026, 11, 6), f"{eid}: next revision G8 {nxt}")
        for ws in v.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("#"):
                        check(False, f"{eid}: error {c.value} in {ws.title}!{c.coordinate}")
        print(f"{eid}: {n} topics checked")

# A365 Final Stretch, started with GATE 2027 (first exam day 6 Feb 2027 in dates.json), at pinned build dates
sys.path.insert(0, str(HERE.parent / "gate-2027"))
import build_kit as G  # noqa: E402
GATE = dt.date(2027, 2, 6)
check(B.exam_date("gate-2027", dt.date(2026, 12, 4)) == GATE, "exam_date: GATE should be 6 Feb 2027")
check(B.exam_date("gate-2027", dt.date(2027, 2, 7)) == dt.date(2027, 2, 13), "exam_date: next weekend after 6 Feb")
check(B.exam_date("gate-2027", dt.date(2027, 2, 21)) is None, "exam_date: nothing left after the last weekend")
check(B.exam_date("ssc-chsl", dt.date(2026, 12, 4)) is None, "exam_date: only events starting with 'Exam' count")


def find(ws, text):
    return next((c for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith(text)), None)


with tempfile.TemporaryDirectory() as tmp:
    for days, want in ((120, False), (90, True), (30, True), (7, True), (0, True), (None, False)):
        today = GATE - dt.timedelta(days=days) if days is not None else dt.date(2027, 2, 21)  # None: day after the last exam weekend
        for tier in ("lite", "kit", "pro"):
            wb = load_workbook(G.build(tier, pathlib.Path(tmp) / f"g{days or 0}{tier}.xlsx", today))
            has = "Final Stretch" in wb.sheetnames
            check(has == (want and tier != "lite"), f"GATE {tier} at {days} days: Final Stretch {'missing' if want else 'should not be there'}")
        if not want:
            continue
        ws = wb["Final Stretch"]
        check(wb.sheetnames.index("Final Stretch") == 1, "Final Stretch should sit right after Start")
        check(ws["B4"].value.date() == GATE and ws["A9"].value.date() == today, f"{days} days: exam date / first plan day")
        check(str(ws.cell(row=9 + days, column=3).value).startswith("EXAM DAY"), f"{days} days: last plan row must be exam day")
        check(ws.cell(row=10 + days, column=1).value is None, f"{days} days: plan runs past exam day")
        check("పరీక్ష తేదీ" in ws["A4"].value and "మిగిలిన రోజులు" in ws["A5"].value, f"{days} days: Telugu labels missing")
        check(find(ws, "Score %") and find(ws, "Accuracy %") and find(ws, "Mistake topic"), f"{days} days: mock analysis columns missing")
        check(find(ws, "Download the admit card") and find(ws, "NOT allowed inside"), f"{days} days: checklist rows missing")
        mocks = [ws.cell(row=9 + d, column=5).value for d in range(days + 1)]
        check(days == 0 or "Mock" in mocks, f"{days} days: no mock scheduled")
        if days == 7:
            check(all(str(ws.cell(row=r, column=3).value).startswith("Light revision") for r in (14, 15)), "7 days: last 2 days before exam are light revision")
            check(str(ws["D16"].value or "") == "" and "R1:" in str(ws["D11"].value), "7 days: 1-3-7 revision references")
        if days == 30:
            sy, top = wb["Syllabus"], {}
            r = 5
            while sy[f"B{r}"].value:
                top[sy[f"B{r}"].value] = r; r += 1
            ga = [n for n in top if n.split(':')[0] in ('Verbal aptitude', 'Quantitative aptitude', 'Analytical aptitude', 'Spatial aptitude')]
            sy[f"C{top[ga[0]]}"] = "Done"                                              # strongest weight, now done → drops
            sy[f"I{top['Turing machines and undecidability']}"] = 1                   # low confidence → above its peers
            m = find(ws, "Score %").row + 1
            ws[f"C{m}"], ws[f"D{m}"], ws[f"F{m}"], ws[f"G{m}"] = 60, 100, 50, 40
            src = pathlib.Path(tmp) / "g30pro-filled.xlsx"; wb.save(src)
            v = recalc(src, tmp)["Final Stretch"]
            rank = [v.cell(row=r, column=14).value for r in range(9, 9 + len(top))]
            check(v["B5"].value == 30, f"GATE 30 days: days left {v['B5'].value}")
            check(rank[-1] == ga[0] and len(set(rank)) == len(top), f"GATE weak-first rank: done topic must drop to last: {rank[:2]} … {rank[-1]}")
            check(rank.index("Turing machines and undecidability") < rank.index("Regular expressions and finite automata"), "confidence 1 should rank higher")
            check(v["B6"].value and v["B6"].value == v["C9"].value, f"today's plan {v['B6'].value!r}")
            check(v[f"E{m}"].value == 60 and v[f"H{m}"].value == 80, f"mock % / accuracy {v[f'E{m}'].value} {v[f'H{m}'].value}")
            for row in v.iter_rows():
                for c in row:
                    if isinstance(c.value, str) and c.value.startswith("#"):
                        check(False, f"GATE Final Stretch error {c.value} at {c.coordinate}")
    # exam over: a sheet built earlier shows "Exam over" once TODAY() passes the exam
    from openpyxl import Workbook
    wb = Workbook(); wb.active.title = "Start"; s2 = wb.create_sheet("Syllabus")
    for r in range(5, 9):
        s2[f"D{r}"] = "Not started"
    B.final_stretch(wb, "Test", GATE, GATE - dt.timedelta(days=3), [(f"T{r}", 1, f"Syllabus!D{r}", None) for r in range(5, 9)], "DATE(2027,2,8)")
    src = pathlib.Path(tmp) / "over.xlsx"; wb.save(src)
    v = recalc(src, tmp)["Final Stretch"]
    check(str(v["B5"].value).startswith("Exam over"), f"after the exam B5 should say Exam over, got {v['B5'].value!r}")
    check(not v["B6"].value, "after the exam there is no plan for today")
    print("Final Stretch: GATE 120/90/30/7/0/passed checked")

print("FAIL\n" + "\n".join(fails) if fails else f"PASS: {len(exams)} kits")
sys.exit(1 if fails else 0)
