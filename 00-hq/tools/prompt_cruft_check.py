"""Prompt cruft check (A553): dated prompt habits in the instruction files Claude reads, stdlib only, no model.

From Akhil's 23 Dec 2026 reel (Miguel Ferreira): Anthropic's free `claude-api` skill has a `prompt-audit`
subcommand that flags text written for older Claude models (anthropics/skills, skills/claude-api/shared/
prompt-audit.md, added 13 Aug 2026 in f6656c12, Apache-2.0, (c) 2026 Anthropic, PBC). Its own guide says the
greppable "Signals" rows should be run over the files rather than eyeballed. This script runs a small, safe
subset of those signals on every push, so no Claude tokens are spent and nothing new creeps back in:

  * caps pressure words (MUST / NEVER / ALWAYS / CRITICAL / IMPORTANT, 3 or more in one file)
  * reasoning scaffolds ("think step by step", <scratchpad>, "show your reasoning")
  * generic boosters ("be thorough", "do not be lazy", "double-check your work", "be extra careful")
  * grammar-dropping style rules ("sacrifice grammar", "drop articles", "caveman")
  * retired Claude model names (claude-2, claude-3, claude-instant, Claude 3.5 / 3.7)
  * stale counts: "N engineering checks" against the rows of 00-hq/design/ENGINEERING-CHECKS.md, and
    "HQ + N worlds" against the world folders (01-... to 08-...)

Claude-read files (every CLAUDE.md, our own .claude skills, the skills we sell in 08-microapps) FAIL on a
signal. Stale counts only WARN, because editing CLAUDE.md needs Akhil's yes (token-savers.md, 9 Nov 2026).
The free-model agent skills (00-hq/agents/skills) only WARN: Anthropic's guide is about Claude models.
Vendored skills are left alone (unmodified third-party, .claude/skills/THIRD_PARTY.md).

Run: python3 00-hq/tools/prompt_cruft_check.py [--md]
"""
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OWN_CLAUDE_SKILLS = ("short-answers", "diagrams")  # our own (.claude/skills/THIRD_PARTY.md, line "Our own skills")
SKIP_PARTS = {"node_modules", "vendor", "archive", "dist", "build", "graft"}
WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
         "nine": 9, "ten": 10}

CAPS = re.compile(r"\b(MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT)\b")
CAPS_LIMIT = 3
SIGNALS = [
    ("reasoning scaffold", re.compile(
        r"\b(think|reason)(s|ing|ed)?\W+(\w+\W+){0,4}step[- ]by[- ]step|take a deep breath|<scratchpad>|<brainstorm>"
        r"|show (all of )?your (reasoning|thinking|work(ing)?)\b", re.I)),
    ("generic booster", re.compile(
        r"\bbe (more )?thorough\b|\bdo(n'?t| not) be lazy\b|\bdouble-?check your work\b|\bre-?verify before\b"
        r"|\b(be|stay) (extra|very|especially) (careful|cautious)\b", re.I)),
    ("grammar-dropping style rule", re.compile(
        r"sacrifice grammar|drop (the )?articles|\bcaveman\b|\btelegraphic\b", re.I)),
    ("retired model name", re.compile(
        r"\bclaude-(2|3|instant)\b|\bclaude-(opus|sonnet)-4-(0|1)\b|\bclaude (3\.5|3\.7)\b", re.I)),
]
ENG_COUNT = re.compile(r"\b(\d+) engineering checks\b", re.I)
WORLD_COUNT = re.compile(r"\bHQ \+ (\w+) worlds\b", re.I)


def tracked_files(root):
    out = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def kind(rel):
    """'claude' (FAIL on signals), 'free' (WARN only) or None (not a prompt file we audit)."""
    p = pathlib.PurePosixPath(rel)
    if set(p.parts) & SKIP_PARTS:
        return None
    if p.name == "CLAUDE.md":
        return "claude"
    if p.name != "SKILL.md":
        return None
    if rel.startswith(".claude/skills/"):
        return "claude" if len(p.parts) > 2 and p.parts[2] in OWN_CLAUDE_SKILLS else None
    if rel.startswith("08-microapps/") and "/skill/" in rel:
        return "claude"
    if rel.startswith("00-hq/agents/skills/"):
        return "free"
    return None


def prose_lines(text):
    """(line number, text) for lines outside ``` fences: commands and code samples are not instructions."""
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            yield n, line


def scan_text(rel, text):
    out, caps = [], []
    for n, line in prose_lines(text):
        caps += [n] * len(CAPS.findall(line))
        for name, rx in SIGNALS:
            if rx.search(line):
                out.append(f"{rel}:{n}: {name}")
    if len(caps) >= CAPS_LIMIT:
        out.append(f"{rel}:{caps[0]}: caps pressure words x{len(caps)} (lines {sorted(set(caps))}); say it at normal volume"
                   " with the reason")
    return out


def eng_rows(root):
    p = pathlib.Path(root) / "00-hq/design/ENGINEERING-CHECKS.md"
    if not p.is_file():
        return None
    return sum(1 for line in p.read_text(encoding="utf-8").splitlines() if re.match(r"^\|\s*\d+\s*\|", line))


def world_dirs(root):
    return sum(1 for d in pathlib.Path(root).iterdir() if d.is_dir() and re.match(r"^0[1-9]-", d.name))


def stale_counts(rel, text, rows, worlds):
    out = []
    for n, line in prose_lines(text):
        for m in ENG_COUNT.finditer(line):
            if rows is not None and int(m.group(1)) != rows:
                out.append(f"{rel}:{n}: says {m.group(1)} engineering checks, ENGINEERING-CHECKS.md has {rows} rows")
        for m in WORLD_COUNT.finditer(line):
            said = WORDS.get(m.group(1).lower(), int(m.group(1)) if m.group(1).isdigit() else None)
            if said is not None and said != worlds:
                out.append(f"{rel}:{n}: says HQ + {m.group(1)} worlds, the repo has {worlds} world folders")
    return out


def check(root, files):
    root = pathlib.Path(root)
    rows, worlds = eng_rows(root), world_dirs(root)
    fail, warn, scanned = [], [], 0
    for rel in sorted(files):
        k = kind(rel)
        if k is None or not (root / rel).is_file():
            continue
        scanned += 1
        text = (root / rel).read_text(encoding="utf-8", errors="replace")
        (fail if k == "claude" else warn).extend(scan_text(rel, text))
        warn.extend(stale_counts(rel, text, rows, worlds))
    return {"fail": fail, "warn": warn, "files": scanned}


def main(argv):
    res = check(ROOT, tracked_files(ROOT))
    md = "--md" in argv
    print(("### " if md else "") + f"Prompt cruft check (A553): {res['files']} prompt files, "
          f"{len(res['fail'])} FAIL, {len(res['warn'])} WARN")
    for tag in ("fail", "warn"):
        for line in res[tag]:
            print(("- " if md else "") + f"{tag.upper()} {line}")
    return 1 if res["fail"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
