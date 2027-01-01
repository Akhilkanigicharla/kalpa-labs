#!/usr/bin/env python3
"""Code lookup test (31 Dec 2026): plain search against Graft (in use since 9 Nov) and CodeGraph (never tried), on 10 real
Kalpa code questions with a known answer file. 1 Jan 2027 (Akhil: "find similar product which is free"): three more free
tools on the same questions: codebase-memory-mcp 0.13.0 (MIT), code-review-graph 2.4.0.1 (MIT, installed by the workflow
from its own repo at the commit that was read) and universal-ctags (GPL, used as a tool only). Runs on a throwaway GitHub machine with no keys (setup-savers-test.yml).

For each question and tool: how much text one lookup returns (tokens = characters / 4), and whether the answer file is in it.
A lookup that returns less text but misses the file costs a second step, so both are shown. This screens the tools; it is not
a test of whole Claude sessions.

    python3 00-hq/tools/lookup_bench.py <repo copy>
"""
import json, os, re, subprocess, sys, time

QUESTIONS = [  # (word a session would search, the question in words, the file that holds the answer)
    ("read_context", "where the agent runner trims repo files for a prompt", "00-hq/agents/context_read.py"),
    ("daily_cap_hit", "how the runner tells a daily free limit from a short one", "00-hq/agents/runner.py"),
    ("gate_check", "the department gate checks on a draft", "00-hq/agents/org/org.py"),
    ("repair_quotes", "putting legal quotes back to the exact words of the file", "00-hq/agents/team_checks.py"),
    ("sendReply", "how BotBhai sends a WhatsApp reply", "01-botbhai/botbhai/core/functions/_lib.js"),
    ("verifySignature", "checking the signature of a payment webhook", "00-hq/site/netlify/functions/_pinveil/webhooks.mjs"),
    ("canonical", "the canonical form of a saved session in Tab Lifeboat", "04-extensions/src/lib/points.ts"),
    ("open_work", "saving the next step on the open work list", "00-hq/crew/open_work.py"),
    ("deploy_budget", "the Netlify deploy budget check", "00-hq/tools/deploy_budget.py"),
    ("quota_clock", "which day a free model limit belongs to", "00-hq/agents/quota_clock.py"),
]
GRAFT = ["npx", "-y", "@nanonets/graft@0.10.1"]
CG = ["npx", "-y", "@colbymchenry/codegraph@1.6.7"]
CBM = ["npx", "-y", "codebase-memory-mcp@0.13.0", "cli"]
CRG = ["code-review-graph"]
TAGS = "/tmp/kalpa-tags"


def run(cmd, cwd, timeout=600):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, errors="replace")
        return p.returncode, p.stdout + p.stderr, round(time.time() - t0, 1)
    except (subprocess.TimeoutExpired, OSError) as e:
        return 99, type(e).__name__, round(time.time() - t0, 1)


def cell(out, truth):
    return {"tokens": len(out) // 4, "hit": truth in out}


def main(argv):
    repo = argv[1]
    res = {"build": {}, "rows": []}
    rc, out, s = run(GRAFT + ["build"], repo)
    res["build"]["graft"] = {"exit": rc, "seconds": s, "tail": out[-200:]}
    rc, out, s = run(CG + ["init", "--local-only"], repo, 1500)
    if rc != 0:
        rc, out, s = run(CG + ["init"], repo, 1500)
    res["build"]["codegraph"] = {"exit": rc, "seconds": s, "tail": out[-300:]}
    rc, out, s = run(CBM + ["index_repository", "--repo-path", repo], repo, 1500)
    res["build"]["codebase_memory"] = {"exit": rc, "seconds": s, "tail": out[-300:]}
    names = re.findall(r'"name"\s*:\s*"([^"]+)"', run(CBM + ["--quiet", "list_projects", "--format", "json"], repo)[1])
    project = names[0] if names else os.path.basename(repo.rstrip("/"))
    res["build"]["codebase_memory"]["project"] = project
    rc, out, s = run(CRG + ["build", "--repo", repo, "--skip-flows"], repo, 1500)
    res["build"]["code_review_graph"] = {"exit": rc, "seconds": s, "tail": out[-300:]}
    rc, out, s = run(["ctags", "-R", "--exclude=node_modules", "--exclude=.git", "--exclude=graft", "--exclude=.codegraph",
                      "--exclude=.code-review-graph", "--exclude=*.min.js", "-f", TAGS, "."], repo, 900)
    res["build"]["ctags"] = {"exit": rc, "seconds": s, "tail": out[-200:]}
    skip = ["--exclude-dir=node_modules", "--exclude-dir=.git", "--exclude-dir=graft", "--exclude-dir=.codegraph", "--exclude-dir=.code-review-graph", "--exclude-dir=.codebase-memory"]
    for word, question, truth in QUESTIONS:
        row = {"word": word, "truth_exists": os.path.isfile(os.path.join(repo, truth))}
        row["grep_lines"] = cell(run(["grep", "-rIn", "-i"] + skip + [word, "."], repo)[1], truth)
        row["grep_names"] = cell(run(["grep", "-rIl", "-i"] + skip + [word, "."], repo)[1], truth)
        row["graft_grep"] = cell(run(GRAFT + ["grep", word], repo)[1], truth)
        row["codegraph_query"] = cell(run(CG + ["query", word, "--limit", "10"], repo)[1], truth)
        row["codegraph_explore"] = cell(run(CG + ["explore"] + question.split(), repo)[1], truth)
        cbm = run(CBM + ["search_graph", "--project", project, "--name-pattern", f".*{word}.*"], repo)[1]
        if truth not in cbm:  # its own search by words, in case a name pattern is the wrong tool for a file name
            cbm += run(CBM + ["search_graph", "--project", project, "--query", word], repo)[1]
        row["codebase_memory"] = cell(cbm, truth)
        if word == "read_context":
            print("CBM-SAMPLE " + json.dumps(cbm[:700]), flush=True)
            print("CBM-HELP " + json.dumps(run(CBM + ["search_graph", "--help"], repo)[1][:1500]), flush=True)
        row["code_review_graph"] = cell(run(CRG + ["search", word, "--limit", "10", "--repo", repo], repo)[1], truth)
        tags = run(["grep", "-i", "-E", f"^[^\t]*{word}", TAGS], repo)[1]  # one line a symbol: name, file
        row["ctags"] = cell("\n".join(sorted({"\t".join(ln.split("\t")[:2]) for ln in tags.splitlines()})), truth)
        res["rows"].append(row)
        print("LOOK " + json.dumps(row), flush=True)
    tools = [k for k in res["rows"][0] if k not in ("word", "truth_exists")]
    res["summary"] = {t: {"tokens": sum(r[t]["tokens"] for r in res["rows"]), "hits": sum(r[t]["hit"] for r in res["rows"])} for t in tools}
    for t in tools:
        res["summary"][t]["misses"] = [r["word"] for r in res["rows"] if not r[t]["hit"]]
    print("BUILD " + json.dumps(res["build"]))
    print("SUMMARY " + json.dumps(res["summary"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
