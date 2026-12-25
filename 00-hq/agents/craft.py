"""A622: skills surfaced into an agent's prompt so they load on their own, the way runner.style_rules() surfaces humanizer.

Two sources:
- CRAFT: developer-session skills in .claude/skills (UI guidelines to design-dept roles, security-audit to the security
  dept, domain-modeling to the coder).
- VENDOR: packs already sitting in 00-hq/vendor that the agents did not load before (youtube-agent, claude-seo incl. the
  AI-answer/GEO skill, marketingskills, and our own kalpa-strategy). Surfaced by department so marketing and content
  agents actually use what was only vendored.
A missing skill file just drops out, so a build without a given pack still works."""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CRAFT = {  # dept / kind -> .claude/skills names
    "design": ["frontend-design", "web-interface-guidelines", "make-interfaces-feel-better", "mobile-native"],
    "security": ["security-audit"],
    "code": ["domain-modeling"],
}

# Free models have small daily limits, so a job loads only the few packs it needs, not its whole department.
# Picked by (dept, kind): a caption job gets psychology/strategy/hooks, an SEO job gets the SEO packs.
MKT_SEO_KINDS = {"mkt_seo", "mkt_research", "mkt_plan", "mkt_check"}
VENDOR_COPY = [("marketingskills", "marketing-psychology"), ("kalpa-strategy", "growth-strategy"), ("youtube-agent", "yt-viral")]
VENDOR_SEO = [("claude-seo", "seo-geo"), ("claude-seo", "seo-technical"), ("claude-seo", "seo-schema"), ("youtube-agent", "yt-seo")]
VENDOR_CONTENT = [("youtube-agent", "yt-script"), ("youtube-agent", "yt-shorts"), ("youtube-agent", "yt-retention")]


def _vendor_for(dept, kind):
    if dept == "marketing":
        return VENDOR_SEO if kind in MKT_SEO_KINDS else VENDOR_COPY
    if dept == "content":
        return VENDOR_CONTENT
    if dept == "exec":
        return [("kalpa-strategy", "growth-strategy")]
    return []


def _gist(path, cap=260):
    """The skill's section headings (or first body lines) as one compact line; '' if the file is missing."""
    if not os.path.exists(path):
        return ""
    text = open(path, encoding="utf-8").read()
    heads = re.findall(r"^#{2,3}\s+(.+)$", text, re.M)
    if heads:
        return "; ".join(h.strip() for h in heads[:8])[:cap]
    body = " ".join(l.strip() for l in text.splitlines() if l.strip() and not l.startswith(("#", "---", "name:", "description:")))
    return body[:cap]


def skill_gist(name, root=ROOT, cap=260):
    return _gist(os.path.join(root, ".claude/skills", name, "SKILL.md"), cap)


def vendor_gist(pack, skill, root=ROOT, cap=260):
    return _gist(os.path.join(root, "00-hq/vendor", pack, "skills", skill, "SKILL.md"), cap)


def craft_rules(kind, role, root=ROOT):
    """One compact block of the craft + vendored skills that fit this agent's work, or '' when none fit."""
    dept = role.get("dept") if role else None
    names = []
    if dept == "design":
        names += CRAFT["design"]
    if dept == "security":
        names += CRAFT["security"]
    if kind == "code":
        names += CRAFT["code"]
    blocks = [f"- {n}: {g}" for n in dict.fromkeys(names) if (g := skill_gist(n, root))]
    vblocks = [f"- {sk}: {g}" for (pk, sk) in _vendor_for(dept, kind) if (g := vendor_gist(pk, sk, root))]
    out = blocks + vblocks
    return ("CRAFT SKILLS (follow these when you build or check):\n" + "\n".join(out)) if out else ""
