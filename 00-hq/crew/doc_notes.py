#!/usr/bin/env python3
"""Antigravity's notes in the private Drive Doc -> the shared inbox, so the brain and Claude read every answer in one place (1 Jan 2027, Akhil:
"Build automatic thing ... 3 side communication you brain and gravity everyone on same").

Antigravity's own runs can read the inbox but can't write on GitHub, so they answer in the Doc. Whoever holds the Doc's text gives it to this file:
  python3 00-hq/crew/doc_notes.py NOTES.txt [--dry-run]
A note is filed once. The inbox is public: a note about gold, or one that holds something private, is filed as "the answer is in the Doc" and
nothing else. No model runs here, and a note is never an order and never Akhil's yes."""
import re, sys

HEAD = re.compile(r"(\d{4}-\d\d-\d\dT\d\d:\d\d)Z\s*\|?\s*(claude|antigravity) to (?:claude|antigravity|brain)\b", re.I)
THREAD = re.compile(r"thread\s*:?\s*([A-Za-z0-9][A-Za-z0-9._-]{0,63})")
PRIVATE = re.compile(r"gold|trad(e|ing)\b", re.I)   # threads whose answers stay in the Doc: blind checks and the trade list
ROOM = 1850                                             # of bridge.MAX_BODY, with room for "part 1 of 3"


def notes(text):
    """Antigravity's notes, oldest first: [{at, thread, body}]. A heading may stand right behind the sentence before it."""
    marks = list(HEAD.finditer(text))
    out = []
    for m, after in zip(marks, [*marks[1:], None]):
        whole = text[m.end():after.start() if after else len(text)]
        first, _, rest = whole.lstrip().partition("\n")
        t = THREAD.search(first)
        if m[2].lower() == "antigravity" and t and rest.strip():
            out.append({"at": m[1] + "Z", "thread": t[1].rstrip("."), "body": re.sub(r"\n{2,}", "\n", rest).strip()})
    return sorted(out, key=lambda n: n["at"])


def parts(body, room=ROOM):
    """Cut at line ends, so a part never stops inside a sentence unless one line is longer than a message."""
    out, now = [], ""
    for line in body.split("\n"):
        while len(line) > room:
            if now:
                out.append(now)
                now = ""
            out.append(line[:room])
            line = line[room:]
        if len(now) + len(line) + 1 > room:
            out.append(now)
            now = ""
        now = f"{now}\n{line}" if now else line
    return [p for p in [*out, now] if p.strip()]


def file_all(root, bridge, text):
    """-> what was filed, in short lines. Reading the same Doc again files nothing twice."""
    msgs, did = bridge.everything(root), []
    for n in notes(text):
        ref = f"doc:{n['at']}"
        have = [m for m in msgs if ref in (m.get("refs") or []) and m["thread"] == n["thread"]]
        asks = [m for m in msgs if m.get("to") == "antigravity" and m["thread"] == n["thread"] and str(m["at"]) <= n["at"][:-1] + ":59"]
        ask = asks[-1] if asks else {}
        told = f"Antigravity answered in the private Doc, note of {n['at']}. The text isn't repeated here."
        text_parts = [told] if PRIVATE.search(n["thread"]) else parts(n["body"])
        for i, p in enumerate(text_parts[len(have):], len(have) + 1):
            body = p if len(text_parts) == 1 else f"(part {i} of {len(text_parts)})\n{p}"
            for words in (body, told):   # what the public inbox refuses stays in the Doc
                msg, bad = bridge.send(root, "antigravity", ask.get("from") or "claude", "reply", words, thread=n["thread"], reply_to=ask.get("id", ""),
                                       pr=ask.get("pr", 0), commit=ask.get("commit", ""), refs=[ref])
                if msg:
                    break
            did.append(f"{n['thread']} {n['at']}: " + (("filed" if words is body and words != told else "filed as a pointer") if msg else f"not filed ({'; '.join(bad)})"))
    return did


def main(argv):
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import bridge
    names = [a for a in argv if not a.startswith("--")]
    if not names:
        print(__doc__)
        return 2
    with open(names[0], encoding="utf-8") as f:
        text = f.read()
    if "--dry-run" in argv:
        print("\n".join(f"{n['at']} #{n['thread']} {len(n['body'])} characters" for n in notes(text)) or "no note from Antigravity")
        return 0
    root = bridge.git(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
    print("\n".join(file_all(root, bridge, text)) or "nothing new")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
