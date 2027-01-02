"""The Render copy of a daily job stands back while the Oracle server is up. python3 test_standby.py
Until 2 Jan 2027 it asked GitHub's API, which refused Render's shared address (403), so both copies sent the note."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sync

NOW = "2027-01-02T15:42:02Z"  # 21:12 IST, when the Render copy of the 9 PM note wakes up
CASES = [({"at": "2027-01-02T15:15:38.178824+00:00"}, 0, "Oracle started the scout on time"),
         ({"at": "2027-01-02T15:19:59+00:00"}, 0, "the scout took a few minutes"),
         ({"at": "2027-01-02T14:45:20+00:00"}, 1, "the last start is too old"),
         ({"at": "2027-01-02T15:25:10+00:00"}, 1, "GitHub's backup started it, not Oracle"),
         ({"at": "2027-01-02T15:38:00+00:00"}, 1, "GitHub's backup started it, not Oracle"),
         ({"error": {"message": "403"}}, 1, "the file can't be read: one note twice is better than none"),
         ({}, 1, "the file is empty")]
RUN = ("const [now,g,cases]=JSON.parse(require('fs').readFileSync(0,'utf8'));Date.now=()=>Date.parse(now);"
       "console.log(JSON.stringify(cases.map(c=>new Function('$input',g)({first:()=>({json:c})}).length)))")

for name in ("ceo-daily-update.json", "morning-councils.json"):
    with open(os.path.join(HERE, "workflows", name), encoding="utf-8") as f:
        ask, gate = sync.standby(json.load(f))["nodes"][1:3]
    p = ask["parameters"]
    assert p["url"].startswith("https://raw.githubusercontent.com/"), p["url"]
    assert p["options"]["response"]["response"]["responseFormat"] == "json"  # raw files come as plain text
    out = subprocess.run(["node", "-e", RUN], input=json.dumps([NOW, gate["parameters"]["jsCode"], [c[0] for c in CASES]]), capture_output=True, text=True, check=True)
    for got, (_, want, why) in zip(json.loads(out.stdout), CASES, strict=True):
        assert got == want, f"{name}: {why}: expected {want}, got {got}"
print("PASS standby: quiet while Oracle is up, steps in when it is not")
