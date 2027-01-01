"""The 50,000 rupee goal (25 Dec 2026, Akhil: "target for march is 50k inr by whole comoany brain need to wokr on thagt ...
it will pass tagetr accpridngly"). Each morning the brain reads the company book (private: saved owner-only in its state
folder by the beat job, never in the repo), the real money received, the visits and the jobs accepted with proof, compares
them with the path to the goal and gives each of the 13 teams its target for the day within the free limits.

What it may change is the book's brain_may_change; the goal, prices, the list of what only Sir decides and what counts
as money never change here. A number it could not read says "not read", never 0. Money counts only real payments in
the sales ledger (00-hq/status/money.json, paise per currency), less the payment fee the book assumes (2% plus 18% tax on it).
Standard library only."""
import json, os
from datetime import date, timedelta

from util import IST, now_utc, parse_ts

START = date(2026, 12, 26)
MONTH_END = {"jan": date(2027, 1, 31), "feb": date(2027, 2, 28), "mar": date(2027, 3, 31)}
FEE = 0.02 * 1.18
QUEUES = ("advisory", "b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "hq", "legal", "marketing")


def load(brain):
    """The book, or None when it is missing or not whole (then the plan says so)."""
    try:
        with open(os.path.join(brain.st.dir, "company-book.json"), encoding="utf-8") as fh:
            book = json.load(fh)
        assert book["money_goal"]["amount_inr"] and book["teams"] and book["agents"] and book["capacity"]["team_jobs_a_day"]
        return book
    except (OSError, ValueError, KeyError, TypeError, AssertionError):
        return None


def due_by(book, day):
    """Rupees the path to the goal expects by this day: straight lines between the book's month-end totals."""
    pts = [(START, 0)] + [(MONTH_END[k], v) for k, v in book["money_goal"]["cumulative_target_inr"].items() if k in MONTH_END]
    if day <= START:
        return 0
    for (d0, v0), (d1, v1) in zip(pts, pts[1:]):
        if day <= d1:
            return round(v0 + (v1 - v0) * (day - d0).days / (d1 - d0).days)
    return pts[-1][1]


def month_key(day):
    return "to_31_dec" if day.month == 12 else {1: "jan", 2: "feb", 3: "mar"}.get(day.month, "mar")


def received(brain, money, today):
    """Real money since 26 Dec, after the fee: each ledger day's rupees are kept in the brain's state as they come."""
    if not money or not money.get("sales_ok", True):
        return None
    days = brain.st.d.setdefault("goal", {}).setdefault("days", {})
    m = money.get("money") or {}
    if money.get("date"):  # the largest figure seen for a day, since the ledger's day keeps growing after a read
        days[money["date"]] = max(days.get(money["date"], 0), ((m.get("today") or {}).get("INR") or 0) / 100)  # paise
    gross = sum(v for d, v in days.items() if START.isoformat() <= d <= today.isoformat())
    d30 = ((m.get("d30") or {}).get("INR") or 0) / 100  # covers every day since 26 Dec until 25 Jan, and catches a missed read
    return round(max(gross, d30) * (1 - FEE))


def accepted(brain, book, since):
    """Jobs accepted with proof since then, per book team (a queue task done or in review with its output and proof)."""
    team_of = {a["id"]: a["dept"] for a in book["agents"]}
    out, unread = {}, 0
    for q in QUEUES:
        try:
            tasks = json.loads(brain.gh.file(f"00-hq/tasks/{q}.json"))
        except Exception:  # noqa: BLE001  one queue unread is counted, never taken as 0
            unread += 1
            continue
        for t in tasks if isinstance(tasks, list) else []:
            when = parse_ts(t.get("updated") or "")
            if t.get("status") == "done" and t.get("output") and when and when > since and t.get("role") in team_of:
                out[team_of[t["role"]]] = out.get(team_of[t["role"]], 0) + 1
    return out, unread


def plan(brain, sc, now=None):
    """(one line for the morning message, the per-team lines for /more). Also kept in state for the next session."""
    now = now or now_utc()
    today = now.astimezone(IST).date()
    book = load(brain)
    if not book:
        return "Goal ₹50,000 by 31 Mar: not read (the company book is not on the server yet)", []
    goal = book["money_goal"]
    try:
        money = json.loads(brain.gh.file("00-hq/status/money.json"))
    except Exception:  # noqa: BLE001  unread money is "not read", never 0
        money = None
    got, due = received(brain, money, today), due_by(book, today)
    visits = (sc or {}).get("nums", {}).get("Site visits", "not read")
    done, unread = accepted(brain, book, now - timedelta(hours=24))
    jobs_day = book["capacity"]["team_jobs_a_day"]
    money_text = "not read (sales ledger)" if got is None else f"₹{got:,} after fees"
    gap = "" if got is None else (f", ₹{due - got:,} behind the path" if got < due else ", on the path")
    head = (f"Goal ₹{goal['amount_inr']:,} by 31 Mar: {money_text}; the path expects ₹{due:,} by today{gap}. "
            f"Visits: {visits}. Jobs accepted with proof in 24 h: {sum(done.values())} of {sum(jobs_day.values())} planned"
            + (f" ({unread} team queues not read)" if unread else "") + ".")
    mk = month_key(today)
    rows = []
    for t in book["teams"]:
        rows.append(f"- {t['name']}: {jobs_day.get(t['id'], 0)} jobs today; this month's target {t['targets'].get(mk, '?')} "
                    f"({t['one_number'].lower()}); accepted in 24 h: {done.get(t['id'], 0)}")
    order = sorted(goal.get("plan", []), key=lambda p: (p.get("open_today", "").startswith("No"), -p.get("price_inr", 0) * p.get("units", {}).get(mk if mk != "to_31_dec" else "jan", 0)))
    first = [f"{p['product']} (needs: {p['first_needs']})" for p in order[:3]]
    more = ["Plan for the ₹50,000 goal (targets are the company book's; the goal and prices never change here):", head] + rows
    more += ["Closest to money first: " + "; ".join(first)] if first else []
    more += ["Turns between teams move once a week by results; money by team is not measured yet, so turns stay as the book sets them."]
    brain.st.d.setdefault("goal", {})["plan"] = {"at": now.isoformat(timespec="seconds"), "text": "\n".join(more)[:3500]}
    return head, more
