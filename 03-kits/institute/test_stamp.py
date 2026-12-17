"""Institute licence stamping: python3 03-kits/institute/test_stamp.py (plain python, also runs under pytest)."""
import pathlib, sys, tempfile, zipfile
from openpyxl import Workbook, load_workbook

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stamp as S

HOSTILE = ["=HYPERLINK(\"http://x\",\"y\")", "+cmd|' /C calc'!A0", "@SUM(1)", "  Ravi   Kumar  ", "Ravi Kumar", "రవి కుమార్",
           "Anil 😀 Reddy", "x" * 200, "\x00\x07Bell", "", "   ", "-Priya", "O'Brien & Sons <b>"]


def kit(tmp):
    wb = Workbook(); st = wb.active; st.title = "Start"
    st["A1"] = "Kit"; st["B4"] = 10; st["B5"] = "=B4*2"
    sy = wb.create_sheet("Syllabus"); sy["A1"] = "=Start!B5+1"
    p = pathlib.Path(tmp) / "Kalpa-Exam-Kit-test.xlsx"; wb.save(p); return p


def names_file(tmp, names, csv=False):
    p = pathlib.Path(tmp) / ("names.csv" if csv else "names.txt")
    p.write_text(("name,phone\n" + "\n".join(f'"{n}",999' for n in names)) if csv else "\n".join(names), encoding="utf-8"); return p


def test_clean_blocks_formulas_and_junk():
    got = [S.clean(n) for n in HOSTILE]
    assert all(not g.startswith(("=", "+", "-", "@")) for g in got)
    assert got[3] == "Ravi Kumar" and got[5] == "రవి కుమార్" and len(got[7]) == S.MAX_NAME and got[8] == "Bell"
    assert got[9] == got[10] == ""


def test_stamps_30_copies_keeps_formulas():
    with tempfile.TemporaryDirectory() as t:
        names = S.read_names(names_file(t, HOSTILE + [f"Student {i}" for i in range(20)]))
        assert len(names) == 31                       # 2 blanks dropped
        files, z = S.stamp(kit(t), names, "  Sri Sai\tCoaching ", "INST-2026-001", pathlib.Path(t) / "out")
        assert len(files) == 31 and len(zipfile.ZipFile(z).namelist()) == 31
        for f in files: assert "/" not in f.name and f.name.isascii()
        wb = load_workbook(files[0])
        st = wb["Start"]
        assert st["B5"].value == "=B4*2" and wb["Syllabus"]["A1"].value == "=Start!B5+1"   # nothing moved
        stampline = st.cell(st.max_row, 1).value
        assert stampline.startswith("Licensed to HYPERLINK") and "Sri Sai Coaching" in stampline and "copy 1 of 31" in stampline
        assert st.cell(st.max_row, 1).data_type == "s"
        assert wb["Licence"]["A2"].value == "This copy is licensed to: HYPERLINK(\"http://x\",\"y\")"
        assert wb.active.title == "Start" and "Sri Sai Coaching" in wb["Syllabus"].oddFooter.left.text
        assert load_workbook(files[5])["Licence"]["A2"].value.endswith("రవి కుమార్")


def test_csv_needs_name_column_and_minimum():
    with tempfile.TemporaryDirectory() as t:
        assert len(S.read_names(names_file(t, [f"S{i}" for i in range(30)], csv=True))) == 30
        p = pathlib.Path(t) / "bad.csv"; p.write_text("phone\n1\n", encoding="utf-8")
        for bad in (lambda: S.read_names(p),
                    lambda: S.stamp(kit(t), [f"S{i}" for i in range(29)], "X", "INST-1", t),
                    lambda: S.stamp(kit(t), [f"S{i}" for i in range(30)], "X", "../etc", t),
                    lambda: S.stamp(kit(t), [f"S{i}" for i in range(30)], "   ", "INST-1", t),
                    lambda: S.stamp(kit(t), [f"S{i}" for i in range(501)], "X", "INST-1", t)):
            try: bad(); raise AssertionError("should refuse")
            except S.Problem: pass


def test_cli_reports_amount():
    with tempfile.TemporaryDirectory() as t:
        rc = S.main(["--kit", str(kit(t)), "--names", str(names_file(t, [f"S{i}" for i in range(30)])),
                     "--institute", "X", "--order", "INST-9", "--out", str(pathlib.Path(t) / "o")])
        assert rc == 0
        assert S.main(["--kit", str(pathlib.Path(t) / "missing.xlsx"), "--names", str(names_file(t, [f"S{i}" for i in range(30)])),
                       "--institute", "X", "--order", "INST-9", "--out", t]) == 1


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
    print("institute stamp tests passed")
