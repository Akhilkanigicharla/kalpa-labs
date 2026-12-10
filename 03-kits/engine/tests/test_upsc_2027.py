"""UPSC CSE 2027 kit (engine) = the checked UPSC sheet data, row for row, plus the 2027 calendar dates.

exam-kits/exams/upsc-cse.json is checked word for word against UPSC Notice No. 05/2026-CSE by
test_official_coverage_upsccse.py. This test keeps the engine kit in step with it, so the shop kit inherits that check.
Dates: UPSC Annual Calendar 2027 (upsc.gov.in exam-calendar page, uploaded 20 May 2026), read 10 Dec 2026.
"""
import json, pathlib
import kit_engine as E

HERE = pathlib.Path(__file__).resolve().parents[1]
SHEET = json.loads((HERE.parent / "exam-kits/exams/upsc-cse.json").read_text(encoding="utf-8"))
KIT = E.load(HERE / "exams/upsc-cse-2027.yaml")
PREFIX = ("Indian Language paper: ", "English paper: ")


def _strip(t):
    for p in PREFIX:
        if t.startswith(p): return t[len(p):]
    return t


def test_every_sheet_row_is_a_kit_row_in_order():
    sheet = [(s["name"], t) for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]
    kit = [(s["name"], _strip(t["en"])) for s in KIT["subjects"] for t in s["topics"]]
    assert kit == sheet


def test_2027_calendar_dates():
    got = {k["event"]: k["date"] for k in KIT["key_dates"] if k["status"] == "CONFIRMED"}
    assert got == {"Notification: CSE 2027": "2027-01-13", "Preliminary exam: CSE 2027": "2027-05-23",
                   "Main exam starts: CSE 2027": "2027-08-20"}


def test_prelims_is_a_sunday():
    import datetime as dt
    assert dt.date(2027, 5, 23).weekday() == 6
