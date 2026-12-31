"""load_jobs.py (Oracle copy) and sync.standby() (Render copy). python3 test_load_jobs.py"""
import json, os, subprocess, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import load_jobs as L
sync = L.sync
ENV = {"GEMINI_API_KEY": "g", "TELEGRAM_BOT_TOKEN": "t"}


def job(name):
    return json.load(open(os.path.join(HERE, "..", "n8n-selfhost", "workflows", name), encoding="utf-8"))


class Load(unittest.TestCase):
    def test_both_daily_jobs_with_their_keys_and_never_keep_awake(self):
        jobs, creds, waiting = L.build(ENV)
        self.assertEqual({j["name"] for j in jobs}, {"Kalpa CEO Daily Update (Telegram)", "Kalpa Morning Councils (all worlds)"})
        self.assertEqual({c["name"] for c in creds}, {"Kalpa Telegram", "Kalpa Gemini header"})
        self.assertEqual(waiting, [])
        ids = {c["id"] for c in creds}
        for j in jobs:
            self.assertEqual(j["settings"]["saveDataSuccessExecution"], "all")  # a good run leaves proof
            for n in j["nodes"]:
                for ref in (n.get("credentials") or {}).values():
                    self.assertIn(ref["id"], ids)

    def test_same_ids_every_time_so_nothing_is_doubled(self):
        self.assertEqual([j["id"] for j in L.build(ENV)[0]], [j["id"] for j in L.build(ENV)[0]])

    def test_a_missing_key_leaves_the_job_out_and_says_so(self):
        jobs, _, waiting = L.build({"TELEGRAM_BOT_TOKEN": "t"})
        self.assertEqual([j["name"] for j in jobs], ["Kalpa CEO Daily Update (Telegram)"])
        self.assertIn("Kalpa Gemini header", waiting[0])

    def test_task_lists_come_by_the_address_that_always_answers_this_server(self):
        for j in L.build(ENV)[0]:
            self.assertNotIn("raw.githubusercontent.com", json.dumps(j))
            read = [n for n in j["nodes"] if n["parameters"].get("url") == "={{ $json.url }}"]
            self.assertEqual(len(read), 1)
            self.assertIn({"name": "Accept", "value": "application/vnd.github.raw+json"}, read[0]["parameters"]["headerParameters"]["parameters"])
        self.assertIn("raw.githubusercontent.com", json.dumps(job("morning-councils.json")))  # Render's copy keeps its own route

    def test_by_hand_copy_has_a_button_and_every_step(self):
        src = L.build(ENV)[0][1]; j = L.by_hand(src)
        self.assertEqual(j["nodes"][0]["type"], "n8n-nodes-base.manualTrigger")
        self.assertEqual(j["nodes"][1:], src["nodes"][1:])
        self.assertEqual(j["connections"]["Start by hand"], src["connections"][src["nodes"][0]["name"]])
        self.assertNotEqual(j["id"], src["id"])


class Standby(unittest.TestCase):
    def test_render_copy_starts_12_minutes_later_and_asks_first(self):
        for name, cron in (("morning-councils.json", "42 7 * * *"), ("ceo-daily-update.json", "12 21 * * *")):
            src = job(name); wf = sync.standby(src)
            self.assertEqual(wf["nodes"][0]["parameters"]["rule"]["interval"][0]["expression"], cron)
            chain, at = [], wf["nodes"][0]["name"]
            while at in wf["connections"]:
                at = wf["connections"][at]["main"][0][0]["node"]; chain.append(at)
            self.assertEqual(chain[:2], ["Is the Oracle server up?", "Go on only if it is down"])
            self.assertEqual(chain[2:], [n["name"] for n in src["nodes"][1:]])  # every step of the job is still there
            self.assertEqual(src, job(name))  # the file's own copy is untouched

    def test_keep_awake_is_left_alone(self):
        self.assertEqual(sync.standby(job("keep-awake.json")), job("keep-awake.json"))


class Councils(unittest.TestCase):
    def test_no_old_dates_and_a_dead_model_is_a_failed_run(self):
        text = json.dumps(job("morning-councils.json"))
        self.assertNotIn("13 Dec", text); self.assertNotIn("16 Nov", text)
        self.assertIn("No council got an answer", text)

    def test_the_councils_ask_the_free_model_once_per_team(self):
        """n8n splits a JSON list into one item per entry, so the 8 task lists became 611 questions, 8 seconds apart: 82 minutes, and
        cut off every morning from 26 to 31 Dec 2026. Read as text, a list stays one item."""
        nodes = {n["name"]: n["parameters"] for n in job("morning-councils.json")["nodes"]}
        self.assertEqual(nodes["Read world queue (public repo)"]["options"]["response"]["response"]["responseFormat"], "text")
        run = ("const [w,m]=JSON.parse(require('fs').readFileSync(0,'utf8'));const W=new Function(w)();"
               "const q=JSON.stringify(Array.from({length:300},(_,i)=>({id:'T'+i,title:'x',status:'todo'})));"
               "const o=new Function('$input','$',m)({all:()=>W.map(()=>({json:{data:q}}))},()=>({all:()=>W}));"
               "console.log(JSON.stringify(o.map(x=>[x.json.world,x.json.body.messages[1].content.split('; ').length])))")
        out = subprocess.run(["node", "-e", run], input=json.dumps([nodes["Worlds"]["jsCode"], nodes["Make council asks"]["jsCode"]]), capture_output=True, text=True)
        asks = json.loads(out.stdout or "[]")
        self.assertEqual((len(asks), all(a[0] for a in asks), max(a[1] for a in asks)), (8, True, 12), out.stderr[:300])


if __name__ == "__main__":
    unittest.main()
