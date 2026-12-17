# Rebuilds the "Kalpa Labs HQ" office artifact (https://claude.ai/artifact/FFjgEcM3KWhm1DynKEKSTQ) from today's data.
# The 18 Oct page was a replay of n8n Cloud tests; n8n Cloud ended 31 Oct, so this swaps in the real team: agents that own
# jobs in 00-hq/tasks/*.json, the free model of each one's latest draft, and their real latest jobs and Vigil verdicts.
# Usage: python3 00-hq/tools/hq_office.py TEMPLATE.html ROSTER.json KL_TASKS.json OUT.html   (roster/kl_tasks from ceo_room_data.py)
import json, re, sys
from datetime import datetime, timezone

ROOMS = {"hq": ["Kalpa", "Vigil", "Goldfish", "Ganaka"], "bot": ["Kavi", "Scout", "Chitti", "BotBhai", "Translator", "Scribe"],
         "app": ["Forge", "Pixel", "Linguist"], "trade": ["Trading", "Oracle", "Guard"], "content": ["Echo", "Quill", "Kits", "Research"],
         "growth": ["Deals", "Lifeboat"], "ops": ["Ledger", "FinOps", "HQ"]}
LABEL = {"hq": "HQ", "bot": "BotBhai Studio", "app": "Apps (b2, b8)", "trade": "Trading Lab (paper)", "content": "Kits & Content",
         "growth": "Deals & Extensions", "ops": "FinOps & Money"}
SCENES = [("salon", "BotBhai work", "bot"), ("trade", "Trading Lab (paper only)", "trade"), ("app", "Apps", "app"),
          ("content", "Kits & content", "content"), ("ops", "Money, deals and extensions", "ops+growth")]
VERDICT = {"review": "PASS: saved for review", "done": "PASS: done and accepted", "todo": "Queued for the next run", "doing": "Working on it now"}


def js(v):
    """JSON for inside <script>: agent titles and Vigil notes are free-model text, so "</script>" or "<!--" in them must
    not end the script block (dashboards audit 17 Dec 2026). "<\\/" and "\\u003c!--" read back as the same string."""
    return json.dumps(v, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "\\u003c!--")


def short(t, n):
    t = re.sub(r"^(\s*\([^)]*\)\s*)+", "", " ".join(str(t or "").split()))
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def sub1(s, pattern, repl):
    out, n = re.subn(pattern, lambda m: repl, s, count=1, flags=re.S)
    assert n == 1, pattern[:60]
    return out


def build(tpl, roster, tasks, now):
    by = {r["agent"]: r for r in roster}
    room_of = {n: room for room, names in ROOMS.items() for n in names}
    agents = [r for r in roster if r["agent"] in room_of] + [{"agent": "Kalpa", "role": "Chief of staff", "model": "no draft yet",
                                                                 "active": False, "jobs": 0}] * ("Kalpa" not in by)
    A = []
    for r in agents:
        A.append([r["agent"].lower(), r["agent"], r["role"], room_of[r["agent"]], r["model"], r.get("jobs", 0), "ok" if r["active"] else "pr"])
    models = sorted({a[4] for a in A})
    s = tpl
    s = sub1(s, r'const N8N=.*?;\n', 'const CEO_ROOM="https://claude.ai/artifact/CKKijmDLbL6hAkn5BFibpC";\n')
    s = sub1(s, r'const DEPTS=\{.*?\n\};\n', "const DEPTS={\n" + ",\n".join(
        f'  {k}:{{name:{js(LABEL[k])},color:{js(c)}}}' for k, c in zip(LABEL, ["#9fb6ff", "#4cc3ff", "#a594ff", "#ffb547", "#ff7aa8", "#5be3a6", "#c7d2e8"])) + "\n};\n")
    s = sub1(s, r'const MODELS=\{.*?\n\};\n', "const MODELS=" + js({m: m.split("/")[-1].replace(":free", " (free)") for m in models}) + ";\n")
    s = sub1(s, r'const A=\[\n.*?\]\.map\(r=>\(\{id:r\[0\],name:r\[1\],role:r\[2\],dept:r\[3\],model:r\[4\],n8n:r\[5\],status:r\[6\]\}\)\);',
             "const A=" + js(A) + ".map(r=>({id:r[0],name:r[1],role:r[2],dept:r[3],model:r[4],jobs:r[5],status:r[6]}));")
    s = sub1(s, r'const TOOLS=\{.*?\n\};\n', "const TOOLS={};\n")
    rooms = []
    for line in re.findall(r' \{id:"(\w+)",label:"[^"]*",(x:\d+,y:\d+,w:\d+,h:\d+,top:\w+),members:\[[^\]]*\]\}', s):
        rid, geo = line
        mem = [n.lower() for n in ROOMS.get(rid, []) if any(a[1] == n for a in A)]
        rooms.append(f' {{id:{js(rid)},label:{js(LABEL.get(rid, {"meet": "Meeting Room", "pantry": "Chai Corner"}.get(rid, rid)))},{geo},members:{js(mem)}}}')
    s = sub1(s, r'const ROOMS=\[\n.*?\n\];', "const ROOMS=[\n" + ",\n".join(rooms) + "\n];")
    scenes = {}
    for key, title, where in SCENES:
        names = [n for w in where.split("+") for n in ROOMS[w] if n in by]
        mine = [t for t in tasks if t["owner_agent"] in names and t["owner_agent"] != "Vigil"][:6]
        crew = ["kalpa"] + list(dict.fromkeys(t["owner_agent"].lower() for t in mine))[:4]
        if len(crew) < 2:
            crew.append("vigil")
        steps = []
        for t in mine:
            o = t["owner_agent"].lower()
            reply = ("Sent back: " + short(t["output_summary"].removeprefix("Vigil: "), 70)) if t["status"] == "rejected" else VERDICT.get(t["status"], t["status"])
            steps.append([o, "vigil", "Job: " + short(t["title"], 70), reply])
        scenes[key] = {"title": title, "crew": crew, "steps": steps}
    s = sub1(s, r'const SCENES=\{\n.*?\n\};\nconst ORDER', "const SCENES=" + js(scenes) + ";\nconst ORDER")
    when = now.strftime("%d %b %Y, %H:%M UTC")
    s = sub1(s, r'<p>Your Kalpa Labs team:.*?</p>', f"<p>Your Kalpa Labs team: {len(A)} agents at their desks. They work the job lists in GitHub twice an hour on free models (Groq first, then OpenRouter and Gemini), and Vigil checks every draft. The scenes replay their real latest jobs. Tap anyone to meet them.</p>")
    s = sub1(s, r'<span class="chip"><span class="dot"></span>Replay of today.*?</span>', f'<span class="chip"><span class="dot"></span>Real jobs as of {when}</span>')
    for key, title, _ in SCENES:
        s = sub1(s, rf'<option value="{key}">[^<]*</option>', f'<option value="{key}">{title}</option>')
    s = s.replace('Tested = answered a real test message in n8n today. Model proven = runs on a model that passed tests, but the agent itself wasn\'t tested yet because the free daily limit ran out.',
                  "Active = did a job in the last 2 days. Resting = no job for it right now. The model is the one that wrote its latest draft.")
    s = sub1(s, r'<div class="pane" id="p-setup" role="tabpanel" hidden>.*?\n    </div>\n  </aside>',
             '<div class="pane" id="p-setup" role="tabpanel" hidden>\n      <h3>How the team runs now</h3>\n      <ul class="check">\n'
             '        <li><span class="i done">✓</span><span>GitHub Actions, twice an hour<small>Each world\'s agents work their job list in 00-hq/tasks; drafts land in 00-hq/knowledge</small></span></li>\n'
             '        <li><span class="i done">✓</span><span>Free models<small>Groq first (1,000 calls a day per model), then OpenRouter (50 a day in total) and Google Gemini</small></span></li>\n'
             '        <li><span class="i done">✓</span><span>Vigil checks every draft<small>With a different free model from the one that wrote it</small></span></li>\n'
             '        <li><span class="i todo">!</span><span>n8n Cloud ended on 31 Oct<small>The old agent drafts there are gone; the self-hosted n8n on Render runs the morning councils</small></span></li>\n'
             '      </ul>\n      <h3>Where to look</h3>\n      <ul class="check">\n'
             '        <li><span class="i">·</span><span>CEO Room<small>Company right now, every world, free model calls today</small></span></li>\n'
             '        <li><span class="i">·</span><span>Kingdom control room<small>Quests, launch road and the readiness board</small></span></li>\n'
             '      </ul>\n    </div>\n  </aside>')
    s = s.replace('${a.status==="ok"?"Tested today ✓":"Model proven, not tested yet"}', '${a.status==="ok"?"Active in the last 2 days ✓":"Resting"}')
    s = s.replace('${a.status==="ok"?"Tested":"Model proven"}', '${a.status==="ok"?"Active":"Resting"}')
    s = s.replace('<dt>Live?</dt><dd>Draft. Not published.</dd>', '<dt>Jobs</dt><dd>${a.jobs} in the queues</dd>')
    s = s.replace('<b>Right now (replay)</b>', '<b>Right now (replay of real jobs)</b>')
    s = s.replace('href="${N8N+a.n8n}">Open in n8n ↗</a>', 'href="${CEO_ROOM}">Open the CEO Room ↗</a>')
    s = s.replace('"openrouter/"+a.model', 'a.model')
    s = s.replace('"None yet – drafts, plans and specs only."', '"Reads the repo files named in each job; Vigil checks every draft."')
    s = re.sub(r'<br><a target="_blank" rel="noopener" href="\$\{N8N\+a\.n8n\}">n8n[^<]*</a>', '<br><span style="color:var(--muted)">${a.jobs} jobs</span>', s)
    assert "N8N" not in s and "n8n:r[5]" not in s, "old n8n references left"
    return s


if __name__ == "__main__":
    tpl, ro, kt, out = sys.argv[1:5]
    html = build(open(tpl, encoding="utf-8").read(), json.load(open(ro, encoding="utf-8")), json.load(open(kt, encoding="utf-8")), datetime.now(timezone.utc))
    open(out, "w", encoding="utf-8").write(html)
    print("wrote", out, len(html), "bytes")
