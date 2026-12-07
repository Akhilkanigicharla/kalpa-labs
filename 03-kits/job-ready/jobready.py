#!/usr/bin/env python3
"""Job-Ready Kit (A140): paste a job post + your profile -> fit score, tailored CV,
cover letter, 20 interview questions and a 4-week skill-gap plan, in English or Telugu.

Method adapted from ai-job-search (MIT, (c) 2026 Mads Lorentzen,
00-hq/vendor/ai-job-search/job-application-assistant/04-job-evaluation.md):
weights 30/25/15/30, location pass/fail, thresholds 75/60/45/30.
Rule-based, no network, no AI call. Nothing is saved unless --out is given (DPDP:
the user's CV stays on the user's side).

  python3 jobready.py --job post.txt --profile me.json [--lang te] [--out folder]
"""
import argparse, html, json, re, sys
from pathlib import Path

MAX_JOB = 20_000  # characters read from a pasted post; the rest is ignored

# canonical skill -> spellings seen in Indian job posts (lower case)
SKILLS = {
    "Python": ["python"], "Java": ["java"], "C++": ["c++", "cpp"], "C": ["c programming", "c language"],
    "JavaScript": ["javascript", "js"], "TypeScript": ["typescript"], "React": ["react", "reactjs", "react.js"],
    "Node.js": ["node.js", "nodejs", "node"], "HTML": ["html", "html5"], "CSS": ["css", "css3"],
    "SQL": ["sql", "mysql", "postgresql", "postgres"], "Excel": ["excel", "ms excel", "advanced excel", "spreadsheets"],
    "Power BI": ["power bi", "powerbi"], "Tableau": ["tableau"], "Git": ["git", "github"], "Linux": ["linux"],
    "AWS": ["aws", "amazon web services"], "Docker": ["docker"], "Machine learning": ["machine learning", "ml"],
    "Data analysis": ["data analysis", "data analytics", "analytics"], "Selenium": ["selenium"],
    "Manual testing": ["manual testing", "test cases"], "Spring Boot": ["spring boot", "spring"],
    "Tally": ["tally", "tally erp", "tally prime"], "GST": ["gst"], "Accounting": ["accounting", "bookkeeping", "accounts"],
    "MS Office": ["ms office", "microsoft office", "ms word", "powerpoint"], "AutoCAD": ["autocad"],
    "Sales": ["sales", "selling"], "Customer service": ["customer service", "customer support", "customer handling"],
    "English": ["english"], "Telugu": ["telugu"], "Hindi": ["hindi"],
    "CRM": ["crm", "zoho crm", "hubspot", "salesforce"], "JIRA": ["jira"], "API testing": ["api testing", "postman"],
}
SOFT = {
    "Communication": ["communication"], "Teamwork": ["teamwork", "team player", "team work"],
    "Problem solving": ["problem solving", "problem-solving"], "Leadership": ["leadership"],
    "Time management": ["time management", "deadlines"], "Learning attitude": ["willingness to learn", "quick learner", "eager to learn"],
}
NICE_HEAD = re.compile(r"(nice to have|good to have|preferred|bonus|plus|desirable)", re.I)
MUST_HEAD = re.compile(r"(requirements?|required|must have|qualifications?|skills|eligibility|what we need)", re.I)
YEARS = re.compile(r"(\d{1,2})\s*(?:\+|-\s*\d{1,2})?\s*(?:years?|yrs?)", re.I)
FRESHER = re.compile(r"\b(fresher|freshers|entry[- ]level|0\s*-\s*1\s*(?:years?|yrs?))\b", re.I)


def clean(text):
    """Pasted text may be HTML, emoji or huge: strip tags, unescape, cap length."""
    text = str(text or "")[:MAX_JOB]
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text)  # free models and Word paste odd dashes and spaces
    text = re.sub(r"[\u00a0\u2000-\u200a\u202f\u205f\u3000]", " ", text)
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<(br|/p|/li|/h\d|/div|li)\b[^>]*>", "\n", text, flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", " ", text))


def _find(vocab, text):
    low = " " + text.lower() + " "
    out = []
    for name, spells in vocab.items():
        for s in spells:
            if re.search(r"(?<![a-z0-9+#.])" + re.escape(s) + r"(?![a-z0-9+#])", low):
                out.append(name); break
    return out


def parse_job(text):
    text = clean(text)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    title = lines[0][:120] if lines else "the role"
    company = ""
    m = re.search(r"(?:company|employer)\s*[:\-]\s*(.+)", text, re.I) or re.search(r"\bat\s+([A-Z][\w&.\- ]{1,60})", lines[0] if lines else "")
    if m: company = m.group(1).strip().splitlines()[0][:60]
    loc = ""
    m = re.search(r"(?:location|city)\s*[:\-]\s*(.+)", text, re.I)
    if m: loc = m.group(1).strip()[:60]
    must, nice, mode = [], [], "must"
    for l in lines[1:]:
        head = len(l) < 40 and (l.endswith(":") or len(l.split()) <= 4)
        if head and NICE_HEAD.search(l): mode = "nice"
        elif head and MUST_HEAD.search(l): mode = "must"
        (nice if mode == "nice" else must).append(l)
    must_s = _find(SKILLS, "\n".join(must))
    nice_s = [s for s in _find(SKILLS, "\n".join(nice)) if s not in must_s]
    years = 0
    if not FRESHER.search(text):
        ys = [int(y) for y in YEARS.findall(text)]
        years = min(ys) if ys else 0
    return {"title": title, "company": company or "your company", "location": loc,
            "must": must_s, "nice": nice_s, "soft": _find(SOFT, text), "years": years}


def _norm(profile):
    p = dict(profile or {})
    as_list = lambda v: [v] if isinstance(v, str) else list(v or [])
    p["skills"] = _find(SKILLS, " ; ".join(map(str, as_list(p.get("skills")) + as_list(p.get("languages")))))
    p["soft_skills"] = _find(SOFT, " ; ".join(map(str, p.get("soft_skills", []))))
    p["experience_years"] = max(0, float(p.get("experience_years") or 0))
    return p


def fit(profile, job):
    p = _norm(profile)
    have = set(p["skills"])
    must, nice = job["must"], job["nice"]
    if not must and not nice: tech = 50
    elif not must: tech = 100 * len(have & set(nice)) / len(nice)
    else:
        r = len(have & set(must)) / len(must)
        tech = 100 * (0.8 * r + 0.2 * (len(have & set(nice)) / len(nice))) if nice else 100 * r
    need, yrs = job["years"], p["experience_years"]
    exp = 90 if yrs >= need else 65 if need - yrs <= 1 else 45 if need - yrs <= 2 else 25
    proj = {s for pr in p.get("projects", []) for s in _find(SKILLS, " ".join(map(str, pr.get("skills", []))))}
    if proj & set(must + nice): exp = min(100, exp + 10)
    beh = 70 if not job["soft"] else 100 * len(set(p["soft_skills"]) & set(job["soft"])) / len(job["soft"])
    title = job["title"].lower()
    roles = [str(r).lower() for r in p.get("target_roles", [])]
    if any(r and r in title for r in roles): car = 90
    elif any(set(re.findall(r"[a-z]{3,}", r)) & set(re.findall(r"[a-z]{3,}", title)) for r in roles): car = 65
    else: car = 35
    score = round(0.30 * tech + 0.25 * exp + 0.15 * beh + 0.30 * car)
    jl, city = job["location"].lower(), str(p.get("city", "")).lower()
    loc_ok = (not jl or "remote" in jl or "anywhere" in jl or (city and city in jl) or bool(p.get("willing_to_relocate")))
    verdict = ("strong" if score >= 75 else "good" if score >= 60 else "moderate" if score >= 45
               else "weak" if score >= 30 else "poor")
    return {"score": score, "verdict": verdict, "location_ok": loc_ok,
            "parts": {"skills": round(tech), "experience": round(exp), "behaviour": round(beh), "career": round(car)},
            "matched": [s for s in must + nice if s in have],
            "missing": [s for s in must if s not in have] + [s for s in nice if s not in have]}


T = {
 "en": {"fit": "Job fit", "score": "Score", "verdict": "Verdict", "skills": "Skills", "experience": "Experience",
        "behaviour": "Soft skills", "answer": "My answer", "tip": "Tip", "done": "Done?", "step": "Step", "career": "Career match", "matched": "You have", "missing": "Gaps",
        "loc_bad": "Location does not match and you have not said you will relocate. Check before applying.",
        "strong": "Strong fit: apply, tailor everything", "good": "Good fit: apply, cover the gaps in your letter",
        "moderate": "Moderate fit: think it over first", "weak": "Weak fit: skip unless you have a reason",
        "poor": "Poor fit: skip", "cv": "Tailored CV", "letter": "Cover letter", "qs": "20 interview questions",
        "plan": "4-week skill-gap plan", "week": "Week", "none": "None",
        "learn": "Learn the basics of {s} from its official free docs or a free course, 1 hour a day.",
        "build": "Build one small project that uses {s}; put it on GitHub or Google Drive.",
        "add": "Add {s} and the project to your CV.",
        "practice": "Practise all 20 questions aloud, 2 minutes each; ask a friend for a mock interview.",
        "apply": "Apply to 5 similar jobs with this kit; note each reply in your tracker.",
        "note": "Your details stay on your phone or computer. Kalpa does not keep your CV."},
 "te": {"fit": "ఉద్యోగానికి సరిపోవడం", "score": "స్కోరు", "verdict": "ఫలితం", "skills": "నైపుణ్యాలు",
        "experience": "అనుభవం", "behaviour": "మాట్లాడే, కలిసి పనిచేసే నైపుణ్యాలు", "answer": "నా సమాధానం", "tip": "సూచన", "done": "పూర్తయిందా?", "step": "చేయాల్సిన పని", "career": "మీ లక్ష్యానికి సరిపోవడం",
        "matched": "మీ దగ్గర ఉన్నవి", "missing": "నేర్చుకోవాల్సినవి",
        "loc_bad": "ఉద్యోగం ఉన్న ఊరు మీ ఊరు కాదు, మీరు వేరే ఊరికి వెళ్తానని చెప్పలేదు. అప్లై చేసే ముందు ఆలోచించండి.",
        "strong": "బాగా సరిపోతుంది: తప్పకుండా అప్లై చేయండి", "good": "సరిపోతుంది: అప్లై చేయండి, లోటుపాట్లను కవర్ లెటర్‌లో చెప్పండి",
        "moderate": "కొంతవరకు సరిపోతుంది: ముందు ఆలోచించండి", "weak": "తక్కువగా సరిపోతుంది: ప్రత్యేక కారణం లేకపోతే వదిలేయండి",
        "poor": "సరిపోదు: వదిలేయండి", "cv": "ఈ ఉద్యోగానికి తగిన CV", "letter": "కవర్ లెటర్",
        "qs": "20 ఇంటర్వ్యూ ప్రశ్నలు", "plan": "4 వారాల నేర్చుకునే ప్లాన్", "week": "వారం", "none": "ఏమీ లేవు",
        "learn": "{s} బేసిక్స్‌ను దాని అధికారిక ఉచిత డాక్యుమెంట్లు లేదా ఉచిత కోర్సు నుంచి రోజుకు 1 గంట నేర్చుకోండి.",
        "build": "{s} వాడి ఒక చిన్న ప్రాజెక్ట్ చేయండి; దాన్ని GitHub లేదా Google Driveలో పెట్టండి.",
        "add": "{s}ను, ఆ ప్రాజెక్ట్‌ను మీ CVలో చేర్చండి.",
        "practice": "20 ప్రశ్నలకూ పైకి చెప్పి ప్రాక్టీస్ చేయండి, ఒక్కోదానికి 2 నిమిషాలు; ఒక స్నేహితుడితో మాక్ ఇంటర్వ్యూ చేయించుకోండి.",
        "apply": "ఈ కిట్‌తో ఇలాంటి 5 ఉద్యోగాలకు అప్లై చేయండి; ప్రతి జవాబును మీ ట్రాకర్‌లో రాసుకోండి.",
        "note": "మీ వివరాలు మీ ఫోన్ లేదా కంప్యూటర్‌లోనే ఉంటాయి. కల్ప మీ CVని దాచుకోదు."},
}

# 20 questions: English (interviews in India are in English); tips adapted from K015 draft.
QS = [
 ("Tell me about yourself.", "1 minute: studies, 2 best things you did, why this role."),
 ("Why do you want to work at {company}?", "Name 2 real things from their website and link one to your own goal."),
 ("What are your greatest strengths?", "Pick 2 that match the job, with one example each."),
 ("What is your biggest weakness?", "A real but small one, and what you are doing about it."),
 ("Describe a challenging project and how you solved it.", "STAR: situation, task, action, result with a number."),
 ("How do you prioritise many tasks?", "Urgent vs important, with a college or work example."),
 ("Explain {tool} to someone who is not technical.", "One everyday comparison, under 30 seconds."),
 ("Tell me about a team conflict and how it ended.", "Show listening and a fair result."),
 ("What motivates you at work?", "Link it to what this job does every day."),
 ("Where do you see yourself in 3 years?", "Growing inside this kind of role."),
 ("Describe a time you failed and what you learned.", "Own it; give the lesson and what changed."),
 ("How do you keep learning?", "2 or 3 free sources you really use."),
 ("What have you done with {tool}?", "One project: what you built, what you used, the result."),
 ("What do you do when a task is not clear?", "Ask questions, make a small first version, check back."),
 ("Tell us about a time you took initiative.", "A problem you spotted and fixed without being asked."),
 ("What do you know about {company}'s work?", "One line on what they sell, one recent piece of news."),
 ("How do you handle tight deadlines?", "Plan, split the work, tell people early."),
 ("Tell me about a decision you made with data.", "The number, what you looked at, what happened."),
 ("{gap_q}", "Be honest, then say how you are learning it this month."),
 ("Why should we hire you?", "Your skill mix + one result + why this company."),
]


def questions(job, result):
    tool = (result["matched"] or job["must"] or ["your main tool"])[0]
    gap = result["missing"][0] if result["missing"] else None
    gap_q = f"This role needs {gap}. How would you get up to speed?" if gap else "Which skill are you learning next, and how?"
    return [(q.format(company=job["company"], tool=tool, gap_q=gap_q), tip) for q, tip in QS]


def cv(profile, job, result):
    p = dict(profile or {})
    # matched skills first, then the rest exactly as the user wrote them (skills we do not know stay on the CV)
    order = result["matched"] + [str(s) for s in (p.get("skills") or []) if not set(_find(SKILLS, str(s))) & set(result["matched"])]
    want = set(job["must"] + job["nice"])
    projects = sorted(p.get("projects", []), key=lambda pr: -len(set(_find(SKILLS, " ".join(map(str, pr.get("skills", []))))) & want))
    out = [f"# {p.get('name', 'Your Name')}", " · ".join(str(x) for x in [p.get("city"), p.get("email"), p.get("phone")] if x), "",
           "## Summary",
           f"{p.get('headline') or 'Graduate'} applying for {job['title']}. Skilled in {', '.join(order[:4]) or 'the basics of this role'}.", "",
           "## Skills", ", ".join(order + _norm(p)["soft_skills"]) or "-", "", "## Projects"]
    out += [f"- **{pr.get('title', 'Project')}** ({', '.join(map(str, pr.get('skills', [])))}): {pr.get('line', '')}" for pr in projects] or ["-"]
    out += ["", "## Education"] + ([f"- {e}" for e in p.get("education", [])] or ["-"])
    if p.get("languages"): out += ["", "## Languages", ", ".join(map(str, p["languages"]))]
    return "\n".join(out) + "\n"


def letter(profile, job, result):
    p = profile or {}
    m = result["matched"][:3]
    gap = result["missing"][:1]
    body = [f"Dear Hiring Manager at {job['company']},", "",
            f"I am applying for {job['title']}. " + (f"I have worked with {' and '.join([', '.join(m[:-1]), m[-1]] if len(m) > 1 else m)}" if m else "I am a quick learner"),
            ]
    pr = (p.get("projects") or [{}])[0]
    if pr.get("title"): body[-1] += f", most recently in my project {pr['title']}: {pr.get('line', '')}".rstrip(": ")
    body[-1] += "."
    if gap: body += ["", f"I am now learning {gap[0]} and will have a working project with it within four weeks."]
    body += ["", f"I would be glad to talk about how I can help {job['company']}. Thank you for your time.", "",
             "Regards,", str(p.get("name", "Your Name"))]
    return "\n".join(body) + "\n"


def plan(result, lang="en"):
    t = T[lang]
    gaps = result["missing"][:3]
    weeks = [[t["learn"].format(s=g), t["build"].format(s=g), t["add"].format(s=g)] for g in gaps]
    while len(weeks) < 3: weeks.append([t["practice"]])
    weeks.append([t["practice"], t["apply"]])
    return weeks


def kit(profile, job_text, lang="en"):
    if lang not in T: raise ValueError("lang must be en or te")
    t, job = T[lang], parse_job(job_text)
    r = fit(profile, job)
    md = [f"# {t['fit']}: {job['title']}", "", f"**{t['score']}: {r['score']}/100** · {t['verdict']}: {t[r['verdict']]}", ""]
    md += [f"- {t[k]}: {v}" for k, v in r["parts"].items()]
    md += [f"- {t['matched']}: {', '.join(r['matched']) or t['none']}", f"- {t['missing']}: {', '.join(r['missing']) or t['none']}"]
    if not r["location_ok"]: md += ["", "> " + t["loc_bad"]]
    md += ["", f"## {t['qs']}"] + [f"{i}. {q}  \n   _{tip}_" for i, (q, tip) in enumerate(questions(job, r), 1)]
    md += ["", f"## {t['plan']}"]
    for i, w in enumerate(plan(r, lang), 1):
        md += [f"**{t['week']} {i}**"] + [f"- {x}" for x in w]
    md += ["", f"_{t['note']}_", ""]
    return {"job": job, "fit": r, "report": "\n".join(md), "cv": cv(profile, job, r), "letter": letter(profile, job, r)}


def to_xlsx(k, lang, path):
    """Package one kit as .xlsx (opens in Google Sheets: File > Import). Pasted text is stored as plain
    text, never as a formula (spreadsheet formula injection)."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    t, r = T[lang], k["fit"]
    head, inp = PatternFill("solid", fgColor="1D3A25"), PatternFill("solid", fgColor="FFF6DD")
    wb = Workbook(); wb.remove(wb.active)

    def sheet(name, rows, widths, header=True):
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append(row)
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str): c.data_type = "s"
                c.alignment = Alignment(wrap_text=True, vertical="top")
        if header:
            for c in ws[1]: c.font, c.fill = Font(bold=True, color="FFFFFF"), head
        for col, w in zip("ABCD", widths): ws.column_dimensions[col].width = w
        return ws

    fit = [[f"{t['fit']}: {k['job']['title']}"], [t["verdict"], t[r["verdict"]]], [t["score"], r["score"]]]
    fit += [[t[a], v] for a, v in r["parts"].items()]
    fit += [[t["matched"], ", ".join(r["matched"]) or t["none"]], [t["missing"], ", ".join(r["missing"]) or t["none"]]]
    if not r["location_ok"]: fit.append(["!", t["loc_bad"]])
    fit.append(["", t["note"]])
    sheet("Fit", fit, (28, 70))
    sheet("CV", [[l] for l in k["cv"].splitlines()], (100,), header=False)
    sheet("Letter", [[l] for l in k["letter"].splitlines()], (100,), header=False)
    qs = sheet("Questions", [["#", t["qs"], t["tip"], t["answer"]]] + [[i, q, tip, ""] for i, (q, tip) in enumerate(questions(k["job"], r), 1)], (5, 50, 45, 60))
    for row in qs.iter_rows(min_row=2, min_col=4, max_col=4):
        row[0].fill = inp
    steps = [[f"{t['week']} {i}", x, ""] for i, w in enumerate(plan(r, lang), 1) for x in w]
    pl = sheet("Plan", [[t["week"], t["step"], t["done"]]] + steps, (12, 80, 12))
    dv = DataValidation(type="list", formula1='"Yes,No"', allow_blank=True); pl.add_data_validation(dv)
    dv.add(f"C2:C{len(steps) + 1}")
    for row in pl.iter_rows(min_row=2, min_col=3, max_col=3):
        row[0].fill = inp
    wb.save(path)
    return Path(path)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--job", required=True); a.add_argument("--profile", required=True)
    a.add_argument("--lang", default="en", choices=sorted(T)); a.add_argument("--out")
    o = a.parse_args(argv)
    k = kit(json.loads(Path(o.profile).read_text(encoding="utf-8")), Path(o.job).read_text(encoding="utf-8", errors="replace"), o.lang)
    if o.out:
        d = Path(o.out); d.mkdir(parents=True, exist_ok=True)
        for name in ("report", "cv", "letter"): (d / f"{name}.md").write_text(k[name], encoding="utf-8")
        to_xlsx(k, o.lang, d / "job-ready-kit.xlsx")
    print(f"{k['fit']['score']}/100 {k['fit']['verdict']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
