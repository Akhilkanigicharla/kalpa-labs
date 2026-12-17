#!/usr/bin/env python3
"""Institute licence (b3): one copy of a kit for each student, stamped with the student's and the institute's name.

    python3 03-kits/institute/stamp.py --kit 03-kits/products/Kalpa-Exam-Kit-tgpsc-group-2.xlsx \
        --names /path/outside/repo/names.txt --institute "Sri Sai Coaching Centre" --order INST-2026-001

names: one student name a line (.txt), or a .csv with a "name" column. Writes 03-kits/products/institute/<order>/
(git-ignored): one .xlsx per student + <order>.zip. Price and minimum come from 03-kits/shop/shop.json
(institute ₹ a copy, institute_min copies). No network. Student names are personal data (DPDP): they never go into
the repo, CI or logs; delete the folder once the zip is sent.

Each copy gets: a "Licence" tab (who it is for, the institute, the order, the terms), a licence line at the end of the
Start tab (below everything, so no formula moves) and the student's name in every tab's print footer.
"""
import argparse, csv, json, pathlib, re, sys, unicodedata, zipfile
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font

HERE = pathlib.Path(__file__).resolve().parent
SHOP = json.loads((HERE.parent / "shop" / "shop.json").read_text(encoding="utf-8"))
OUT = HERE.parent / "products" / "institute"
MAX_COPIES, MAX_NAME = 500, 60
ORDER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
INK, MUTED = "1E2A1F", "5A6152"


class Problem(ValueError):
    """A plain-English reason the order can't be stamped."""


def clean(name):
    """One printable name: no control characters, single spaces, no leading = + - @ (a sheet would treat it as a formula)."""
    s = "".join(" " if ch.isspace() else ch for ch in unicodedata.normalize("NFC", str(name)) if ch.isspace() or unicodedata.category(ch)[0] != "C")
    s = " ".join(s.split()).lstrip("=+-@\t ").strip()
    return s[:MAX_NAME].rstrip()


def read_names(path):
    p = pathlib.Path(path)
    text = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() == ".csv":
        rows = list(csv.DictReader(text.splitlines()))
        key = next((k for k in (rows[0] if rows else {}) if k and k.strip().lower() in ("name", "student", "student name")), None)
        if not key: raise Problem("The CSV needs a column called name.")
        raw = [r.get(key) or "" for r in rows]
    else:
        raw = text.splitlines()
    return [n for n in (clean(x) for x in raw) if n]


def check(names, institute, order):
    lo = int(SHOP["prices"]["institute_min"])
    if not ORDER.match(order or ""): raise Problem("Order id: letters, digits, - or _ only, up to 40 characters (e.g. INST-2026-001).")
    if not clean(institute): raise Problem("The institute name is empty.")
    if len(names) < lo: raise Problem(f"{len(names)} names: the institute licence starts at {lo} copies.")
    if len(names) > MAX_COPIES: raise Problem(f"{len(names)} names: split orders above {MAX_COPIES} copies.")


def slug(s):
    a = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", a.lower()).strip("-")[:30] or "student"


def stamp_one(kit, student, institute, order, n, total):
    wb = load_workbook(kit)
    start = wb["Start"] if "Start" in wb.sheetnames else wb.worksheets[0]
    line = f"Licensed to {student} · through {institute} · order {order} · copy {n} of {total} · personal copy, please don't share"
    r = start.max_row + 2
    start.cell(r, 1, line).font = Font(name="Arial", size=10, bold=True, color=INK)
    start.cell(r, 1).alignment = Alignment(wrap_text=True)
    lic = wb.create_sheet("Licence")
    lic.column_dimensions["A"].width = 100
    rows = [("Licence", True), (f"This copy is licensed to: {student}", True), (f"Through: {institute}", False),
            (f"Order: {order} · copy {n} of {total}", False), ("", False),
            ("Terms, in plain words", True),
            ("1. This copy is for the student named above, for their own study. Please don't share, sell or post it.", False),
            ("2. Updates: the institute gets corrected copies if the official notice changes before the exam.", False),
            ("3. Not an official exam-board product. Check every date on the official website.", False),
            ("4. Kalpa Labs keeps only the names needed to make these copies, and deletes them after delivery.", False),
            ("", False), ("Kalpa Labs · Udyam UDYAM-TS-02-0382711 · aakhiil51458@gmail.com", False)]
    for i, (t, b) in enumerate(rows, 1):
        c = lic.cell(i, 1, t); c.font = Font(name="Arial", size=14 if i == 1 else 11, bold=b, color=INK if b else MUTED)
        c.alignment = Alignment(wrap_text=True)
    for ws in wb.worksheets:
        ws.oddFooter.left.text = f"Licensed to {student} · {institute}"[:250]
    wb.active = wb.sheetnames.index(start.title)
    for ws in wb.worksheets: ws.sheet_view.tabSelected = ws is start
    # Cells written with a str are never formulas unless they start with "="; clean() already stripped that, and this keeps it so.
    for c in (start.cell(r, 1), lic.cell(2, 1)): c.data_type = "s"
    return wb


def stamp(kit, names, institute, order, out=OUT):
    institute = clean(institute)
    check(names, institute, order)
    kit = pathlib.Path(kit)
    if not kit.exists(): raise Problem(f"Kit file not found: {kit}")
    d = pathlib.Path(out) / order
    d.mkdir(parents=True, exist_ok=True)
    files = []
    for n, s in enumerate(names, 1):
        p = d / f"{n:03d}-{slug(s)}-{kit.stem}.xlsx"
        stamp_one(kit, s, institute, order, n, len(names)).save(p)
        files.append(p)
    z = d / f"{order}.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in files: zf.write(p, p.name)
    return files, z


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--kit", required=True); ap.add_argument("--names", required=True)
    ap.add_argument("--institute", required=True); ap.add_argument("--order", required=True); ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    try:
        names = read_names(a.names)
        files, z = stamp(a.kit, names, a.institute, a.order, a.out)
    except (Problem, OSError, KeyError) as e:
        print(f"Not stamped: {e}"); return 1
    p = SHOP["prices"]
    print(f"{len(files)} copies stamped · zip: {z} · amount at ₹{p['institute']} a copy: ₹{len(files) * int(p['institute']):,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
