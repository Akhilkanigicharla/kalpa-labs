"""Run: python3 00-hq/tools/test_n8n_watch.py"""
from n8n_watch import verdict

assert verdict("healthy\n", "503") == (True, "Main n8n is up; the backup is paused or asleep.")   # 31 Dec 2026: was a false alarm
assert verdict("healthy", "200")[0] and verdict("healthy", "429")[0] and verdict("healthy", "500")[0]
assert verdict("starting", "000")[0]
for main in ("unhealthy", "", "exited"):
    for backup in ("200", "503"):   # a backup that answers never hides a main n8n that is down
        ok, text = verdict(main, backup)
        assert not ok and "main n8n on Oracle" in text, (main, backup, text)
assert "gives no answer" in verdict("", "200")[1]
print("PASS n8n_watch: main n8n decides, the backup never raises the alarm")
