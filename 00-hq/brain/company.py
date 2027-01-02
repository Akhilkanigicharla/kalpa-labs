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
import base64, json, re, urllib.request
from datetime import datetime, timedelta
import resources
from money_note import ceo_note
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
BLOCK = {"open": "buy page is open; no sale yet, so it needs visitors", "closed": "buy page is closed to buyers", "none": "no buy page yet"}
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
        act.append({"at": now_utc().astimezone(IST).strftime("%Y-%m-%d %H:%M IST"), "what": line[:240]})
        del act[:-200]
        return line

    # ---------- 1. work
    def run_work(self):
        """(finished, stuck, needs_akhil, waiting_claude) lines; hands out team jobs and closes jobs with proof."""
        book = self.st.d.setdefault("company", {}).setdefault("jobs", {})
        fin, stuck, akhil, claude = [], [], [], []
        today = now_utc().astimezone(IST).date().isoformat()
        for jid, job in self.open_work().items():
            if job.get("status") != "open" or str(job.get("start") or "") > today:
                continue
            rec = book.setdefault(jid, {"tries": 0})
            late = f"LATE (was due {job['due']}): " if job.get("due") and str(job["due"]) < today else ""
            waits, title = job.get("waits"), late + str(job.get("title", ""))[:90]
            proof = None
            if job.get("pr"):  # a merged PR closes a builder job (the PR is the job); for others it is only a hint
                try:
                    merged = bool(self.gh.pull(job["pr"]).get("merged_at"))
                except Exception:
                    merged = False
                if merged and waits in ("builder", "antigravity"):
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
                        rec["handed"] = now_utc().astimezone(IST).strftime("%Y-%m-%d %H:%M IST")
                    self.log_line(done[0] if done else f"could not hand {jid} out")
            if proof:
                done = []
                if self._try(lambda: self.gh.dispatch("brain-task.yml", inputs={"cmd": "done", "id": jid, "proof": proof}),
                             f"marked {jid} done", done):
                    fin.append(self.log_line(f"{title}: done ({proof})"))
                continue
            if waits == "akhil":
                akhil.append(f"{title}: {(job.get('next') or ['?'])[0]}")
            elif waits == "claude" or late:  # a free team or builder that missed its day: Claude picks it up
                claude.append(title)
        return fin, stuck, akhil, claude

    def builder_night(self):
        """The free builder's night (the 08:15 night report, joined here): merged, tried and why, next. None if unreadable."""
        since = (now_utc().astimezone(IST) - timedelta(days=1)).replace(hour=21, minute=0, second=0, microsecond=0)
        try:
            items = json.loads(self.gh.file("00-hq/autoship/queue.json")).get("items", [])
        except Exception:
            return None
        def inside(k, i):  # the builder writes "2026-12-25 06:48 IST" as well as ISO times
            v = str(i.get(k) or "")
            try:
                t = datetime.strptime(v, "%Y-%m-%d %H:%M IST").replace(tzinfo=IST) if v.endswith(" IST") else parse_ts(v)
            except ValueError:
                return False
            return bool(t) and t >= since
        merged = [i for i in items if i.get("status") == "merged" and inside("merged_at", i)]
        tried = [i for i in items if i.get("status") in ("ready", "failed", "rejected") and inside("last_try", i)]
        nxt = sorted((i for i in items if i.get("status") == "ready"), key=lambda i: i.get("priority", "P2"))[:3]
        out = [f"Builder merged: {i['title'][:70]}" for i in merged[:6]]
        out += [f"Builder tried, not finished: {i['title'][:60]} ({str(i.get('why_status') or 'no reason saved').split(':')[0][:60]})" for i in tried[:4]]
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
        """{"count", "why", "expired", "waiting"} from the last 7 days of the autopilot queue."""
        day, out = now_utc().astimezone(IST).date(), {"count": {}, "why": {}, "expired": [], "waiting": 0, "posted": 0}
        for i in range(7):
            d = (day - timedelta(days=i)).isoformat()
            try:
                items = json.loads(self.gh.file(f"00-hq/marketing/autopilot/queue/{d}.json")).get("items", [])
            except Exception:
                continue
            for it in items:
                s = it.get("status", "?")
                out["count"][s] = out["count"].get(s, 0) + 1
                if s == "dropped" and it.get("problems"):
                    k = str(it["problems"][0]).split(":", 1)[0][:30]
                    out["why"][k] = out["why"].get(k, 0) + 1
                if s == "expired" and i <= 1 and it.get("topic"):
                    out["expired"].append(f"{it['topic'][:45]} (card {'sent' if it.get('card') else 'never sent'})")
                out["posted"] += any(isinstance(r, dict) and r.get("ok") for r in (it.get("results") or {}).values())
        out["waiting"] = out["count"].get("waiting", 0)
        return out

    def marketing_scorecard(self):
        """{label: number} from the last scheduled scorecard run's own report step (never its test step, whose fixture says
        1,234 users: that number reached the 24 Dec dry run), plus the run's date. A number that jumps more than tenfold
        since the last one the brain saw is marked as not trusted."""
        try:
            runs = self.gh.get(f"/repos/{self.gh.r}/actions/workflows/scorecard.yml/runs?branch=main&event=schedule&per_page=1")
            run = (runs.get("workflow_runs") or [None])[0]
            jobs = self.gh.get(f"/repos/{self.gh.r}/actions/runs/{run['id']}/jobs").get("jobs", [])
            log = str(self.gh.get(f"/repos/{self.gh.r}/actions/jobs/{jobs[0]['id']}/logs", raw=True))
        except Exception:
            return None
        steps = [seg for seg in log.split("##[group]Run ") if "users (Chrome" in seg and "test_scorecard" not in seg.split("\n", 1)[0]]
        nums = {}
        for ln in (steps[-1].splitlines() if steps else []):
            m = re.search(r"(Site visits|Tab Lifeboat users|Tab Lifeboat page visits|channel members|Deals members)[^:]*:\s*(\d+)", ln)
            if m:
                nums[m.group(1)] = int(m.group(2))
        seen = self.st.d.setdefault("company", {}).setdefault("numbers", {})
        out = {}
        for k, v in nums.items():
            old = seen.get(k)
            out[k] = f"{v} (not trusted, checking: it was {old})" if old and old > 0 and v > 10 * old else str(v)
            if not (old and old > 0 and v > 10 * old):
                seen[k] = v
        return {"date": parse_ts(run["created_at"]).astimezone(IST).strftime("%d %b"), "nums": out}

    # ---------- 3. money
    def page_now(self, st):
        """Look at a buy page now: 'open' (takes payments), 'closed' (shows its closed line), 'none', or 'not checked'."""
        if not st.get("buy_url"):
            return "none"
        try:
            req = urllib.request.Request(st["buy_url"], headers={"User-Agent": "kalpa-brain-check"})
            with urllib.request.urlopen(req, timeout=20) as r:
                body = r.read(400000).decode("utf-8", "replace")
        except Exception:
            return "not checked"
        return "closed" if 'id="off"' in body or (st.get("closed_marker") or "\0") in body else "open"  # the pay page's notice

    def money_board(self):
        """(headline, [(name, state)]) closest to a first sale first. Every buy page in money-loop.json is looked at now,
        so each state is today's; Akhil's own decisions (config company.decisions) say why a page should be shut and
        flag a page that still takes payments against his word."""
        try:
            loop = json.loads(self.gh.file("00-hq/status/money-loop.json")).get("streams") or []
            m = json.loads(self.gh.file("00-hq/status/money.json"))
        except Exception:
            return None, []
        said, day = self.cfg.get("company", {}).get("decisions", {}), now_utc().astimezone(IST).strftime("%d %b")
        rows = []
        for s in loop:
            name, page, why = re.sub(r"\s*\(.*?\)", "", s.get("name", "")).strip(), self.page_now(s), said.get(s.get("id"), "")
            if page == "open" and why:
                rank, state = 1, f"its buy page still takes payments ({day}), though {why}: please check"
            elif page == "open":
                rank, state = 0, f"buy page takes payments ({day} check)"
            elif page == "not checked":
                rank, state = 2, f"page could not be checked just now{'; ' + why if why else ''}"
            else:
                rank, state = 2, "; ".join(x for x in ({"closed": f"buy page closed ({day} check)"}.get(page), why or "no buy page yet") if x)
            rows.append((rank, name, state))
        head = f"{(m.get('money') or {}).get('n30', 'no data')} real sales in 30 days (sales ledger, {m.get('date', '?')})"
        return head, [(n, st) for _, n, st in sorted(rows, key=lambda r: r[0])]

    # ---------- 4. the morning message
    def company(self):
        if self.st.paused:
            return {"paused": True}
        fin, stuck, akhil, claude = self.run_work()
        merged, night, mk, sc = self.merged_overnight(), self.builder_night() or [], self.marketing_week(), self.marketing_scorecard()
        head, money = self.money_board()
        need = stuck[:2] + akhil[:3] + ([f"{mk['waiting']} marketing draft(s) wait for your tap in Telegram"] if mk["waiting"] else [])
        lines = [f"🧠 Morning, Sir. {len(need) or 'Nothing'} thing{'s' if len(need) != 1 else ''} need{'s' if len(need) == 1 else ''} you."]
        lines += [f"{i}. {x}" for i, x in enumerate(need, 1)]
        lines += [x for x in [(self.st.d.get("team_check") or {}).get("line")] if x]  # the 8 AM team check (team_check.py)
        if money:
            sell = [n for n, st in money if st.startswith("buy page takes")]
            lines.append(f"Money: {head}. Taking payments now: {', '.join(sell) or 'nothing'}.")
            lines += [f"Check: {n}: {st}" for n, st in money if st.endswith("please check")][:2]
        lines.append(f"Overnight: {len(merged or [])} change(s) saved to the code, {len(fin)} job(s) closed with proof"
                     + (f", {len(stuck)} stuck" if stuck else "") + ".")
        lines.append(f"Marketing this week: {mk['posted']} posted, {mk['count'].get('expired', 0)} expired without a tap, "
                     f"{mk['count'].get('dropped', 0)} sent back by the checks.")
        if sc:
            n = sc["nums"]
            lines.append(f"Visitors ({sc['date']} scorecard): site {n.get('Site visits', 'not read')}, Tab Lifeboat page "
                         f"{n.get('Tab Lifeboat page visits', 'not read')}; Tab Lifeboat users {n.get('Tab Lifeboat users', 'not read')}.")
        lines.append(resources.line(self))
        lines.append("Send /more for the full list.")
        done = [f"- {x}" for x in fin + [re.sub(r"^PR \d+: ", "", x) for x in (merged or [])]]
        more = ["Finished overnight:"] + (done or ["- nothing"])
        more += ["Free builder:"] + [f"- {x}" for x in night]
        more += ["Stuck:"] + [f"- {x}" for x in stuck] if stuck else []
        more += ["Money, closest to a first sale first:"] + [f"- {n}: {st}" for n, st in money]
        more += ["Sent back by the checks: " + ", ".join(f"{k} ({v})" for k, v in mk["why"].items())] if mk["why"] else []
        more += ["Expired since yesterday: " + "; ".join(mk["expired"][:4])] if mk["expired"] else []
        more += ceo_note(self.gh.file) + ([f"Waiting for Claude ({len(claude)}):"] + [f"- {x}" for x in claude[:4]] if claude else [])
        self.st.d.setdefault("company", {})["more"] = "\n".join(more)[:3900]
        self.say("\n".join(lines)[:1800])
        self.log_line(f"morning message sent: {len(fin)} done, {len(stuck)} stuck, {len(need)} for Akhil")
        return {"finished": len(fin), "stuck": len(stuck), "needs_akhil": len(need)}

    def more(self):
        return self.say(self.st.d.get("company", {}).get("more") or "No morning report yet.")

    # ---------- /task <words>
    def add_task(self, words):
        """/task: his words stay on the server; the public list and run get only an id from the clock (review 2, 25 Dec)."""
        words = " ".join(words.split())[:400]
        if words.lower() == "list":
            return self.say("\n".join(f"{k}: {v['words']}" for k, v in sorted(self.st.d.get("private_jobs", {}).items())[-10:]) or "No jobs saved.")
        waits, world = "claude", ""
        for rx, w, team in TEAM_WORDS:
            if re.search(rx, words, re.I): waits, world = w, team; break
        jid = now_utc().astimezone(IST).strftime("akhil-%m%d-%H%M%S")
        keep = self.st.d.setdefault("private_jobs", {})
        keep[jid] = {"words": words, "waits": waits, "world": world, "at": now_utc().strftime("%Y-%m-%dT%H:%M:%SZ")}
        for old in sorted(keep)[:-200]: keep.pop(old)
        done = []  # stays on server (not public repo); waits for server runner or Claude
        ok = self._try(lambda: self.gh.dispatch("brain-task.yml", inputs={"cmd": "add", "id": jid, "waits": "claude"}), f"added {jid}", done)
        self.log_line(f"Akhil added {jid}" if ok else f"could not add {jid}")
        return self.say(f"Saved as {jid}. Your words stay on the brain's server, so the teams on GitHub can't see them: it waits for the server's job runner (being built) or Claude. Best fit: {OWNER[waits].format(world=world)}." if ok else
                        f"Saved on the server as {jid}, but the work list did not take it ({done[0] if done else 'GitHub refused'}).")
