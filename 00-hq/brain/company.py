"""The brain runs the company's day (24 Dec 2026, Akhil: "I want company brain to run take tasks and check marketing team
and do all the make all the jobs and run ing and company making money").

Every morning at 08:15 IST, with no model call and no Claude session:
1. Work: reads the shared open-work list (branch open-work, written by 00-hq/crew/open_work.py and brain-task.yml), hands
   each open team job to its team's queue (brain-task.yml team), and marks a job done only with proof: its pull request
   merged, or the team's output file saved after its judges passed it. Two failed tries on one job: one line to Akhil.
2. Marketing: the last 7 days of the autopilot's queue (posted, waiting, expired, dropped and why) and the latest scorecard.
3. Money: real payments from 00-hq/status/money.json (the Razorpay ledger), and per product what stops a stranger buying
   today, ranked so the product closest to a first sale is on top. Missing data says "no data", never an estimate.
4. One message: finished overnight, stuck, marketing, money, what needs Akhil. Each step is kept as a plain line in an
   activity log (state "activity"), so "who did what, with what proof" can be read back.
Akhil adds a job in plain words with /task <words>; the brain says who has it. /brainpause stops all of it (Policy)."""
import base64, json, re
from datetime import timedelta

from util import IST, now_utc, parse_ts

TEAM_WORDS = [  # (words, team) for a job Akhil types: first match wins; code-like jobs go to the free builder
    (r"\b(bug|fix|code|page|button|deploy|test|api|crash|error)\b", "builder", ""),
    (r"\b(post|caption|reel|marketing|promo|instagram|telegram channel|ad)\b", "team", "marketing"),
    (r"\b(legal|terms|privacy|refund policy|gst|contract)\b", "team", "legal"),
    (r"\b(kit|exam|syllabus|tgpsc|tet)\b", "team", "b3"),
    (r"\b(botbhai|whatsapp bot|shop bot)\b", "team", "b1"),
    (r"\b(tab lifeboat|extension|chrome)\b", "team", "b4"),
    (r"\b(deal|amazon|affiliate)\b", "team", "b5"),
]
OWNER = {"builder": "the free builder", "team": "the {world} team", "akhil": "you", "claude": "Claude"}
BLOCK = {"open": "buy page is open; no sale yet, so it needs visitors", "closed": "buy page is closed to buyers",
         "none": "no buy page yet"}
RANK = {"open": 0, "closed": 1, "none": 2}


class Company:
    # ---------- reads
    def open_work(self):
        """{id: job} from the open-work branch; {} when the branch does not exist yet."""
        try:
            listing = self.gh.get(f"/repos/{self.gh.r}/contents?ref=open-work")
        except Exception:
            return {}
        out = {}
        for f in listing if isinstance(listing, list) else []:
            name = f.get("name", "")
            if not name.endswith(".json") or name == "state.json":
                continue
            try:
                meta = self.gh.get(f"/repos/{self.gh.r}/contents/{name}?ref=open-work")
                job = json.loads(base64.b64decode(meta.get("content", "")).decode("utf-8"))
            except Exception:
                continue
            if isinstance(job, dict) and job.get("id"):
                out[job["id"]] = job
        return out

    def team_task(self, world, tid):
        try:
            tasks = json.loads(self.gh.file(f"00-hq/tasks/{world}.json"))
        except Exception:
            return None
        return next((t for t in tasks if isinstance(t, dict) and t.get("id") == tid), None)

    def log_line(self, line):
        act = self.st.d.setdefault("activity", [])
        act.append({"at": now_utc().isoformat()[:16], "what": line[:240]})
        del act[:-200]
        return line

    # ---------- 1. work
    def run_work(self):
        """(finished, stuck, needs_akhil, waiting_claude) lines; hands out team jobs and closes jobs with proof."""
        book = self.st.d.setdefault("company", {}).setdefault("jobs", {})
        fin, stuck, akhil, claude = [], [], [], []
        for jid, job in self.open_work().items():
            if job.get("status") != "open":
                continue
            rec = book.setdefault(jid, {"tries": 0})
            waits, title = job.get("waits"), str(job.get("title", ""))[:90]
            proof = None
            if job.get("pr"):  # a merged PR closes a builder job (the PR is the job); for others it is only a hint
                try:
                    merged = bool(self.gh.pull(job["pr"]).get("merged_at"))
                except Exception:
                    merged = False
                if merged and waits == "builder":
                    proof = f"PR {job['pr']} merged"
                elif merged:
                    claude.append(f"{title} (PR {job['pr']} merged; its next step still says: {(job.get('next') or ['?'])[0][:80]})")
                    continue
            if waits == "team" and not proof:
                t = self.team_task(job.get("world", "hq"), "OW-" + jid)
                if t and t.get("status") in ("review", "done") and t.get("output"):
                    proof = f"file {t['output']} (judges passed it)"
                elif t and t.get("status") == "rejected":
                    rec["tries"] += 1
                    rec.pop("handed", None)
                    if rec["tries"] >= 2:
                        stuck.append(self.log_line(f"{title}: the {job.get('world')} team failed it twice. Judges said: "
                                                   f"{str(t.get('vigil_notes', 'no reason saved'))[:140]}"))
                        continue
                if not t or not rec.get("handed"):
                    done = []
                    if self._try(lambda: self.gh.dispatch("brain-task.yml", inputs={"cmd": "team", "id": jid}),
                                 f"handed {jid} to the {job.get('world')} team", done):
                        rec["handed"] = now_utc().isoformat()[:16]
                    self.log_line(done[0] if done else f"could not hand {jid} out")
            if proof:
                done = []
                if self._try(lambda: self.gh.dispatch("brain-task.yml", inputs={"cmd": "done", "id": jid, "proof": proof}),
                             f"marked {jid} done", done):
                    fin.append(self.log_line(f"{title}: done ({proof})"))
                continue
            if waits == "akhil":
                akhil.append(f"{title}: {(job.get('next') or ['?'])[0]}")
            elif waits == "claude":
                claude.append(title)
        return fin, stuck, akhil, claude

    def builder_night(self):
        """The free builder's night (the 08:15 night report, joined here): merged, tried and why, next. None if unreadable."""
        since = (now_utc().astimezone(IST) - timedelta(days=1)).replace(hour=21, minute=0, second=0, microsecond=0)
        try:
            items = json.loads(self.gh.file("00-hq/autoship/queue.json")).get("items", [])
        except Exception:
            return None
        def inside(k, i):
            return bool(i.get(k)) and parse_ts(i[k]) >= since
        merged = [i for i in items if i.get("status") == "merged" and inside("merged_at", i)]
        tried = [i for i in items if i.get("status") in ("ready", "failed", "rejected") and inside("last_try", i)]
        nxt = sorted((i for i in items if i.get("status") == "ready"), key=lambda i: i.get("priority", "P2"))[:3]
        out = [f"Builder merged: {i['title'][:70]}" for i in merged[:6]]
        out += [f"Builder tried, not finished: {i['title'][:60]} ({str(i.get('why_status') or 'no reason saved')[:60]})" for i in tried[:4]]
        if not merged and not tried:
            out.append("The free builder finished nothing overnight" + ("; its list has work waiting" if nxt else "; its list was empty"))
        if nxt:
            out.append("Builder next: " + "; ".join(i["title"][:50] for i in nxt))
        return out

    def merged_overnight(self):
        since = (now_utc().astimezone(IST) - timedelta(days=1)).replace(hour=21, minute=0, second=0, microsecond=0)
        try:
            prs = self.gh.get(f"/repos/{self.gh.r}/pulls?state=closed&sort=updated&direction=desc&per_page=50")
        except Exception:
            return None
        return [f"PR {p['number']}: {p['title'][:80].rsplit(' ', 1)[0] if len(p['title']) > 80 else p['title']}"
                for p in prs if p.get("merged_at") and parse_ts(p["merged_at"]) >= since]

    # ---------- 2. marketing
    def marketing_week(self):
        day, count, why, posted, expired = now_utc().astimezone(IST).date(), {}, {}, [], []
        for i in range(7):
            d = (day - timedelta(days=i)).isoformat()
            try:
                items = json.loads(self.gh.file(f"00-hq/marketing/autopilot/queue/{d}.json")).get("items", [])
            except Exception:
                continue
            for it in items:
                s = it.get("status", "?")
                count[s] = count.get(s, 0) + 1
                if s == "expired" and i <= 1 and it.get("topic"):
                    expired.append(f"{it['topic'][:50]} ({d[5:]}, card {'sent' if it.get('card') else 'never sent'})")
                if s == "dropped" and it.get("problems"):
                    p = str(it["problems"][0]).split(":", 1)[0][:40]
                    why[p] = why.get(p, 0) + 1
                for ch, r in (it.get("results") or {}).items():
                    if isinstance(r, dict) and r.get("ok"):
                        posted.append(f"{ch} {str(r.get('at', ''))[:10]}")
        lines = ["Posts, last 7 days: " + (", ".join(f"{v} {k}" for k, v in sorted(count.items())) or "no data")]
        if why:
            lines.append("Sent back by the checks: " + ", ".join(f"{k} ({v})" for k, v in why.items()))
        if not posted:
            lines.append("Nothing was posted on the Kalpa channel this week" + (
                f": {count.get('expired', 0)} drafts expired waiting for your tap" if count.get("expired") else ""))
        if expired:
            lines.append("Expired since yesterday, no tap on the card: " + "; ".join(expired[:4]))
        lines.append(self.marketing_scorecard() or "Visits and leads: no data (scorecard not read)")
        return lines

    def marketing_scorecard(self):
        """The last scorecard run's own lines (site visits, store users, members, checkouts); None when not readable."""
        try:
            run = self.gh.latest("scorecard.yml")
            jobs = self.gh.get(f"/repos/{self.gh.r}/actions/runs/{run['id']}/jobs").get("jobs", [])
            log = self.gh.get(f"/repos/{self.gh.r}/actions/jobs/{jobs[0]['id']}/logs", raw=True)
        except Exception:
            return None
        keep = [re.sub(r"^\S+Z ", "", ln).strip() for ln in str(log).splitlines()
                if re.search(r"(visits|users|members|checkouts|clicks)", ln, re.I) and ":" in ln and "##[" not in ln]
        return ("Scorecard " + str(run.get("created_at", ""))[:10] + ": " + "; ".join(keep[:6])) if keep else None

    # ---------- 3. money
    def money_board(self):
        try:
            m = json.loads(self.gh.file("00-hq/status/money.json"))
        except Exception:
            return ["Money: no data (money.json not readable)"]
        mm = m.get("money") or {}
        lines = [f"Real payments, last 30 days: {mm.get('n30', 'no data')} (refunds {mm.get('refunds30', 'no data')}), "
                 f"from the Razorpay ledger of {m.get('date', '?')}"]
        try:  # the money map's human gates: what a person still has to do before a stranger can buy
            gates = {s["id"]: s.get("gates") or [] for s in json.loads(self.gh.file("00-hq/status/money-loop.json"))["streams"]}
        except Exception:
            gates = {}
        streams = sorted(m.get("streams") or [], key=lambda s: (RANK.get(s.get("page"), 3), len(gates.get(s.get("id"), []))))
        lines += [f"{i}. {s.get('name')}: {BLOCK.get(s.get('page'), 'no data')}"
                  + (f"; next: {gates[s['id']][0]}" if gates.get(s.get("id")) else "") for i, s in enumerate(streams, 1)]
        return lines

    # ---------- 4. the morning message
    def company(self):
        if self.st.paused:
            return {"paused": True}
        fin, stuck, akhil, claude = self.run_work()
        merged = self.merged_overnight()
        parts = ["🧠 Company this morning"]
        parts.append("Finished overnight:\n" + "\n".join(f"- {x}" for x in (fin + (merged or [])))
                     if fin or merged else "Finished overnight: nothing landed" + ("" if merged is not None else " (GitHub not readable)"))
        night = self.builder_night()
        parts.append("Free builder:\n" + "\n".join(f"- {x}" for x in (night or ["no data (queue not readable)"])))
        if stuck:
            parts.append("Stuck:\n" + "\n".join(f"- {x}" for x in stuck))
        parts.append("Marketing:\n" + "\n".join(f"- {x}" for x in self.marketing_week()))
        parts.append("Money, closest to a first sale on top:\n" + "\n".join(self.money_board()))
        if akhil:
            parts.append("Needs you:\n" + "\n".join(f"- {x}" for x in akhil[:5]))
        if claude:
            parts.append(f"Waiting for Claude ({len(claude)}):\n" + "\n".join(f"- {x}" for x in claude[:4]))
        text = "\n\n".join(parts)
        self.say(text[:3900])
        self.log_line(f"morning message sent: {len(fin)} done, {len(stuck)} stuck, {len(akhil)} for Akhil")
        return {"finished": len(fin), "stuck": len(stuck), "needs_akhil": len(akhil)}

    # ---------- /task <words>
    def add_task(self, words):
        words = " ".join(words.split())[:200]
        waits, world = "team", "hq"
        for rx, w, team in TEAM_WORDS:
            if re.search(rx, words, re.I):
                waits, world = w, team
                break
        jid = (re.sub(r"[^a-z0-9]+", "-", words.lower()).strip("-")[:40] or "job") + now_utc().strftime("-%m%d%H%M")
        if re.search(r"[\w.+-]+@[\w-]+\.\w|\+?\d[\d -]{9,}", words):
            return self.say("Not added: it has an e-mail address or a phone number, and the work list is public. Say it without them.")
        done = []
        ok = self._try(lambda: self.gh.dispatch("brain-task.yml", inputs={
            "cmd": "add", "id": jid, "title": words, "next": words, "waits": waits, "world": world if waits == "team" else ""}),
            f"added {jid}", done)
        who = OWNER[waits].format(world=world)
        self.log_line(f"Akhil added {jid}; owner {who}" if ok else f"could not add {jid}")
        return self.say(f"Added as {jid}. {who.capitalize()} has it; I'll tell you when it's done, with the proof. "
                        "The work list is public, so keep names and numbers out of tasks." if ok else
                        f"Could not add it ({done[0] if done else 'GitHub refused'}).")
