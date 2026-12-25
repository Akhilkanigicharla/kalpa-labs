"""A622: skills surfaced into an agent's prompt so they load on their own, the way runner.style_rules() surfaces humanizer.

Two sources:
- CRAFT: developer-session skills in .claude/skills (UI guidelines to design-dept roles, security-audit to the security
  dept, domain-modeling to the coder, prompt-master to image/video prompts, video-edit to the video job).
- VENDOR: packs already sitting in 00-hq/vendor that the agents did not load before (youtube-agent, claude-seo incl. the
  AI-answer/GEO skill, marketingskills incl. the reel-pack copy skills, agent-skills, ecc, kalpa-strategy). Surfaced by
  department and task kind so every one of the 101 agents (not only marketing) actually uses what was only vendored.
A missing skill file just drops out, so a build without a given pack still works. 25 Dec 2026 (A625+): widened from the
original marketing/content/exec/design/security/code set to all 13 departments, and the PR-302 reel-pack copy/prompt/video
skills wired in by kind. Free models have small limits, so a job still loads only the few packs its (dept, kind) needs,
capped at CAP, each as one compact gist line."""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CAP = 5  # most skills surfaced into one agent's prompt, so a free model's context stays small

CRAFT = {  # dept -> .claude/skills names (surfaced to every role in that department)
    "design": ["frontend-design", "web-interface-guidelines", "make-interfaces-feel-better", "mobile-native"],
    "security": ["security-audit"],
}
CRAFT_KIND = {  # task kind -> .claude/skills names, whatever the department (the reel-pack build tools)
    "code": ["domain-modeling"],
    "mkt_image": ["prompt-master", "logo-design", "line-art-animation"],  # PR 302 Prompt Master + our design skills for image prompts
    "mkt_reel": ["prompt-master", "video-edit"],   # image/video prompts + the video cutting tool (PR 302)
    "mkt_script": ["prompt-master", "video-edit"],
}

# Free models have small daily limits, so a job loads only the few packs it needs, not its whole department.
MKT_SEO_KINDS = {"mkt_seo", "mkt_research", "mkt_plan", "mkt_check"}
VENDOR_COPY = [("marketingskills", "marketing-psychology"), ("kalpa-strategy", "growth-strategy"), ("youtube-agent", "yt-viral")]
VENDOR_SEO = [("claude-seo", "seo-geo"), ("claude-seo", "seo-technical"), ("claude-seo", "seo-schema"), ("youtube-agent", "yt-seo")]
VENDOR_CONTENT = [("youtube-agent", "yt-script"), ("youtube-agent", "yt-shorts"), ("youtube-agent", "yt-retention")]
# PR 302 reel-pack copy skills, surfaced to any writing job in any department (writers, store-listing, page, email, support)
COPY_PACKS = [("marketingskills", "copywriting"), ("marketingskills", "copy-editing")]
WRITING_KINDS = {"copy", "mkt_copy", "mkt_hooks", "mkt_outreach", "long"}


def _vendor_for(dept, kind):
    """The small set of vendored (pack, skill) pairs that fit this (dept, kind). Add-only over the original A622 set."""
    v = []
    # --- original A622 departments (kept exactly) ---
    if dept == "marketing":
        v += VENDOR_SEO if kind in MKT_SEO_KINDS else VENDOR_COPY
    elif dept == "content":
        v += VENDOR_CONTENT
    elif dept == "exec":
        v += [("kalpa-strategy", "growth-strategy")]
    # --- A625: the other departments, so all 101 agents are covered ---
    elif dept in ("eng", "quality"):
        if kind == "code":
            v += [("agent-skills", "test-driven-development"), ("agent-skills", "code-review-and-quality"), ("agent-skills", "debugging-and-error-recovery")]
        elif kind == "review":
            v += [("agent-skills", "code-review-and-quality"), ("ecc", "verification-loop")]
    elif dept == "product":
        v += [("agent-skills", "spec-driven-development"), ("agent-skills", "planning-and-task-breakdown")]
    elif dept == "rnd":
        if kind == "code":
            v += [("agent-skills", "test-driven-development"), ("agent-skills", "code-review-and-quality")]
        v += [("ecc", "eval-harness"), ("ecc", "cost-aware-llm-pipeline")]
    elif dept == "sales":
        v += [("marketingskills", "offers"), ("marketingskills", "pricing"), ("kalpa-strategy", "growth-strategy")]
        if kind in ("mkt_research", "advice"):
            v += [("ecc", "search-first")]
    # A625: no free pack fit finance/legal/customer, so these are our own short skills written from Akhil's standards
    # (legal/finance = checklists with sources). This covers the last 12 agents too, since he asked for all of them.
    elif dept == "finance":
        v += [("kalpa-own", "finance-hygiene")]
    elif dept == "legal":
        v += [("kalpa-own", "legal-pages")]
    elif dept == "customer":
        v += [("kalpa-own", "cs-quality")]

    # security gets the audit/scan packs on top of its CRAFT security-audit
    if dept == "security":
        v += [("ecc", "security-scan"), ("ecc", "agent-security-hardening"), ("ecc", "safety-guard")]

    # PR 302 reel-pack copy skills for any writing kind, in any department (A625: copywriting into the writers)
    if kind in WRITING_KINDS:
        v += COPY_PACKS
    return v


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
    """One compact block of the craft + vendored skills that fit this agent's (dept, kind), or '' when none fit.
    Capped at CAP lines so a free model's prompt stays small; a missing skill file just drops out."""
    dept = role.get("dept") if role else None
    names = []
    if dept in CRAFT:
        names += CRAFT[dept]
    if kind in CRAFT_KIND:
        names += CRAFT_KIND[kind]
    names = list(dict.fromkeys(names))
    blocks = [f"- {n}: {g}" for n in names if (g := skill_gist(n, root))]
    seen, vblocks = set(), []
    for (pk, sk) in _vendor_for(dept, kind):
        if sk in seen:
            continue
        seen.add(sk)
        if (g := vendor_gist(pk, sk, root)):
            vblocks.append(f"- {sk}: {g}")
    out = (blocks + vblocks)[:CAP]
    return ("CRAFT SKILLS (follow these when you build or check):\n" + "\n".join(out)) if out else ""
