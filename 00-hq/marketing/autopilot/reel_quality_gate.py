#!/usr/bin/env python3
"""Anti-Slop Reel Quality Gate (28 Dec 2026 — after Akhil's feedback rejecting static Pillow slides).

Blocks cheap AI-slop videos before they ever reach Akhil or any social channel:
  1. Rejects static Pillow slideshow renders ('pillow-fallback' / 'static-card').
  2. Requires real animated product capture ('hyperframes', 'screen-capture', 'map-canvas').
  3. Enforces tight organic retention pacing (8s..25s max, not bloated 40s slides).
  4. Requires a verified non-silent audio track (neural Telugu/Hindi/Indian-English voiceover).
  5. Runs the AI-slop caption/script linter from hooks_and_lint.py.
"""
from __future__ import annotations

import pathlib
import sys
from typing import Any

HERE = pathlib.Path(__file__).resolve().parent
ML_DIR = HERE.parent / "ml"
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))
import hooks_and_lint as HL  # noqa: E402

ALLOWED_RENDERERS = ("hyperframes", "screen-capture", "map-canvas", "route-canvas")
MIN_SEC, MAX_SEC = 8.0, 25.0


def evaluate_reel(meta: dict[str, Any]) -> dict[str, Any]:
    """Return {ok, score, reasons} for a candidate marketing reel."""
    reasons: list[str] = []
    renderer = str(meta.get("renderer") or "").strip().lower()
    if renderer not in ALLOWED_RENDERERS:
        reasons.append(f"blocked_renderer({renderer or 'missing'}): static Pillow slides are banned; use real screen-capture or HyperFrames")

    dur = float(meta.get("duration_sec") or 0.0)
    if dur < MIN_SEC or dur > MAX_SEC:
        reasons.append(f"bad_pacing({dur:.1f}s): keep reels tight between {int(MIN_SEC)}-{int(MAX_SEC)}s for organic retention")

    if not meta.get("has_audio"):
        reasons.append("missing_audio: silent reels are blocked")

    voice = str(meta.get("voice_engine") or "").strip().lower()
    if voice in ("espeak", "espeak-ng", "robotic", ""):
        reasons.append(f"weak_voice({voice or 'none'}): use neural voice (Gemini TTS / Indic Parler-TTS / Edge Neural)")

    caption = str(meta.get("caption") or "")
    if caption:
        lint = HL.lint_caption(caption)
        for iss in lint["issues"]:
            if iss.startswith(("ai_slop_phrase", "too_many_hashtags")):
                reasons.append(iss)

    score = max(0, 100 - 25 * len(reasons))
    return {"ok": len(reasons) == 0, "score": score, "reasons": reasons}
