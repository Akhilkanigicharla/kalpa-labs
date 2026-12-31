"""Akhil's yes without Claude (25 Dec 2026, his weekly Claude limit was near: "enhance the brain to handle company
without you"). A change waiting for him gets a Telegram card, and plain code merges that exact commit on his Yes.

The first lock is a short "read and ready" list kept on the server only (ready.json in the brain's state dir, never in
the public repo): a Claude session that has read the whole change adds its PR number, commit and the plain words he will
see, through brain-ready.yml. The brain cannot add to it (that workflow is on its never-touch list), and any new commit
drops the change off it, because the commit must match. Nothing gets a card unless it is on the list.
Second locks, all checked again at the tap:
  * our own branch of this repository, opened by our own accounts, into main; never a fork;
  * gate, hygiene and engineering exist and passed; every other check passed or was skipped; a cancelled, stale, neutral
    or running check, or none, means no card; every page of files and checks is read;
  * never by card: payments and checkout code (all of netlify/functions), databases, prices, keys, accounts, broker
    trading, workflows, the brain, the server timer and anything deployed on push, the checks' own code, rules files,
    legal pages and site config, posts and customer messages; a rename or a deletion, or a change whose lines mostly
    delete; a currency amount, a pay link or a key name in the changed lines;
  * the card keeps title, words, files, base and commit; a tap after any of them changed merges nothing.
Main breaking after a merge made on his Yes: the brain tells him which merge came last and offers an Undo card; a revert
of exactly that commit (brain-undo.yml) runs only on his tap. Standard library only."""

import hashlib, json, os, re

from util import clean_line, iso, now_utc, parse_ts

OWNERS = {"Akhilkanigicharla", "github-actions[bot]"}        # who opens our pull requests (25 Dec 2026: 53 and 1 of the last 54)
REQUIRED = ("gate", "hygiene", "engineering")               # run on every pull request (standard-gate.yml, quality.yml)
NEVER_PATHS = [re.compile(p, re.I) for p in (
    r"^\.github/", r"^\.gitleaks", r"^\.claude/", r"^\.mcp\.json$", r"(^|/)(CLAUDE|AGENTS|GEMINI)\.md$",   # rules and gates
    r"^00-hq/(brain|brain-watch|n8n-oracle|n8n-selfhost|oracle-coder|cf-timer|autoship|quality|tools)/",  # brain, timers, checks
    r"(^|/)netlify/functions/", r"(^|/)netlify\.toml$", r"(^|/)_headers$", r"(^|/)_redirects$", r"(^|/)package(-lock)?\.json$",
    r"(^|/)supabase/|\.sql$|(^|/)migrations?/",                         # databases (applied on push)
    r"(^|/)[\w-]*(install|bootstrap|deploy)[\w-]*\.\w+$", r"\.service$|\.timer$", r"\.gs$",
    r"(pay|checkout|razorpay|paypal|stripe|dodo|refund|billing|paid|licen[cs]e|oauth|passkey|webhook|invoice)",
    r"(price|pricing|money-loop|tariff)", r"(^|/)\.env|secret|credential|token|(^|/)keys?[/.]|apikey|api-key",
    r"(^|/)(auth|login|signin|account|password)", r"(terms|privacy|refunds?|legal|disclaimer|cookie)[\w-]*\.(html|md)$",
    r"^00-hq/(marketing|sales|leads)/", r"^05-deals/site/src/bot/", r"(mailer|email|outreach|telegram|poster|social/)",
    r"^07-trading/(ea|live)/|gold-bot|b7-bot|paper-trade|crypto-bot|broker",
    r"^00-hq/(agents|launch|backups)/|^03-kits/job-alerts/|^0\d-[\w-]+/[\w-]+/service/",  # scripts that run holding secrets
)]
NEVER_WORDS = re.compile(r"(pric|pay|refund|bill|secret|token|api.?key|password|account|sign.?in|login|checkout|discount|"
                         r"coupon|offer|payout|post|publish|tweet|announc|e-?mail|delet|remov|drop|retir|broker|live trad|"
                         r"real money|lot size|₹|\$|rs\.?\s?\d|inr|usd)", re.I)
PATCH_WORDS = re.compile(r"(₹|&#8377;|&#x20b9;|\\u20b9|€|£|&euro;|&pound;|\$\s?\d|\brs\.?\s?\d|\binr\b|\busd\b|\beur\b|"
                         r"price|amount|paise|razorpay|paypal|rzp_|gumroad|upi:|pay\.|/pay|checkout|"
                         r"api[_-]?key|secret|token|password|"
                         r"<!--|display\s*:\s*none|visibility\s*:\s*hidden|\bhidden\b|opacity\s*:\s*0\b)", re.I)  # hiding is removing
WORDS_MAX = 400   # brain-ready.yml takes at most this many characters, and the card shows all of them
PAGES = re.compile(r"\.(html?|astro|svelte|vue|md|mdx|mjs|jsx?|tsx?|css|json|txt)$", re.I)
GREEN = {"success"}
OK_OTHER = {"success", "skipped"}
UNDO_HOURS = 24


def ready_list(brain):
    """The read-and-ready list on the server: {"<pr>": {"sha", "words", "by", "at"}}; empty when there is none."""
    try:
        with open(os.path.join(brain.st.dir, "ready.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def never(title, rows):
    """Why this change never goes on a card, or "" when it may. rows: GitHub's file list (status, names, patch, counts)."""
    for r in rows:
        if r.get("status") in ("removed", "renamed"):
            return f"it {'deletes' if r['status'] == 'removed' else 'renames'} {r.get('previous_filename') or r['filename']}"
        for name in filter(None, (r.get("filename"), r.get("previous_filename"))):
            if any(rx.search(name) for rx in NEVER_PATHS):
                return f"it changes {name}"
        if "patch" not in r:
            return f"GitHub did not show the changed lines of {r.get('filename')}"
        m = PATCH_WORDS.search(r["patch"])  # changed lines and the lines around them: a price may sit on an unchanged line
        if m:
            return f"the changes in {r['filename']} touch \"{m.group(0)}\""
        gone = {x[1:].strip() for x in r["patch"].splitlines() if x[:1] == "-"} - {x[1:].strip() for x in r["patch"].splitlines() if x[:1] == "+"}
        if int(r.get("deletions") or 0) > int(r.get("additions") or 0) or (PAGES.search(r["filename"]) and {g for g in gone if g}):
            return f"it takes something out of {r['filename']} (nothing he called good is removed without him)"
    m = NEVER_WORDS.search(title or "")
    return f"its title is about \"{m.group(0)}\"" if m else ""


def plain(body, n=350):
    """The change's own words for what it does: its "After:" paragraph, else its first paragraph."""
    text = (body or "").replace("\r", "")
    m = re.search(r"(?im)^\**after:?\**\s*(.+?)(\n\s*\n|$)", text, re.S)
    para = m.group(1) if m else next((p for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith("#")), "")
    para = re.sub(r"[`*_]", "", " ".join(para.split()))
    return clean_line(para, n) if para else "(the change does not say what it does)"


def pages(brain, path, key=None):
    """Every item of a paged GitHub list (100 a page, up to 30 pages)."""
    out = []
    for page in range(1, 31):
        d = brain.gh.get(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        batch = d.get(key, []) if key else d
        out += batch
        if len(batch) < 100:
            return out
    raise RuntimeError("more than 3,000 items")


def facts(brain, n):
    """What a card stands on, read fresh: (pull, file rows, checks) or raises."""
    full = brain.gh.pull(n)
    rows = pages(brain, f"/repos/{brain.gh.r}/pulls/{int(n)}/files")
    checks = pages(brain, f"/repos/{brain.gh.r}/commits/{full['head']['sha']}/check-runs", "check_runs")
    return full, rows, checks


def why_not(full, rows, checks, ready):
    """Why this change gets no card ("" when it may)."""
    head, base = full.get("head") or {}, full.get("base") or {}
    entry = ready.get(str(full.get("number")))
    if not entry or entry.get("sha") != head.get("sha"):
        return "no one has read this exact version yet (it is not on the read-and-ready list)"
    if (head.get("repo") or {}).get("full_name") != (base.get("repo") or {}).get("full_name") \
            or (full.get("user") or {}).get("login") not in OWNERS or base.get("ref") != "main":
        return "it does not come from our own repository and accounts into main"
    if full.get("draft") or full.get("state") != "open":
        return "it is a draft or not open"
    by = {}
    for c in checks:
        by.setdefault(c["name"], []).append(c.get("conclusion") if c.get("status") == "completed" else "running")
    missing = [r for r in REQUIRED if r not in by]
    if not checks or missing:
        return "its checks did not run" + (f" ({', '.join(missing)} missing)" if missing else "")
    for name, outs in sorted(by.items()):
        bad = [o for o in outs if o not in (GREEN if name in REQUIRED else OK_OTHER)]
        if bad:
            return f"check {name} is {bad[0]}"
    return never(full.get("title", ""), rows)


def stamp(full, rows, ready):
    """What the card showed: a tap counts only while all of it is unchanged."""
    entry = ready.get(str(full.get("number"))) or {}
    return {"title": full.get("title", ""), "words": entry.get("words", ""), "base": (full.get("base") or {}).get("ref"),
            "files": sorted(f"{r.get('filename')}:{r.get('sha')}" for r in rows), "sha": (full.get("head") or {}).get("sha")}


def offer(brain, prs):
    """Yes/Skip cards for listed, green, allowed changes. Returns {pr: why} for the ones held back."""
    held, ready = {}, ready_list(brain)
    told = brain.st.d.setdefault("held_told", {})
    for p in prs:
        m = p.get("_merge") or {}
        if p.get("draft") or not m.get("ok") or str(p["number"]) not in ready:
            continue
        try:
            full, rows, checks = facts(brain, p["number"])
        except Exception as e:  # noqa: BLE001  unread: no card now, tried again next watch
            held[p["number"]] = f"it was not read ({type(e).__name__})"
            continue
        card = stamp(full, rows, ready)
        key = "merge:" + hashlib.sha256(json.dumps(card, sort_keys=True).encode()).hexdigest()[:16]
        last = brain.st.d["approvals"].get(brain.st.d["offered"].get(key, "")) or {}
        if key in brain.st.d["skipped"] or (key in brain.st.d["offered"] and last.get("status") not in ("expired", "stale")
                                            and not (last.get("status") == "waiting" and parse_ts(last["expires"]) < now_utc())):
            continue  # a card is open or answered for this exact stamp; one that ran out is offered again
        why = why_not(full, rows, checks, ready)
        if why:
            held[p["number"]] = why
            if told.get(key) != why:  # said once per reason; a green re-run later still gets its card
                told[key] = why
                brain.say(f"PR {p['number']} is waiting but needs a person, because {why}: {clean_line(card['title'], 160)}")
            continue
        if len(card["words"]) > WORDS_MAX:
            held[p["number"]] = "the reader's words are longer than a card shows"
            continue
        aid = brain.ask_approval("merge", p["number"], card["sha"],
                                 f"Merge PR {p['number']}? {clean_line(card['title'], 160)}\n\nWhat it does: {card['words']}"
                                 f"\n\n{len(checks)} checks green, {len(rows)} files. On Yes I merge exactly this version, only if "
                                 "nothing changed and it is still green.")
        brain.st.d["approvals"][aid]["card"] = card
        brain.st.d["offered"][key] = aid
    return held


def still_same(brain, a):
    """At the tap: "" when the change is exactly what the card showed and still allowed, else why nothing is merged."""
    ready = ready_list(brain)
    try:
        full, rows, checks = facts(brain, a["target"])
    except Exception as e:  # noqa: BLE001
        return f"it could not be read again ({type(e).__name__}), so nothing was merged"
    if not a.get("card") or stamp(full, rows, ready) != a["card"]:
        return "the change, its title or its words changed since this card, so nothing was merged. A new card comes if it is ready"
    why = why_not(full, rows, checks, ready)
    return f"{why}, so nothing was merged" if why else ""


def merged(brain, pr, head_sha, out):
    """Remember a merge made on his Yes, with the checks that passed on the change, for undo_check."""
    try:
        green = [c["name"] for c in pages(brain, f"/repos/{brain.gh.r}/commits/{head_sha}/check-runs", "check_runs")
                 if c.get("conclusion") == "success"]
    except Exception:  # noqa: BLE001
        green = []
    brain.st.d.setdefault("merged", {})[str(pr)] = {"sha": (out or {}).get("sha", ""), "head": head_sha, "green": green,
                                                    "at": iso(now_utc()), "state": "watching"}


def newest_main(brain):
    """The newest commit on main that has runs, from the run list (the brain reads no branch refs)."""
    runs = brain.gh.get(f"/repos/{brain.gh.r}/actions/runs?branch=main&event=push&per_page=5").get("workflow_runs", [])
    return runs[0]["head_sha"] if runs else None


def red_now(brain, sha, names):
    """{check name: conclusion} on commit sha for the named checks that finished; cancelled ones are left out (not known)."""
    runs = pages(brain, f"/repos/{brain.gh.r}/commits/{sha}/check-runs", "check_runs")
    return {c["name"]: c["conclusion"] for c in runs if c["name"] in names and c.get("status") == "completed"
            and c.get("conclusion") in ("success", "failure", "timed_out")}


def undo_check(brain, now=None):
    """For each merge still being watched: when a check that passed on the change fails on main (on the merge commit, or on
    the newest main commit when the merge's own run was cancelled), tell him which merge came last and offer an Undo card.
    A check that already failed on the commit before the merge is named as already red, with no Undo. A cancelled run is
    "not known", never fine. Nothing is reverted without his tap. Returns the PRs he was asked about."""
    now, asked = now or now_utc(), []
    for pr, m in brain.st.d.get("merged", {}).items():
        if m.get("state") != "watching" or not m.get("sha"):
            continue
        if (now - parse_ts(m["at"])).total_seconds() > UNDO_HOURS * 3600:
            m["state"] = "watch ended"
            continue
        try:
            seen, later = red_now(brain, m["sha"], m["green"]), {}
            if set(m["green"]) - set(seen):  # some named checks were cancelled or still running on the merge: look at main now
                head = newest_main(brain)
                if head and head != m["sha"]:
                    later = red_now(brain, head, set(m["green"]) - set(seen))
            broke = sorted(n for n, c in seen.items() if c in ("failure", "timed_out"))
            unknown = sorted(n for n, c in later.items() if c in ("failure", "timed_out"))
            parent = (brain.gh.get(f"/repos/{brain.gh.r}/commits/{m['sha']}").get("parents") or [{}])[0].get("sha") if broke else None
            before = red_now(brain, parent, broke) if parent else {}
        except Exception:  # noqa: BLE001  one unreadable answer: look again next time
            continue
        already = [n for n in broke if before.get(n) in ("failure", "timed_out")]
        broke = [n for n in broke if n not in already]
        if unknown and not broke:  # red only on a later commit: other changes came after this one, so no Undo is offered
            m["state"] = "cause unknown"
            brain.say(f"Main is red now ({', '.join(unknown[:3])}). PR {pr}, merged on your Yes, is one of the changes since, but its "
                      "own checks were cancelled, so the cause is not known and I am not offering to undo it. This needs a person.")
            continue
        if already and not broke:
            m["state"] = "already red"
            brain.say(f"Main is red ({', '.join(already[:3])}), but it was already red before PR {pr}, so I am not offering to undo PR {pr}.")
            continue
        if broke:
            m["state"] = "asked"
            unsure = [n for n in broke if n not in before]  # the commit before the merge was not checked (cancelled, not run)
            maybe = (f" The commit before it was not checked for {', '.join(unsure[:3])}, so main may have been red already and "
                     "the cause is not known for sure.") if unsure else ""
            try:
                aid = brain.ask_approval("dispatch", "brain-undo.yml", m["sha"],
                                         f"Main is red after PR {pr}, the last change merged on your Yes: {', '.join(broke[:3])} "
                                         f"passed on the change and failed on its merge.{maybe} Undo it? Yes puts a revert of exactly "
                                         "that merge on main; it does not roll back anything already deployed. Skip leaves main as it is.")
                brain.st.d["approvals"][aid]["inputs"] = {"pr": str(pr), "sha": m["sha"]}
            except Exception as e:  # noqa: BLE001
                brain.st.log("error", what="undo card", why=type(e).__name__)
            asked.append(pr)
        elif len(seen) == len(m["green"]) and seen and not unknown:
            m["state"] = "kept"
    return asked
