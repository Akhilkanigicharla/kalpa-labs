"""The morning plan toward the 50,000 rupee goal (goal.py). Run: python3 test_goal.py"""
import json, os, tempfile, unittest
from datetime import date, datetime, timezone

import goal
from testkit import make

NOW = datetime(2027, 1, 15, 2, 45, tzinfo=timezone.utc)  # 8:15 AM IST, 15 Jan
TEAMS = [{"id": "exec", "name": "Executive and PMO", "one_number": "Money that really arrived", "targets": {"jan": "₹4,300"}},
         {"id": "sales", "name": "Sales", "one_number": "Buyers", "targets": {"jan": "12, the first by 15 Jan"}}]
BOOK = {"version": "1.1", "money_goal": {"amount_inr": 50000, "cumulative_target_inr": {"jan": 4284, "feb": 21328, "mar": 50152},
        "plan": [{"product": "Exam kit", "price_inr": 199, "units": {"jan": 0}, "open_today": "No", "first_needs": "Sir's yes"},
                 {"product": "Map Story", "price_inr": 299, "units": {"jan": 8}, "open_today": "Yes, India only", "first_needs": "a visit counter"}]},
        "teams": TEAMS, "agents": [{"id": "sales-closer", "dept": "sales"}],
        "capacity": {"team_jobs_a_day": {"exec": 3, "sales": 5}}}


def brain(book=BOOK, money=None, queues=None):
    b, _, _ = make([])
    b.st.dir = tempfile.mkdtemp()
    if book:
        json.dump(book, open(os.path.join(b.st.dir, "company-book.json"), "w"))
    files = {"00-hq/status/money.json": json.dumps(money) if money else None, **(queues or {})}

    def file(path):
        if files.get(path) is None:
            raise RuntimeError("404")
        return files[path]
    b.gh.file = file
    return b


class Goal(unittest.TestCase):
    def test_the_path_follows_the_book_month_ends(self):
        self.assertEqual(goal.due_by(BOOK, date(2026, 12, 26)), 0)
        self.assertEqual(goal.due_by(BOOK, date(2027, 1, 31)), 4284)
        self.assertEqual(goal.due_by(BOOK, date(2027, 3, 31)), 50152)
        self.assertTrue(4284 < goal.due_by(BOOK, date(2027, 2, 14)) < 21328)

    def test_no_book_says_so(self):
        head, more = goal.plan(brain(book=None), None, NOW)
        self.assertIn("not read (the company book is not on the server yet)", head)
        self.assertEqual(more, [])

    def test_money_not_read_is_not_zero(self):
        head, _ = goal.plan(brain(), None, NOW)
        self.assertIn("not read (sales ledger)", head)
        self.assertIn("Visits: not read", head)

    def test_real_money_after_fees_jobs_with_proof_and_team_targets(self):
        money = {"date": "2027-01-15", "sales_ok": True, "money": {"today": {"INR": 29900}}}  # one ₹299 sale, in paise
        q = {"00-hq/tasks/marketing.json": json.dumps([
            {"role": "sales-closer", "status": "done", "output": "x.md", "updated": "2027-01-15T01:00:00Z"},
            {"role": "sales-closer", "status": "todo", "updated": "2027-01-15T01:00:00Z"},
            {"role": "sales-closer", "status": "done", "output": "y.md", "updated": "2027-01-10T01:00:00Z"}])}  # too old
        b = brain(money=money, queues=q)
        head, more = goal.plan(b, {"nums": {"Site visits": "37"}}, NOW)
        self.assertIn("₹292 after fees", head)  # 299 less 2% plus 18% tax on the fee
        self.assertIn("behind the path", head)
        self.assertIn("Visits: 37", head)
        self.assertIn("Jobs accepted with proof in 24 h: 1 of 8 planned (11 team queues not read)", head)
        self.assertIn("- Sales: 5 jobs today; this month's target 12, the first by 15 Jan (buyers); accepted in 24 h: 1", more)
        self.assertTrue(any(x.startswith("Closest to money first: Map Story") for x in more))  # open and selling first
        self.assertIn("the goal and prices never change here", more[0])
        self.assertEqual(b.st.d["goal"]["plan"]["text"].split("\n")[1], head)  # kept for the next session

    def test_a_sale_after_the_morning_read_still_counts(self):
        b = brain(money={"date": "2027-01-14", "sales_ok": True, "money": {"today": {}, "d30": {"INR": 59800}}})
        self.assertIn("₹584 after fees", goal.plan(b, None, NOW)[0])  # two sales the morning read never saw, from the 30 days

    def test_a_ledger_that_is_not_ok_is_not_read(self):
        head, _ = goal.plan(brain(money={"date": "2027-01-15", "sales_ok": False, "money": {"today": {"INR": 99900}}}), None, NOW)
        self.assertIn("not read (sales ledger)", head)


if __name__ == "__main__":
    unittest.main()
