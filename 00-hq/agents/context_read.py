#!/usr/bin/env python3
"""Repo files given to an agent (and to its judge) within a character budget. Moved out of runner.py on 23 Dec 2026 (split
by job) and changed after DeepSeek Harness's tool-result pruner and spill notice (github.com/deepseek-ai/deepseek-harness,
MIT: packages/compaction/compaction-tool-result-pruner, packages/spill/spill-policy/src/notice.ts):

- A file longer than the budget keeps its head and its tail (4 parts to 1, like dsh's 4,096 + 1,024) with a plain marker
  saying how many characters were left out, instead of being cut at the end without a word. The end of a plan or log is
  often its newest part.
- A file that no longer fits is named, not silently dropped, so the agent knows it exists and can ask for a line range
  ("path#L120-L260"), and the judge doesn't treat a fact from it as invented.
On 23 Dec 2026, 477 of 806 tasks and recipes with files had a file cut and 223 files were dropped without a word.
Standard library only.
"""
import os, re

HEAD_SHARE = 0.8  # of a cut file's room: head; the rest is its tail
MARK = "\n[... {n} characters of this file not shown; ask for a line range such as {p}#L1-L80 ...]\n"


def clip(text, room, path):
    """text if it fits in room characters, else its head + marker + tail, never longer than room."""
    if len(text) <= room:
        return text
    mark = MARK.format(n=f"{len(text) - room:,}", p=path)
    keep = room - len(mark) - 20  # 20: the number in the marker may grow a little once the kept parts are known
    if keep < 200:
        return text[:max(0, room)]
    head = int(keep * HEAD_SHARE)
    tail = keep - head
    return text[:head] + MARK.format(n=f"{len(text) - head - tail:,}", p=path) + text[len(text) - tail:]


def read_context(paths, root, limit):
    out, used, skipped = [], 0, []
    for p in paths or []:
        rng = re.fullmatch(r"(.+)#L(\d+)-L(\d+)", p)  # "path#L120-L260": only those lines (deep parts of big files)
        full = os.path.normpath(os.path.join(root, rng.group(1) if rng else p))
        if not full.startswith(root + os.sep) or not os.path.isfile(full) or (rng and int(rng.group(2)) > int(rng.group(3))):
            out.append(f"--- {p}: (not found)")
            continue
        if used >= limit - 200:
            skipped.append(p)
            continue
        text = open(full, encoding="utf-8", errors="replace").read()
        if rng:
            text = "\n".join(text.splitlines()[int(rng.group(2)) - 1 : int(rng.group(3))])
        text = clip(text, limit - used, rng.group(1) if rng else p)
        used += len(text)
        out.append(f"--- {p} ---\n{text}")
    if skipped:
        out.append("--- not shown (over this task's context budget): " + ", ".join(skipped))
    return "\n".join(out)
