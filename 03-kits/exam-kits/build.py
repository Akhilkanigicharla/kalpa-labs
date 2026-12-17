#!/usr/bin/env python3
"""
A159: one engine for every Kalpa exam kit (Akhil, 6 Nov 2026: AP + Telangana state exams, teachers, banks, central government).
Reads exams/<id>.json and writes one Google-Sheets-ready .xlsx per exam:
  Start     : exam date (you type it), days left, syllabus % done, revisions due today, study days in the last 7 days
  Syllabus  : every topic with status, last studied, revisions done, next revision (spaced 1/3/7/21 days), resource link, notes
  Daily log : date, hours, what you studied, mock score
  Mocks     : date, paper, score, max, %
  Dates     : official dates you copy from the notice (notification, apply, admit card, exam, key, result) with days left
  Sources   : official site and the syllabus sources checked
Only Sheets-portable functions. Same look as the GATE kit (Kalpa palette).

  python3 03-kits/exam-kits/build.py [--outdir 03-kits/products] [--today 2026-11-06] [--only ssc-cgl]
"""
import argparse, datetime as dt, json, pathlib
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

HERE = pathlib.Path(__file__).resolve().parent
HERO, GOLD, INK, MUTED, OK, BAD = "1D3A25", "C38E12", "1E2A1F", "5A6152", "2C7A43", "B13A2D"
INPUT = PatternFill("solid", fgColor="FFF6DD"); HEAD = PatternFill("solid", fgColor=HERO); BAND = PatternFill("solid", fgColor="E9E3D3")
thin = Side(style="thin", color="DCD5C3"); BOX = Border(top=thin, bottom=thin, left=thin, right=thin)
STATUSES = ["Not started", "Learning", "Done"]
LOG_ROWS, MOCK_ROWS = 200, 60
DATE_EVENTS = ["Notification out", "Apply from", "Last date to apply", "Admit card", "Exam (prelims / tier 1 / paper)", "Answer key", "Result", "Next stage exam"]
# Telugu labels for AP/TG kits (reviewed by Claude for Akhil, C64, 6 Nov 2026).
TE = {"date": "మీ పరీక్ష తేదీ", "left": "మిగిలిన రోజులు", "done": "సిలబస్ పూర్తయింది %", "due": "ఈరోజు చేయాల్సిన రివిజన్లు", "week": "గత 7 రోజుల్లో చదివిన రోజులు"}


def load_exams(only=None):
    out = []
    for p in sorted((HERE / "exams").glob("*.json")):
        e = json.loads(p.read_text(encoding="utf-8"))
        if not only or e["id"] == only:
            out.append(e)
    return out


def topics(exam):
    return [(p["name"], s["name"], t) for p in exam["papers"] for s in p["sections"] for t in s["topics"]]


def today_ref(pinned):
    return f"DATE({pinned.year},{pinned.month},{pinned.day})" if pinned else "TODAY()"


def head(ws, title, sub, width):
    ws.sheet_view.showGridLines = False
    ws["A1"] = title; ws["A1"].font = Font(bold=True, size=15, color="FFFFFF"); ws["A1"].fill = HEAD
    ws["A2"] = sub; ws["A2"].font = Font(italic=True, size=9, color=MUTED)
    for c in range(2, width + 1):
        ws.cell(row=1, column=c).fill = HEAD


def cols(ws, row, names, widths):
    for i, (n, w) in enumerate(zip(names, widths), start=1):
        c = ws.cell(row=row, column=i, value=n)
        c.font = Font(bold=True, color=INK); c.fill = BAND; c.border = BOX; c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[c.column_letter].width = w


def build(exam, out, pinned=None):
    T = today_ref(pinned)
    te = "te" in exam.get("languages", [])
    rows = topics(exam)
    n = len(rows); first, last = 5, 4 + n
    wb = Workbook()

    # Syllabus first (Start refers to it)
    sy = wb.active; sy.title = "Syllabus"
    head(sy, exam.get("syllabus_title") or f"{exam['name']}: syllabus tracker", "Yellow cells are yours. Next revision follows 1 → 3 → 7 → 21 days. Red = revise today.", 9)
    cols(sy, 4, ["Paper", "Section", "Topic", "Status", "Last studied", "Revisions done", "Next revision", "Video / free resource link", "Notes"],
         [26, 30, 52, 13, 13, 11, 14, 34, 24])
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUSES) + '"', allow_blank=False); sy.add_data_validation(dv)
    for i, (paper, section, topic) in enumerate(rows):
        r = first + i
        sy.cell(row=r, column=1, value=paper); sy.cell(row=r, column=2, value=section); sy.cell(row=r, column=3, value=topic)
        sy.cell(row=r, column=4, value="Not started").fill = INPUT; dv.add(f"D{r}")
        sy.cell(row=r, column=5).fill = INPUT; sy.cell(row=r, column=5).number_format = "dd-mmm-yyyy"
        sy.cell(row=r, column=6, value=0).fill = INPUT
        sy.cell(row=r, column=7, value=f'=IF(E{r}="","",E{r}+CHOOSE(MIN(N(F{r}),3)+1,1,3,7,21))').number_format = "dd-mmm-yyyy"
        vid = exam.get("topic_videos", {}).get(topic)
        if vid:
            sy.cell(row=r, column=8, value=link(vid["url"], "▶ " + vid["channel"])).font = Font(color=HERO, underline="single")
        else:
            sy.cell(row=r, column=8).fill = INPUT
        sy.cell(row=r, column=9).fill = INPUT
        for c in range(1, 10):
            sy.cell(row=r, column=c).border = BOX; sy.cell(row=r, column=c).alignment = Alignment(wrap_text=True, vertical="top")
    rng = f"A{first}:I{last}"
    sy.conditional_formatting.add(rng, FormulaRule(formula=[f'$D{first}="Done"'], fill=PatternFill("solid", fgColor="DDEFD9")))
    sy.conditional_formatting.add(rng, FormulaRule(formula=[f'AND($G{first}<>"",$G{first}<={T},$D{first}<>"Not started")'], font=Font(color=BAD, bold=True)))
    sy.freeze_panes = "D5"

    # Start (dashboard)
    st = wb.create_sheet("Start", 0)
    head(st, f"Kalpa Exam Kit · {exam['name']}" + (f" · {exam['name_te']}" if te else ""), f"{exam['family']} · {exam['body']} · official site: {exam['official_url']}", 3)
    st.column_dimensions["A"].width = 44; st.column_dimensions["B"].width = 20; st.column_dimensions["C"].width = 60
    lines = [
        ("Your exam date (type it)" + (f" / {TE['date']}" if te else ""), None, "Copy it from the official notice. Everything below counts down to it."),
        ("Days left" + (f" / {TE['left']}" if te else ""), f'=IF(B4="","",MAX(0,B4-{T}))', ""),
        ("Topics in the syllabus", f"=COUNTA(Syllabus!C{first}:C{last})", ""),
        ("Topics done", f'=COUNTIF(Syllabus!D{first}:D{last},"Done")', ""),
        ("Syllabus done %" + (f" / {TE['done']}" if te else ""), "=IF(B6=0,0,ROUND(B7/B6*100,0))", ""),
        ("Revisions due today" + (f" / {TE['due']}" if te else ""), f'=COUNTIFS(Syllabus!G{first}:G{last},"<="&{T},Syllabus!D{first}:D{last},"<>Not started")', "Red rows in Syllabus"),
        ("Study days in the last 7" + (f" / {TE['week']}" if te else ""), f"=COUNTIFS('Daily log'!A5:A{4+LOG_ROWS},\">=\"&({T}-6),'Daily log'!A5:A{4+LOG_ROWS},\"<=\"&{T},'Daily log'!B5:B{4+LOG_ROWS},\">0\")", "Aim for 6 of 7"),
        ("Topics needed per day to finish 10 days early", '=IF(OR(B4="",B5=""),"",IF(B5<=10,B6-B7,ROUND((B6-B7)/(B5-10),1)))', ""),
        ("Best mock %", f"=IF(COUNT(Mocks!E5:E{4+MOCK_ROWS})=0,\"\",MAX(Mocks!E5:E{4+MOCK_ROWS}))", ""),
    ]
    for i, (label, formula, note) in enumerate(lines):
        r = 4 + i
        st.cell(row=r, column=1, value=label).font = Font(bold=True, color=INK)
        c = st.cell(row=r, column=2, value=formula)
        if formula is None:
            c.fill = INPUT; c.number_format = "dd-mmm-yyyy"
        st.cell(row=r, column=3, value=note).font = Font(size=9, color=MUTED)
        for col in (1, 2, 3):
            st.cell(row=r, column=col).border = BOX
    st["A15"] = "Exam pattern"; st["A15"].font = Font(bold=True, color=HERO)
    st["A16"] = exam["pattern"]; st["A16"].alignment = Alignment(wrap_text=True); st.merge_cells("A16:C17"); st.row_dimensions[16].height = 45
    st["A19"] = "Not affiliated with the exam body. Always confirm dates and syllabus on the official site."; st["A19"].font = Font(italic=True, size=9, color=MUTED)

    # Daily log
    lg = wb.create_sheet("Daily log")
    head(lg, "Daily log", "One row per day. Hours > 0 counts as a study day.", 4)
    cols(lg, 4, ["Date", "Hours", "What I studied", "Mock score (if any)"], [14, 9, 60, 16])
    for r in range(5, 5 + LOG_ROWS):
        for c in range(1, 5):
            lg.cell(row=r, column=c).fill = INPUT; lg.cell(row=r, column=c).border = BOX
        lg.cell(row=r, column=1).number_format = "dd-mmm-yyyy"

    # Mocks
    mk = wb.create_sheet("Mocks")
    head(mk, "Mock tests", "Use any free or paid mock. % is worked out for you.", 5)
    cols(mk, 4, ["Date", "Paper / mock name", "Score", "Max marks", "%"], [14, 34, 10, 11, 9])
    for r in range(5, 5 + MOCK_ROWS):
        for c in range(1, 5):
            mk.cell(row=r, column=c).fill = INPUT; mk.cell(row=r, column=c).border = BOX
        mk.cell(row=r, column=1).number_format = "dd-mmm-yyyy"
        mk.cell(row=r, column=5, value=f'=IF(OR(C{r}="",N(D{r})=0),"",ROUND(C{r}/D{r}*100,1))').border = BOX
    if exam.get("target_pct"):  # red below the target score, green at or above it
        tp, er = exam["target_pct"], f"E5:E{4 + MOCK_ROWS}"
        mk["A3"] = exam.get("target_note", f"Target: {tp}% in every mock."); mk["A3"].font = Font(bold=True, color=HERO)
        mk["A3"].alignment = Alignment(wrap_text=True, vertical="top"); mk.merge_cells("A3:E3"); mk.row_dimensions[3].height = 30
        mk.conditional_formatting.add(er, FormulaRule(formula=[f'AND(ISNUMBER(E5),E5<{tp})'], font=Font(color=BAD, bold=True)))
        mk.conditional_formatting.add(er, FormulaRule(formula=[f'AND(ISNUMBER(E5),E5>={tp})'], font=Font(color=OK, bold=True)))

    # Mistake Notebook: every wrong answer is retried on day 1, 3 and 7 until you get it right
    mi = wb.create_sheet("Mistakes")
    head(mi, "Mistake notebook" + (" · తప్పుల పుస్తకం" if te else ""),
         "Every wrong answer goes here. Retry it WITHOUT looking on each of the 3 dates shown. Red = a retry is due today, or all 3 retries are over and you still have not got it. Type Yes when you get it right.", 9)
    cols(mi, 4, ["Date", "Topic", "What I got wrong (short)", "Right answer, in my own words", "Why I got it wrong", "Retry 1", "Retry 2", "Retry 3", "Got it now?"],
         [13, 34, 40, 40, 22, 11, 11, 11, 11])
    tdv = DataValidation(type="list", formula1=f"Syllabus!$C${first}:$C${last}", allow_blank=True); mi.add_data_validation(tdv)
    why = DataValidation(type="list", formula1='"Did not know,Forgot,Misread question,Silly slip,Ran out of time"', allow_blank=True); mi.add_data_validation(why)
    yes = DataValidation(type="list", formula1='"Yes,No"', allow_blank=True); mi.add_data_validation(yes)
    for r in range(5, 5 + LOG_ROWS):
        for c in range(1, 10):
            mi.cell(row=r, column=c).border = BOX
            if c not in (6, 7, 8):
                mi.cell(row=r, column=c).fill = INPUT
        mi.cell(row=r, column=1).number_format = "dd-mmm-yyyy"
        for c, d in ((6, 1), (7, 3), (8, 7)):
            mi.cell(row=r, column=c, value=f'=IF(A{r}="","",A{r}+{d})').number_format = "dd-mmm"
        tdv.add(f"B{r}"); why.add(f"E{r}"); yes.add(f"I{r}")
    mi.conditional_formatting.add(f"A5:I{4 + LOG_ROWS}", FormulaRule(formula=[f'AND($A5<>"",$I5<>"Yes",OR($F5={T},$G5={T},$H5={T},$H5<{T}))'], font=Font(color=BAD, bold=True)))

    # Dates & alerts
    dt_ = wb.create_sheet("Dates")
    head(dt_, "Official dates", f"Copy each date from the official notice on {exam['official_url']}. Days left updates itself.", 4)
    cols(dt_, 4, ["Event", "Date", "Days left", "Official notice link"], [34, 14, 11, 50])
    for i, ev in enumerate(DATE_EVENTS):
        r = 5 + i
        dt_.cell(row=r, column=1, value=ev).border = BOX
        c = dt_.cell(row=r, column=2); c.fill = INPUT; c.border = BOX; c.number_format = "dd-mmm-yyyy"
        dt_.cell(row=r, column=3, value=f'=IF(B{r}="","",IF(B{r}<{T},"over",B{r}-{T}))').border = BOX
        d = dt_.cell(row=r, column=4, value=exam["official_url"]); d.fill = INPUT; d.border = BOX
    dt_.conditional_formatting.add("A5:D12", FormulaRule(formula=[f'AND(ISNUMBER($C5),$C5<=7)'], font=Font(color=BAD, bold=True)))

    # Final Stretch (A365): only when the exam is 0-90 days away
    day = pinned or dt.date.today()
    on = dt.date.fromisoformat(exam["exam_date"]) if exam.get("exam_date") else exam_date(exam["id"], day)
    sec = {(p["name"], s["name"]): round(N(s.get("marks")) / len(s["topics"]), 2) or 1 for p in exam["papers"] for s in p["sections"]}
    final_stretch(wb, exam["name"], on, day, [(t, sec[(p, s)], f"Syllabus!D{first + i}", None) for i, (p, s, t) in enumerate(rows)], T, te)

    # Sources
    resources_sheet(wb, exam)
    text_sheet(wb, "Exam day", "The last 7 days and the exam itself, step by step.", EXAM_DAY, ("When", "Do this"))
    text_sheet(wb, "Mind", "How to keep going: short rules from learning research.", MIND, ("When", "What works"))

    so = wb.create_sheet("Sources")
    head(so, "Sources", f"Syllabus checked on {exam['checked']}. Official site wins if anything differs.", 2)
    cols(so, 4, ["No.", "Source"], [5, 90])
    for i, s in enumerate(exam["sources"], start=1):
        so.cell(row=4 + i, column=1, value=i); so.cell(row=4 + i, column=2, value=s)

    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out


def link(url, text):
    """Sheets/Excel/LibreOffice-portable clickable link (quotes escaped)."""
    return '=HYPERLINK("%s","%s")' % (url.replace('"', ''), text.replace('"', "'")[:90])


EXAM_DAY = [
    ("7 days before", "Download the admit card from the official site. Check name, photo, centre address. Print 2 copies."),
    ("7 days before", "Visit or map the centre: travel time + 45 minutes spare. Know the reporting time printed on the card."),
    ("3 days before", "Stop new topics. Only revise your Notes column and red rows in Syllabus. One last full mock at the real exam time."),
    ("Night before", "Bag: admit card, original photo ID (same as in the form), 2 passport photos, pen if allowed, water. No phone inside."),
    ("Night before", "Sleep 7–8 hours. Sleep after study is when memory is saved; an all-nighter costs more marks than it adds."),
    ("Morning", "Light breakfast, leave early. Read the instructions sheet fully before the timer starts."),
    ("In the hall", "First pass: answer what you know fast. Mark the rest. Second pass: the marked ones. Never fight one question for more than 2 minutes."),
    ("In the hall", "Negative marking? Check the official rule. With 4 options and a penalty of 1/3 mark or less, guess once you can rule out even one option. No negative marking? Answer every question."),
    ("After", "Note your answers right after the exam; compare with the official answer key when the exam body publishes it. Raise objections only inside the window."),
]

MIND = [
    ("Can't start today?", "2-minute rule: open the Syllabus, pick one red or yellow row, study it for just 2 minutes. Starting is the hard part; most people keep going."),
    ("Make it automatic", "Write one if-then line and keep it: 'If it is 7 pm, then I study 2 topics.' Plans tied to a time and place are kept far more often (Gollwitzer 1999)."),
    ("Re-reading feels good but tests work", "Close the book and recall, then check. Mocks, past questions and self-quizzing beat re-reading (Roediger & Karpicke 2006)."),
    ("Forgetting is normal", "Next revision follows 1 → 3 → 7 → 21 days, each gap longer than the last (our schedule). Research shows spaced revision keeps facts longer than cramming (Cepeda et al. 2006)."),
    ("Mix topics", "In the practice phase do mixed sets, not one chapter at a time. Harder now, better on exam day (Rohrer & Taylor 2007)."),
    ("Bad mock?", "A mock is a list of what to fix, not a verdict on you. Write every wrong answer in the Mistakes sheet with why you got it wrong (silly slip / did not know / ran out of time), fix the top 3, move on."),
    ("Missed a few days?", "Do not try to 'catch up' everything. Restart on the next Monday with the plan (fresh-start effect, Dai et al. 2014) and keep the streak from there."),
    ("Exam nerves", "A racing heart before the exam is your body getting ready. Remind yourself it can help you: students told this scored higher (Jamieson et al. 2010). Saying 'I'm excited' also helped (Brooks 2014). Then breathe in for 4, out for 6, five times."),
    ("Phone", "Phone in another room while studying, or the app timer on. Every notification costs minutes of focus to come back."),
    ("Sleep and food", "7–8 hours of sleep and regular meals are part of the syllabus. Tired brains score lower."),
]


def text_sheet(wb, title, sub, rows, heads):
    ws = wb.create_sheet(title)
    head(ws, title, sub, 2)
    cols(ws, 4, list(heads), [26, 96])
    for i, (a, b) in enumerate(rows):
        r = 5 + i
        ws.cell(row=r, column=1, value=a).font = Font(bold=True, color=INK)
        ws.cell(row=r, column=2, value=b).alignment = Alignment(wrap_text=True, vertical="top")
        for c in (1, 2):
            ws.cell(row=r, column=c).border = BOX
        ws.row_dimensions[r].height = 34
    return ws


def books_link(exam_id, path=None):
    """Plain link to the public book list for this kit (shop/books.json), or None while those pages are not live."""
    cfg = json.loads(pathlib.Path(path or HERE.parent / "shop" / "books.json").read_text(encoding="utf-8"))
    if not cfg.get("live"): return None
    for x, ex in cfg["exams"].items():
        if exam_id in ex.get("kit_ids", []): return f"{cfg['base'].rstrip('/')}/books/{x}/"
    return None


def resources_sheet(wb, exam):
    ws = wb.create_sheet("Resources")
    res = exam.get("resources") or {}
    sub = (f"Links checked on {res['checked']}; sites change, so check again before relying on them. Free tiers may ask you to sign up. Always trust the official site first."
           if res.get("checked") else "Always trust the official site first. Free tiers of other sites may ask you to sign up.")
    head(ws, f"{exam['name']}: free resources", sub, 3)
    for w, c in zip((34, 60, 30), "ABC"):
        ws.column_dimensions[c].width = w
    r = 4
    def block(title, items, label, extra, fallback=""):
        nonlocal r
        if not items: return   # an empty section is left out, never shown as a bare heading
        ws.cell(row=r, column=1, value=title).font = Font(bold=True, color=HERO, size=12); r += 1
        for it in items:
            ws.cell(row=r, column=1, value=it.get(label, fallback))
            ws.cell(row=r, column=2, value=link(it["url"], it.get("title") or it.get("name"))).font = Font(color=HERO, underline="single")
            ws.cell(row=r, column=3, value=extra(it)).font = Font(size=9, color=MUTED)
            for c in (1, 2, 3):
                ws.cell(row=r, column=c).border = BOX; ws.cell(row=r, column=c).alignment = Alignment(wrap_text=True, vertical="top")
            r += 1
        r += 1
    block("1 · Official (always check here first)", res.get("official", []), "kind", lambda it: "official", "Official")
    block("2 · Free mock tests", res.get("mocks", []), "kind", lambda it: it.get("note", ""), "Free mock")
    block("3 · Best free YouTube teachers", res.get("channels", []), "subject", lambda it: it.get("lang", ""))
    bl = books_link(exam["id"])
    if bl:  # plain link to our own public page; Amazon.in allows no affiliate links inside a document (shop/build_books.py)
        block("4 · Books worth buying", [{"url": bl, "title": "Our short book list for this exam (opens our website)"}], "kind", lambda it: "our website", "Book list")
    ws.cell(row=r, column=1, value="How to use this kit").font = Font(bold=True, color=HERO, size=12); r += 1
    for line in (("Learn: watch the ▶ video for a topic in Syllabus, then solve 20 questions on it the same day." if res.get("channels")
                  else "Learn: study one Syllabus topic from your book, then solve 20 questions on it the same day."),
                 ("Practise: one free mock a week from the list above; log it in Mocks with your mistakes." if res.get("mocks")
                  else "Practise: one free mock or one previous paper a week; log it in Mocks with your mistakes."),
                 "Revise: red rows in Syllabus are due today. Exam day sheet tells you the last 7 days."):
        ws.cell(row=r, column=1, value="•"); ws.cell(row=r, column=2, value=line).alignment = Alignment(wrap_text=True); r += 1
    return ws


def N(v):
    return v if isinstance(v, (int, float)) else 0


STRETCH = 90  # days before the exam when the Final Stretch sheet appears
# Telugu labels in the C64 style ("English / తెలుగు"). A365, written by Claude 4 Dec 2026: Akhil to read once.
FS = {"title": ("Final Stretch", "చివరి దశ"), "date": ("Exam date (change it to the date on your admit card)", "పరీక్ష తేదీ"),
      "left": ("Days left", "మిగిలిన రోజులు"), "today": ("Today's plan", "ఈరోజు ప్లాన్"),
      "plan": ("Day-by-day plan: weak and high-weight topics first", "రోజువారీ ప్లాన్: బలహీన, ఎక్కువ మార్కుల టాపిక్‌లు ముందు"),
      "mocks": ("Mock tests: write every mistake against its topic", "మాక్ టెస్టులు: ప్రతి తప్పును దాని టాపిక్‌తో రాయండి"),
      "check": ("Exam week and exam day checklist", "పరీక్ష వారం, పరీక్ష రోజు చెక్‌లిస్ట్"),
      "rank": ("Priority now (updates as you mark topics)", "ఇప్పటి ప్రాధాన్యత"),
      "over": ("Exam over: check the answer key and result dates", "పరీక్ష అయిపోయింది"),
      "examday": ("EXAM DAY: follow the checklist below", "పరీక్ష రోజు"),
      "light": ("Light revision only: your Notes and red rows, sleep early", "తేలికపాటి రివిజన్ మాత్రమే"),
      "mixed": ("Mixed practice: previous papers + fix last mock's mistakes", "మిశ్రమ ప్రాక్టీస్"),
      "mock": ("Mock", "మాక్")}
CHECKLIST = [
    ("7 days before", "Download the admit card from the official site. Check name, photo, centre, session and reporting time. Print 2 copies.", "అడ్మిట్ కార్డు"),
    ("7 days before", "Visit or map the centre. Plan to arrive well before the reporting time printed on the admit card.", "పరీక్ష కేంద్రం"),
    ("3 days before", "No new topics. Revise Notes and red rows. One full mock at the real exam time.", "కొత్త టాపిక్‌లు వద్దు"),
    ("Night before", "Bag: admit card, the ORIGINAL photo ID named in your application, only the items the admit card allows.", "ఒరిజినల్ ఫోటో ఐడీ"),
    ("Exam day", "Reach before the reporting time. Phone, watch and any electronics stay outside. Read the instructions before you start.", "రిపోర్టింగ్ సమయం"),
]


def exam_date(exam_id, today, path=None):
    """Next official exam date for a kit: rows in dates.json whose event starts with 'Exam'. None if none is left."""
    rows = json.loads(pathlib.Path(path or HERE / "dates.json").read_text(encoding="utf-8"))
    return min((d for r in rows if r["exam"] == exam_id and r["event"].startswith("Exam")
                for d in [dt.date.fromisoformat(r["date"])] if d >= today), default=None)


def final_stretch(wb, name, on, today, items, T, te=True, extra=()):
    """A365 'Final Stretch' sheet when 0 <= days to `on` <= 90. items = (topic, weight, status cell, confidence cell or None).
    Priority = weight x weakness (Not started 3, Learning 2, Done 0.5; confidence 1-5 overrides when typed), worked out live with
    LARGE/INDEX/MATCH so it re-orders as the student marks topics. Returns the sheet or None."""
    if on is None or not 0 <= (on - today).days <= STRETCH:
        return None
    L = (lambda k: f"{FS[k][0]} / {FS[k][1]}") if te else (lambda k: FS[k][0])
    days, n = (on - today).days, len(items)
    ws = wb.create_sheet("Final Stretch", 1)
    head(ws, f"{L('title')} · {name}", f"Built {today:%d %b %Y} with {on:%d %b %Y} as the exam date: change it to the date on your admit card. Yellow cells are yours. Topic order follows marks and your Status.", 11)
    for c, w in zip("ABCDEFGHIJKLMN", (14, 10, 40, 40, 9, 9, 9, 10, 10, 9, 30, 3, 5, 44)):
        ws.column_dimensions[c].width = w
    ws["A4"], ws["B4"] = L("date"), on; ws["B4"].fill = INPUT; ws["B4"].number_format = "dd-mmm-yyyy"
    ws["A5"], ws["B5"] = L("left"), f'=IF({T}>B4,"{L("over")}",B4-{T})'
    ws["B5"].font = Font(bold=True, size=14, color=BAD)
    # helper block (hidden columns O:R): topic, weight, live status, priority score; then the live rank list in M:N
    h0, h1 = 9, 8 + n
    for i, (topic, w, st, cf) in enumerate(items):
        r = h0 + i
        weak = f'IF({st}="Learning",2,3)' if not cf else f'IF(N({cf})>0,6-N({cf}),IF({st}="Learning",2,3))'
        ws.cell(row=r, column=15, value=topic); ws.cell(row=r, column=16, value=w); ws.cell(row=r, column=17, value=f"={st}")
        ws.cell(row=r, column=18, value=f'=P{r}*IF(Q{r}="Done",0.5,{weak})+{(n - i) / 1e6}')
        ws.cell(row=r, column=13, value=i + 1)
        ws.cell(row=r, column=14, value=f"=INDEX($O${h0}:$O${h1},MATCH(LARGE($R${h0}:$R${h1},M{r}),$R${h0}:$R${h1},0))")
    for c in "OPQR":
        ws.column_dimensions[c].hidden = True
    cols_at(ws, 8, 13, ["Rank", L("rank")])
    # day-by-day plan
    cols_at(ws, 8, 1, ["Date", L("left"), L("plan"), "Revise (1-3-7 days)", L("mock"), "Done ✓"])
    reserve = 2 if days >= 7 else 0
    study = [d for d in range(days + 1) if days - d > reserve]
    per = min(3, -(-n // len(study))) if study and n else 0
    mocks = [d for d in range(days + 1) if (days - d >= 21 and (days - d) % 7 == 0) or (3 <= days - d < 21 and (days - d) % 3 == 0)]
    if not mocks and days >= 1:
        mocks = [0 if days < 3 else days - 3]
    k, slots = 0, {}
    for d in range(days + 1):
        r, left = h0 + d, days - d
        ws.cell(row=r, column=1, value=today + dt.timedelta(days=d)).number_format = "ddd dd-mmm"
        ws.cell(row=r, column=2, value=left)
        if left == 0:
            txt = L("examday")
        elif d in study and k < n:
            slots[d] = [h0 + j for j in range(k, min(k + per, n))]; k += per
            txt = "=" + '&" · "&'.join(f"N{x}" for x in slots[d])
        else:
            txt = L("light") if left <= reserve else L("mixed")
        ws.cell(row=r, column=3, value=txt)
        back = [f'"R{g}: "&C{r - g}' for g in (1, 3, 7) if d - g in slots and left > 0]
        ws.cell(row=r, column=4, value="=" + '&" | "&'.join(back) if back else "")
        ws.cell(row=r, column=5, value=FS["mock"][0] if d in mocks else "")
        ws.cell(row=r, column=6).fill = INPUT
        for c in range(1, 7):
            ws.cell(row=r, column=c).border = BOX; ws.cell(row=r, column=c).alignment = Alignment(wrap_text=True, vertical="top")
    last = h0 + days
    ws["A6"] = L("today")
    ws["B6"] = f'=IFERROR(INDEX(C{h0}:C{last},MATCH({T},A{h0}:A{last},0)),"")'
    ws.merge_cells("B6:D6"); ws["B6"].alignment = Alignment(wrap_text=True)
    for r in (4, 5, 6):
        ws.cell(row=r, column=1).font = Font(bold=True, color=INK)
    ws.conditional_formatting.add(f"A{h0}:F{last}", FormulaRule(formula=[f"$A{h0}={T}"], fill=PatternFill("solid", fgColor="FCE7B2")))
    if k < n:
        ws.cell(row=last + 1, column=3, value=f"Topics ranked {k + 1}-{n}: revise from your Notes only; there are not enough days for all of them.").font = Font(size=9, color=MUTED)
    # mock schedule + analysis
    m0 = last + 3
    ws.cell(row=m0, column=1, value=L("mocks")).font = Font(bold=True, color=HERO, size=12)
    names = ["Date", "Mock name", "Score", "Max", "Score %", "Attempted", "Correct", "Accuracy %", "Time used (min)", "Mistakes", "Mistake topic"]
    cols_at(ws, m0 + 1, 1, names)
    dv = DataValidation(type="list", formula1=f"$O${h0}:$O${h1}", allow_blank=True); ws.add_data_validation(dv)
    for j, d in enumerate(mocks + [None] * 4):
        r = m0 + 2 + j
        for c in range(1, 12):
            ws.cell(row=r, column=c).border = BOX
            if c not in (5, 8):
                ws.cell(row=r, column=c).fill = INPUT
        if d is not None:
            ws.cell(row=r, column=1, value=today + dt.timedelta(days=d))
        ws.cell(row=r, column=1).number_format = "dd-mmm"
        ws.cell(row=r, column=5, value=f'=IF(OR(C{r}="",N(D{r})=0),"",ROUND(C{r}/D{r}*100,1))')
        ws.cell(row=r, column=8, value=f'=IF(N(F{r})=0,"",ROUND(G{r}/F{r}*100,1))')
        dv.add(f"K{r}")
    # checklist
    c0 = m0 + 2 + len(mocks) + 4 + 1
    ws.cell(row=c0, column=1, value=L("check")).font = Font(bold=True, color=HERO, size=12)
    cols_at(ws, c0 + 1, 1, ["When", "", "Do this", "", "", "Done ✓"])
    for j, (when, what, tel) in enumerate(list(CHECKLIST) + list(extra)):
        r = c0 + 2 + j
        ws.cell(row=r, column=1, value=when).font = Font(bold=True, color=INK)
        ws.cell(row=r, column=3, value=what + (f" ({tel})" if te and tel else "")).alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5); ws.row_dimensions[r].height = 32
        ws.cell(row=r, column=6).fill = INPUT
        for c in (1, 3, 6):
            ws.cell(row=r, column=c).border = BOX
    ws.freeze_panes = "A9"
    return ws


def cols_at(ws, row, col, names):
    for i, nme in enumerate(names):
        c = ws.cell(row=row, column=col + i, value=nme)
        c.font = Font(bold=True, color=INK); c.fill = BAND; c.border = BOX; c.alignment = Alignment(wrap_text=True, vertical="center")


def filename(exam):
    return f"Kalpa-Exam-Kit-{exam['id']}.xlsx"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=str(HERE.parent / "products"))
    ap.add_argument("--today"); ap.add_argument("--only")
    a = ap.parse_args()
    pinned = dt.date.fromisoformat(a.today) if a.today else None
    for e in load_exams(a.only):
        p = build(e, pathlib.Path(a.outdir) / filename(e), pinned)
        print(f"{e['id']}: {len(topics(e))} topics → {p}")


if __name__ == "__main__":
    main()
