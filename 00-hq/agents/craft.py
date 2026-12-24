"""A622: developer-session skills (.claude/skills) surfaced into an agent's prompt so they load on their own, the way
runner.style_rules() surfaces humanizer. The UI guidelines go to design-dept roles, security-audit to the security dept,
domain-modeling to the coder. A missing skill file just drops out, so a build without .claude/skills still works."""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CRAFT = {
    "design": ["frontend-design", "web-interface-guidelines", "make-interfaces-feel-better", "mobile-native"],
    "security": ["security-audit"],
    "code": ["domain-modeling"],
}


def skill_gist(name, root=ROOT, cap=260):
    p = os.path.join(root, ".claude/skills", name, "SKILL.md")
    if not os.path.exists(p):
        return ""
    text = open(p, encoding="utf-8").read()
    heads = re.findall(r"^#{2,3}\s+(.+)$", text, re.M)
    if heads:
        return "; ".join(h.strip() for h in heads[:8])[:cap]
    body = " ".join(l.strip() for l in text.splitlines() if l.strip() and not l.startswith(("#", "---", "name:", "description:")))
    return body[:cap]


def craft_rules(kind, role, root=ROOT):
    """One compact block of the craft skills that fit this agent's work, or '' when none fit."""
    names = []
    if role and role.get("dept") == "design":
        names += CRAFT["design"]
    if role and role.get("dept") == "security":
        names += CRAFT["security"]
    if kind == "code":
        names += CRAFT["code"]
    blocks = [f"- {n}: {g}" for n in dict.fromkeys(names) if (g := skill_gist(n, root))]
    return ("CRAFT SKILLS (follow these when you build or check):\n" + "\n".join(blocks)) if blocks else ""
