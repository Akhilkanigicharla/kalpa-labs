"""Shot recipes for our own videos: small HTML/CSS builders used by social/hfvideo.py (24 Dec 2026, Akhil's reels).

The ideas and starting numbers come from four shot cards in Vincentwei1021/video-shotcraft (Apache-2.0): marker-underline-title,
scanline-annotate-focus, list-stack-press and line-carry-transition. The code here is written fresh in plain CSS for our
HyperFrames templates; nothing was copied from their Remotion demos. Two rules from iart-ai/motion-skills (MIT) shape it:
one easing family and one time unit per video, and every beat ends in stillness long enough to read.
"""
from __future__ import annotations

import html

EASE = "cubic-bezier(.22,1,.36,1)"       # one curve for everything that arrives
PRESS = "cubic-bezier(.45,.05,.25,1.12)"  # lands with a small overshoot (list-stack-press)
UNIT = .4                                 # seconds; other times are multiples of it


def marker(at: float) -> str:
    """A hand-drawn stroke under one word: quick (0.33 s), close to the letters, left low and right high."""
    return (f'<svg class="mark" viewBox="0 0 100 12" preserveAspectRatio="none" aria-hidden="true" style="animation-delay:{at:.2f}s">'
            '<path d="M1 9.2C18 6.4 40 6.9 62 5.1 78 4 90 3.1 99 1.6 99.6 3.4 99 5 97.6 5.6 82 7.6 60 9.4 40 9.6 24 10 10 11 2 11.6 .6 11 .4 10 1 9.2Z"/></svg>')


def underline(text: str, word: str, at: float) -> str:
    """The headline with one key word underlined. The word must be in the text; everything is escaped."""
    i = text.casefold().find(word.casefold())
    if not word or i < 0:
        return html.escape(text)
    a, w, b = text[:i], text[i:i + len(word)], text[i + len(word):]
    return f'{html.escape(a)}<span class="key">{html.escape(w)}{marker(at)}</span>{html.escape(b)}'


def scan_time(y: float, height: float, start: float, seconds: float) -> float:
    """When a line moving down at a steady speed reaches y. The frame snaps on only after the line has passed."""
    return start + seconds * min(max(y / height, 0), 1)


def focus(targets: list[dict], scale: float, view_h: float, start: float, seconds: float, gap: float = .9) -> tuple[str, str]:
    """(brackets, captions): four corners snap onto each target in the order the scan line meets them, and one caption at
    a time says what it is. The captions go under the screen, so they never hide the product (seen in the first render)."""
    out, says, times, last = [], [], [], -1.0
    for t in sorted(targets, key=lambda t: t["y"] + t["h"]):
        x, y, w, h = (t[k] * scale for k in ("x", "y", "w", "h"))
        at = max(scan_time(y + h, view_h, start, seconds), last + gap)
        last = at
        times.append((at, t["label"]))
        out.append(
            f'<div class="focus" style="left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;height:{h:.0f}px;--at:{at:.2f}s">'
            '<i></i><i></i><i></i><i></i></div>')
    for i, (at, label) in enumerate(times):
        leave = f",gone .2s linear {times[i + 1][0] - .2:.2f}s forwards" if i + 1 < len(times) else ""
        says.append(f'<div class="say" style="animation:rise .4s {EASE} {at:.2f}s both{leave}">{html.escape(label)}</div>')
    return "\n      ".join(out), "\n    ".join(says)


def stack(lines: list[str], start: float, gap: float = .5) -> str:
    """Cards that fly up from below and pile up; each landing presses the ones already there."""
    out = []
    for i, t in enumerate(lines):
        presses = ",".join([f"land .7s {PRESS} {start + i * gap:.2f}s both"]
                           + [f"press .27s ease-out {start + j * gap + .55:.2f}s" for j in range(i + 1, len(lines))])
        out.append(f'<div class="card" style="--tilt:{-2 if i % 2 else 2}deg;animation:{presses}">{html.escape(t)}</div>')
    return "\n    ".join(out)


CSS = f"""
.key{{position:relative;white-space:nowrap}}
.mark{{position:absolute;left:-2%;bottom:-.13em;width:104%;height:.17em;overflow:visible;animation:draw .33s ease-out both}}
.mark path{{fill:var(--gold)}}
@keyframes draw{{from{{clip-path:inset(-20% 100% -20% 0)}}to{{clip-path:inset(-20% -5% -20% 0)}}}}
.focus{{position:absolute}}
.focus i{{position:absolute;width:44px;height:44px;border:0 solid var(--accent);opacity:0;animation:snap .5s {EASE} var(--at) both}}
.focus i:nth-child(1){{left:-14px;top:-14px;border-width:8px 0 0 8px;--dx:-76px;--dy:-76px}}
.focus i:nth-child(2){{right:-14px;top:-14px;border-width:8px 8px 0 0;--dx:76px;--dy:-76px}}
.focus i:nth-child(3){{left:-14px;bottom:-14px;border-width:0 0 8px 8px;--dx:-76px;--dy:76px}}
.focus i:nth-child(4){{right:-14px;bottom:-14px;border-width:0 8px 8px 0;--dx:76px;--dy:76px}}
@keyframes snap{{from{{transform:translate(var(--dx),var(--dy));opacity:0}}40%{{opacity:1}}to{{transform:none;opacity:1}}}}
.say{{position:absolute;left:60px;right:60px;bottom:110px;text-align:center;font-size:78px;line-height:1.1}}
@keyframes rise{{from{{transform:translateY(40px);opacity:0}}to{{transform:none;opacity:1}}}}
@keyframes gone{{to{{opacity:0}}}}
@keyframes land{{from{{transform:translateY(900px) rotate(var(--tilt)) scale(1.06);opacity:0}}30%{{opacity:1}}to{{transform:none;opacity:1}}}}
@keyframes press{{50%{{translate:0 8px}}}}
"""
