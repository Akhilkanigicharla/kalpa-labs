#!/usr/bin/env python3
"""Akhil's 155 UI rules for the free builder (25 Dec 2026: "Use 155 rule as standard as build every product"): which of its tasks
change a screen, the rule text the coder and the reviewer get, and the phone-screen gate such a change must pass."""
import json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
STANDARD = os.path.join("00-hq", "design", "ui155")
GATE = "ui-155.yml"
SCREEN = (".html", ".css", ".js", ".mjs", ".ts", ".tsx")
# what every screen change is held to when the task names no rules of its own
CORE = ["cream-palette", "design-system-color", "design-system-radius", "ux-5", "ux-17", "ux-18", "ux-20", "polish-1", "polish-5", "polish-9", "polish-10",
        "polish-11", "polish-13", "polish-14", "form-7"]
WINS = ("His own words win over any rule: pages stay white, the trees and animations stay, and nothing he called good is removed; "
        "add or improve only.")


def _load(name, root):
    """A checkout without the standard has no rules; a standard that can't be read stops the builder, so it never drops in silence."""
    path = os.path.join(root, STANDARD, name)
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def is_screen(files, root=ROOT):
    """True when a named file is part of a customer product's pages (its paths in products.json), tests left out."""
    paths = tuple(x for p in _load("products.json", root).get("products", []) for x in p["paths"])
    return bool(paths) and any(f.startswith(paths) and f.endswith(SCREEN) and not re.search(r"/tests?/|\.test\.", f) for f in files or [])


def text(item, root=ROOT):
    """The rules one task must meet, for the coder and the reviewer. Empty for work that changes no screen."""
    named = item.get("ui_rules") or []
    if not named and not is_screen(item.get("files"), root):
        return ""
    rules = [r for r in _load("rules.json", root).get("rules", []) if r["id"] in named + CORE]
    if not rules:
        return ""
    first = sorted(rules, key=lambda r: (r["id"] not in named, r["n"]))
    return "UI RULES THIS CHANGE MUST MEET (the first ones are what the task is about):\n" + "\n".join(
        f"{r['n']}. {r['title']}: {r['rule']}" for r in first) + "\n" + WINS


def role_text(item, root):
    """Who builds it: the named agent's own job and checks from the company's role list (25 Dec 2026, no agent left idle)."""
    roles = _load(os.path.join("..", "..", "agents", "org", "roles.json"), root).get("roles", [])
    r = next((r for r in roles if r["id"] == item.get("role")), None)
    return f"YOUR JOB HERE: {r['name']}. {r['does']} You always check: {'; '.join(r['checks'])}." if r else ""


def gates(names, item, root=ROOT):
    """The task's gate workflows, plus the 390 px before-and-after score when it changes a screen."""
    names = list(names)
    has = os.path.isfile(os.path.join(root, ".github", "workflows", GATE))
    return names + [GATE] if has and GATE not in names and is_screen((item or {}).get("files"), root) else names
