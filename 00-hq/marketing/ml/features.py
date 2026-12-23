#!/usr/bin/env python3
"""Text features for the marketing ML models (stdlib only, so every agent step can score without installs).

Two kinds of features, both known before a post goes out:
- dense: hand features that published studies link to clicks/engagement (sources in ../swarm/research/team-v3-2026-12-18.md):
  length (longer headlines won: Robertson et al. 2023, Gligoric et al. 2023), negative and positive emotion words
  (negativity raised clicks ~2.3% per word: Robertson 2023), numbers and "you" (more common in popular titles: Hu et al. 2025),
  question marks and ALL CAPS (less common in popular titles: Hu 2025), emoji, hashtags, a call to action, and the share of
  Telugu / Devanagari script so the same model can see Indian-language posts.
- hashed: word 1-2 grams and, for Indian scripts, character 3-grams, hashed into HASH_DIM buckets (the "hashing trick"), so the
  trained model is a small JSON file of weights and needs no vocabulary file.
"""
from __future__ import annotations

import math
import re
import zlib

HASH_DIM = 1 << 12
WORD = re.compile(r"[a-z0-9']+|[\u0C00-\u0C7F]+|[\u0900-\u097F]+")
TELUGU = re.compile(r"[\u0C00-\u0C7F]")
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
NUMBER = re.compile(r"\d")
YOU = re.compile(r"\b(you|your|you're|yours)\b", re.I)
CTA = re.compile(r"\b(join|save|share|follow|try|read|download|start|learn|check|tap|click)\b", re.I)
# Small word lists (our own, in the spirit of the NRC/LIWC categories the studies used; not copied from them).
NEG = {"mistake", "mistakes", "wrong", "worst", "fail", "fails", "failed", "lose", "losing", "lost", "never", "avoid", "stop",
       "problem", "problems", "risk", "trap", "traps", "bad", "miss", "missed", "waste", "fear", "hard", "pain", "dangerous",
       "warning", "myth", "myths", "don't", "cannot", "can't", "struggle", "stress", "panic"}
POS = {"best", "easy", "simple", "free", "win", "smart", "love", "happy", "great", "better", "quick", "clear", "calm", "proven",
       "helpful", "success", "top", "boost", "save", "secret", "favourite", "favorite"}

DENSE = ["bias", "log_chars", "words_15", "has_number", "starts_number", "question", "exclaim", "caps_ratio", "emoji",
         "hashtags", "you", "neg_words", "pos_words", "cta", "telugu_share", "devanagari_share", "lines"]


def dense(text: str) -> dict:
    t = text or ""
    words = WORD.findall(t.lower())
    letters = [c for c in t if c.isalpha()]
    caps = sum(1 for c in letters if c.isupper()) / max(1, len(letters))
    scripts = max(1, len(letters))
    return {
        "bias": 1.0,
        "log_chars": math.log1p(len(t)),
        "words_15": min(len(words), 40) / 15.0,
        "has_number": 1.0 if NUMBER.search(t) else 0.0,
        "starts_number": 1.0 if re.match(r"\s*\d", t) else 0.0,
        "question": 1.0 if "?" in t else 0.0,
        "exclaim": float(min(t.count("!"), 3)),
        "caps_ratio": caps if len(letters) > 8 else 0.0,
        "emoji": float(min(len(EMOJI.findall(t)), 5)),
        "hashtags": float(min(t.count("#"), 6)),
        "you": float(min(len(YOU.findall(t)), 3)),
        "neg_words": float(min(sum(w in NEG for w in words), 4)),
        "pos_words": float(min(sum(w in POS for w in words), 4)),
        "cta": 1.0 if CTA.search(t) else 0.0,
        "telugu_share": len(TELUGU.findall(t)) / scripts,
        "devanagari_share": len(DEVANAGARI.findall(t)) / scripts,
        "lines": float(min(t.count("\n") + 1, 12)),
    }


def _bucket(token: str) -> int:
    return zlib.crc32(token.encode("utf-8")) % HASH_DIM


def hashed(text: str) -> dict:
    """{bucket: count} for word 1-2 grams and Indian-script character 3-grams (crc32 is stable across machines and runs)."""
    words = WORD.findall((text or "").lower())
    out: dict = {}
    toks = [f"w:{w}" for w in words] + [f"b:{a}_{b}" for a, b in zip(words, words[1:])]
    for w in words:
        if TELUGU.search(w) or DEVANAGARI.search(w):
            toks += [f"c:{w[i:i + 3]}" for i in range(max(1, len(w) - 2))]
    for tok in toks:
        k = _bucket(tok)
        out[k] = out.get(k, 0.0) + 1.0
    return out


def vector(text: str) -> tuple[list, dict]:
    d = dense(text)
    return [d[k] for k in DENSE], hashed(text)
