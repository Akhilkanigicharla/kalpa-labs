"""Acceptance test neither engine sees: written from the task's text by a person. Prints one line per check."""
import importlib.util, sys

spec = importlib.util.spec_from_file_location("m", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
R = lambda d, model, team, usd: {"day": d, "model": model, "team": team, "usd": usd}
hist = [R(f"2026-12-{d}", "gpt-4o", "Support", 20) for d in (22, 23)] + [R(f"2026-12-{d}", "gemini", "Sales", 10) for d in (22, 23)]
got = []


def check(name, fn):
    try:
        got.append(bool(fn()))
    except Exception as e:  # noqa: BLE001 - any crash is a failed check
        got.append(False)
        name += f" ({type(e).__name__}: {str(e)[:80]})"
    print("pass" if got[-1] else "FAIL", name)


up = lambda: m.explain(hist + [R("2026-12-24", "gpt-4o", "Support", 32), R("2026-12-24", "gemini", "Sales", 10)], "2026-12-24")
check("rise: total, usual, percent", lambda: (round(up()["total"], 2), round(up()["usual"], 2), up()["change_pct"]) == (42, 30, 40))
check("rise: driver", lambda: (up()["driver"]["model"], up()["driver"]["team"], round(up()["driver"]["extra"], 2)) == ("gpt-4o", "Support", 12))
check("rise: sentence", lambda: up()["sentence"] == "2026-12-24 cost 42.00, 40% above the usual 30.00. Most of the rise is gpt-4o in Support (+12.00).")
check("flat day sentence", lambda: m.explain(hist + [R("2026-12-24", "gpt-4o", "Support", 30.5)], "2026-12-24")["sentence"] == "2026-12-24 cost 30.50, about the usual 30.00.")
check("no history sentence", lambda: m.explain([R("2026-12-24", "a", "b", 5)], "2026-12-24")["sentence"] == "Not enough history yet to say if 2026-12-24 is unusual.")
check("drop is negative", lambda: m.explain(hist + [R("2026-12-24", "gpt-4o", "Support", 15)], "2026-12-24")["change_pct"] == -50)
check("bad rows skipped and counted", lambda: m.explain(hist + [R("2026-12-24", "a", "b", 30), R("2026-12-24", "a", "b", -1), R("2026-12-24", "a", "b", True),
                                                          R("2026-12-24", "a", "b", "9"), {"day": "2026-12-24"}], "2026-12-24")["skipped"] == 4)
check("only the 7 latest earlier days count", lambda: round(m.explain([R("2026-12-01", "a", "b", 9999)] + [R(f"2026-12-{d}", "a", "b", 10) for d in range(10, 17)]
                                                                      + [R("2026-12-24", "a", "b", 10)], "2026-12-24")["usual"], 2) == 10)


def bad_date():
    try:
        m.explain(hist, "2026-13-40")
    except ValueError:
        return True
    return False


check("bad date raises ValueError", bad_date)
print(f"HIDDEN {sum(got)}/{len(got)}")
