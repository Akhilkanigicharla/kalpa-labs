# Run: python3 00-hq/tools/test_company_status.py
import json, os, sys, tempfile
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(__file__))
import company_status as cs

root = tempfile.mkdtemp()
os.makedirs(os.path.join(root, "00-hq/status")); os.makedirs(os.path.join(root, "00-hq/revenue")); os.makedirs(os.path.join(root, "00-hq/tasks"))
json.dump({"worlds": [{"id": "hq", "name": "HQ", "live": "site", "money_path": "-", "checked": "x"},
                      {"id": "b3", "name": "Kits", "live": "tracker", "money_path": "-", "checked": "x"}]},
          open(os.path.join(root, "00-hq/status/worlds.json"), "w"))
open(os.path.join(root, "00-hq/revenue/received.csv"), "w").write("date,world,amount_inr,what,proof\n2026-12-12,b3,199,kit,pay_1\n2026-12-12,b3,bad,x,y\n")
json.dump([{"world": "b3", "status": "review", "updated": "2026-12-10T10:00:00Z"}, {"world": "b3", "status": "rejected", "updated": "2026-11-01T10:00:00Z"},
           {"world": "b3+hq", "status": "todo", "created": "2026-12-09T10:00:00Z"}], open(os.path.join(root, "00-hq/tasks/b3.json"), "w"))
road = [{"id": "C1", "queue": "Akhil (CEO)", "world": "b3", "status": "to do", "title": "Make pay pages"},
        {"id": "A1", "queue": "Agents", "world": "HQ", "status": "blocked", "title": "x"}, {"id": "C2", "queue": "Akhil (CEO)", "world": "b3", "status": "done", "title": "y"}]
rows = {r["world"]: r for r in cs.build(root, road, datetime(2026, 12, 11, tzinfo=timezone.utc))}
fails = 0
def t(name, ok):
    global fails
    print("ok  " if ok else "FAIL", name); fails += not ok
t("money only from valid csv rows", rows["b3"]["revenue_inr"] == 199 and rows["hq"]["revenue_inr"] == 0)
t("jobs this week counted, old one left out", rows["b3"]["jobs_week"] == 2 and rows["b3"]["passed_week"] == 1 and rows["b3"]["redo_week"] == 0)
t("b3+hq job counts for b3, waiting", rows["b3"]["waiting"] == 1)
t("CEO next step is the first open one", rows["b3"]["your_steps"] == 1 and rows["b3"]["your_next"].startswith("C1"))
t("HQ in capitals maps to hq; blocked counted", rows["hq"]["blocked"] == 1 and rows["hq"]["agent_open"] == 1)
sys.exit(1 if fails else 0)
